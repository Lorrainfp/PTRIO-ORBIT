import json, tempfile, unittest
from datetime import date, timedelta
from pathlib import Path
from nova_orbit.core import connect
from nova_orbit.universes import classify_records, import_federal_caixa_jsonl
from nova_orbit.federal import parse_secondary_csv, build_recent_web_supplement, fetch_federal_history, _game_bicho_schedule, parse_ptrio_federal_page
from unittest.mock import patch
from nova_orbit.strategies import calculate_universe_strategies, import_legacy_predictions, set_universe_strategy_config, current_universe_configs, universe_event_preview
from nova_orbit.dashboard import render

class UniverseStrategyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.con=connect(self.root/"nova.db")
        self.sid=self.con.execute("INSERT INTO sources(kind,label,source_path,sha256,imported_at,status,row_count,details_json) VALUES('fixture','worlds','worlds','abc','now','OK',0,'{}')").lastrowid

    def tearDown(self):
        self.con.close()
        self.tmp.cleanup()

    def add(self,domain,key,payload):
        self.con.execute("INSERT INTO records(source_id,domain,record_key,event_at,payload_json) VALUES(?,?,?,?,?)",
          (self.sid,domain,key,str(payload.get("data") or payload.get("draw_date") or ""),json.dumps(payload)))

    @staticmethod
    def group_milhar(group, suffix=1):
        dezena=(group-1)*4+suffix
        return f"12{dezena:02d}"

    def seed_worlds(self):
        base=date(2026,1,1)
        for i in range(25):
            day=(base+timedelta(days=i)).isoformat()
            for pos in range(1,6):
                group=((i*3+pos*2)%25)+1
                milhar=self.group_milhar(group)
                self.add("v_clean_results",f"pt-{i}-{pos}",{
                    "banca":"PT-RIO","draw_date":day,"draw_time":"14:20",
                    "position":pos,"milhar":milhar,"grupo":group})
                ticket=f"9{milhar}"
                self.add("federal_caixa",f"fed-{i}-{pos}",{
                    "modalidade":"LOTERIA_FEDERAL_OFICIAL","fonte_primaria":"NAO_ACESSADA_DIRETAMENTE","fonte_secundaria":"JOGOBICHOSORTE_CSV",
                    "concurso":6100+i,"data":day,"serie":"SERIE_1","horario_oficial":"20:00",
                    "posicao":pos,"bilhete":ticket,"milhar":milhar,"grupo_derivado":group,
                    "raw_sha256":"a"*64})
                self.add("unknown_extraction",f"unk-{i}-{pos}",{
                    "source_name":"TERCEIRO_X","raw_id":100+i,"data":(base+timedelta(days=i)).strftime("%d/%m/%Y"),
                    "hora":"19:00","posicao":pos,"milhar":milhar,"grupo":group})
        # Uma duplicata conflitante no mesmo evento PT-RIO invalida o evento inteiro.
        self.add("v_clean_results","pt-conflict",{
            "banca":"PT-RIO","draw_date":base.isoformat(),"draw_time":"14:20",
            "position":1,"milhar":"1299","grupo":25})
        self.con.commit()
        classify_records(self.con)

    def test_game_bicho_calendar_uses_weekday_and_historical_hours(self):
        self.assertEqual(_game_bicho_schedule("2023-01-04")["horario_oficial"],"19:00")
        self.assertEqual(_game_bicho_schedule("2023-01-07")["horario_oficial"],"19:00")
        self.assertEqual(_game_bicho_schedule("2025-11-01")["horario_oficial"],"19:00")
        self.assertEqual(_game_bicho_schedule("2025-11-05")["horario_oficial"],"20:00")
        self.assertEqual(_game_bicho_schedule("2026-07-19")["horario_oficial"],"11:00")
        self.assertEqual(_game_bicho_schedule("2026-12-09")["horario_oficial"],"20:00")
        self.assertEqual(_game_bicho_schedule("2026-12-13")["horario_oficial"],"11:00")
        self.assertIsNone(_game_bicho_schedule("2026-12-14")["horario_oficial"])
        self.assertEqual(_game_bicho_schedule("2026-12-19",6127)["horario_oficial"],"21:00")
        self.assertEqual(_game_bicho_schedule("2026-12-23",6128)["horario_oficial"],"20:00")
        self.assertNotEqual(_game_bicho_schedule("2026-12-23",6128)["horario_oficial"],"18:00")

    def test_contest_overrides_correct_date_and_exception_times(self):
        lines=["concurso,data,dia_semana,posicao,premio,dezena,grupo,animal"]
        fixtures=[
            (6074,"2026-06-13","sábado","11:00"),
            (6077,"2026-06-25","quinta-feira","08:30"),
            (6118,"2026-11-16","segunda-feira","20:00"),
            (6127,"2026-12-19","sábado","21:00"),
        ]
        for contest,day,weekday,_ in fixtures:
            for pos in range(1,6):
                milhar=f"12{pos:02d}"; dezena=int(milhar[-2:])
                group=25 if dezena==0 else (dezena-1)//4+1
                lines.append(f"{contest},{day},{weekday},{pos},{milhar},{dezena:02d},{group},Animal")
        rows=parse_secondary_csv(("\n".join(lines)+"\n").encode())
        by_contest={n:[r for r in rows if r["concurso"]==n] for n,_,_,_ in fixtures}
        self.assertEqual(by_contest[6074][0]["data_fonte"],"2026-06-13")
        self.assertEqual(by_contest[6074][0]["data"],"2026-06-14")
        self.assertEqual(by_contest[6074][0]["dia_semana"],"domingo")
        self.assertTrue(by_contest[6074][0]["data_corrigida_por_concurso"])
        self.assertEqual(by_contest[6074][0]["horario_oficial"],"11:00")
        self.assertEqual(by_contest[6077][0]["horario_oficial"],"08:30")
        self.assertEqual(by_contest[6118][0]["horario_oficial"],"20:00")
        self.assertEqual(by_contest[6127][0]["horario_oficial"],"21:00")

    def test_two_federal_series_collapse_to_five_distinct_prizes(self):
        lines=["concurso,data,dia_semana,serie,posicao,premio,dezena,grupo,animal"]
        for series in ("A","B"):
            for pos in range(1,6):
                milhar=f"12{pos:02d}"; dezena=int(milhar[-2:])
                group=25 if dezena==0 else (dezena-1)//4+1
                lines.append(f"6128,2026-12-23,quarta-feira,{series},{pos},{milhar},{dezena:02d},{group},Animal")
        rows=parse_secondary_csv(("\n".join(lines)+"\n").encode())
        self.assertEqual(len(rows),5)
        self.assertEqual({r["concurso"] for r in rows},{6128})
        self.assertTrue(all(r["serie"]=="SERIES_AGREGADAS" for r in rows))
        self.assertTrue(all(r["series_fonte"]==["A","B"] for r in rows))
        self.assertTrue(all(r["horario_oficial"]=="20:00" for r in rows))
        self.assertTrue(all(r["horario_oficial"]!="18:00" for r in rows))
        self.assertEqual({r["data"] for r in rows},{"2026-12-23"})
        self.assertEqual(sorted(r["posicao"] for r in rows),[1,2,3,4,5])

    def test_two_series_with_different_prizes_are_rejected_not_double_counted(self):
        lines=["concurso,data,dia_semana,serie,posicao,premio,dezena,grupo,animal"]
        for series in ("A","B"):
            for pos in range(1,6):
                milhar=f"{'12' if series=='A' else '13'}{pos:02d}"; dezena=int(milhar[-2:])
                group=25 if dezena==0 else (dezena-1)//4+1
                lines.append(f"6128,2026-12-23,quarta-feira,{series},{pos},{milhar},{dezena:02d},{group},Animal")
        with self.assertRaisesRegex(ValueError,"séries publicam prêmios divergentes"):
            parse_secondary_csv(("\n".join(lines)+"\n").encode())

    def test_append_only_calendar_revision_supersedes_old_schedule_without_false_conflict(self):
        lines=["concurso,data,dia_semana,posicao,premio,dezena,grupo,animal"]
        for pos in range(1,6):
            milhar=f"12{pos:02d}"; dezena=int(milhar[-2:])
            group=25 if dezena==0 else (dezena-1)//4+1
            lines.append(f"6077,2026-06-25,quinta-feira,{pos},{milhar},{dezena:02d},{group},Animal")
        rows=parse_secondary_csv(("\n".join(lines)+"\n").encode())
        old_rows=[dict(r,horario_oficial=None,horario_jogo_bicho=None,
                       agenda_status="DIA_FORA_DA_REGRA_SEMANAL; HORARIO_PENDENTE") for r in rows]
        p1=self.root/"old.jsonl"; p1.write_text("\n".join(json.dumps(x) for x in old_rows)+"\n",encoding="utf-8")
        p2=self.root/"new.jsonl"; p2.write_text("\n".join(json.dumps(x) for x in rows)+"\n",encoding="utf-8")
        import_federal_caixa_jsonl(self.con,p1)
        revised=import_federal_caixa_jsonl(self.con,p2)
        self.assertEqual(revised["inserted"],5)
        classify_records(self.con)
        calculate_universe_strategies(self.con,min_history=20,k=3)
        preview=universe_event_preview(self.con,"FEDERAL_OFICIAL",100)
        event=[e for e in preview["events"] if e["event_key"]=="6077|SERIE_1"]
        self.assertEqual(len(event),1)
        self.assertEqual(event[0]["event_time"],"08:30")
        self.assertTrue(event[0]["training_eligible"])

    def test_federal_sync_uses_only_game_bicho_feed(self):
        expected={"source":"PTRIO_INF_BR_FEDERAL_RESULTS","status":"PUBLICADO_PELO_PT_RIO_NAO_AUTENTICADO_INDEPENDENTEMENTE"}
        with patch("nova_orbit.federal.fetch_secondary_federal_csv",return_value=expected) as provider:
            result=fetch_federal_history(5728,None,self.root/"federal.jsonl",self.root/"raw")
        provider.assert_called_once_with(self.root/"federal.jsonl",self.root/"raw",5728,None)
        self.assertEqual(result,expected)


    def test_ptrio_federal_page_is_live_source_and_imports_only_five_prizes(self):
        html="""<html><body>
        <h2>Resultado da Loteria Federal do jogo do bicho de domingo 02 de Agosto de 2026, sorteio das Federal 11 horas.</h2>
        <h3>Sorteio Federal 11 horas</h3>
        <p>1º 3770 Porco (18)</p><p>2º 4465 Macaco (17)</p><p>3º 3867 Macaco (17)</p>
        <p>4º 3192 Urso (23)</p><p>5º 6301 Avestruz (1)</p><p>6º 21595 Soma</p><p>7º 033 Multiplicação</p>
        <h3>1º ao 10º</h3><p>1º 3770</p><p>2º 4465</p><p>3º 3867</p><p>4º 3192</p><p>5º 6301</p>
        </body></html>""".encode("utf-8")
        rows=parse_ptrio_federal_page(html)
        self.assertEqual(len(rows),5)
        self.assertEqual([r["milhar"] for r in rows],["3770","4465","3867","3192","6301"])
        self.assertTrue(all(r["fonte_primaria"]=="PT_RIO_RESULT_PAGE" for r in rows))
        self.assertTrue(all(r["fonte_secundaria"]=="PTRIO_INF_BR" for r in rows))
        self.assertTrue(all(r["horario_oficial"]=="11:00" for r in rows))
        self.assertTrue(all(r["concurso_tipo"]=="ID_INTERNO_DATA_HORA_NAO_NUMERO_DE_CONCURSO" for r in rows))
        self.assertTrue(all(len(r["raw_sha256"])==64 for r in rows))


    def test_ptrio_19_december_time_conflict_stays_visible_but_unmapped(self):
        html="""<html><body>
        <h2>Resultado da Loteria Federal do jogo do bicho de sábado 19 de Dezembro de 2026, sorteio das Federal 20 horas.</h2>
        <p>1º 8019 Cachorro (5)</p><p>2º 3506 Águia (2)</p><p>3º 6462 Leão (16)</p>
        <p>4º 1478 Peru (20)</p><p>5º 6823 Cabra (6)</p>
        </body></html>""".encode("utf-8")
        rows=parse_ptrio_federal_page(html)
        self.assertEqual(len(rows),5)
        self.assertTrue(all(r["horario_oficial"] is None for r in rows))
        self.assertTrue(all(r["horario_jogo_bicho"] is None for r in rows))
        self.assertTrue(all(r["horario_observado_pt_rio"]=="20:00" for r in rows))
        self.assertTrue(all(r["horario_referencia_operador"]=="21:00" for r in rows))
        self.assertTrue(all(r["agenda_status"]=="CONFLITO_HORARIO_PT_RIO_VS_REFERENCIA_OPERADOR" for r in rows))

    def test_csv_weekday_is_checked_against_actual_date(self):
        lines=["concurso,data,dia_semana,posicao,premio,dezena,grupo,animal"]
        for pos in range(1,6):
            milhar=f"12{pos:02d}"; dezena=int(milhar[-2:])
            group=25 if dezena==0 else (dezena-1)//4+1
            lines.append(f"5728,2023-01-04,quarta-feira,{pos},{milhar},{dezena:02d},{group},Animal")
        rows=parse_secondary_csv(("\n".join(lines)+"\n").encode())
        self.assertEqual(rows[0]["dia_semana"],"quarta-feira")
        self.assertEqual(rows[0]["dia_semana_fonte"],"quarta-feira")
        self.assertEqual(rows[0]["dia_semana_validacao"],"CONFERE")
        self.assertEqual(rows[0]["horario_jogo_bicho"],"19:00")
        lines[1]=lines[1].replace("quarta-feira","sexta-feira")
        with self.assertRaisesRegex(ValueError,"dia_semana da fonte"):
            parse_secondary_csv(("\n".join(lines)+"\n").encode())

    def test_recent_federal_supplement_covers_six_contests_with_sources_and_times(self):
        rows=build_recent_web_supplement()
        self.assertEqual(len(rows),30)
        self.assertEqual(sorted({r["concurso"] for r in rows}),[6122,6123,6124,6125,6126,6127])
        self.assertTrue(all(r["fonte_secundaria"]=="WEB_RESULT_PAGES" for r in rows))
        by_contest={n:[r for r in rows if r["concurso"]==n] for n in {r["concurso"] for r in rows}}
        self.assertEqual(by_contest[6122][0]["horario_oficial"],"20:00")
        self.assertEqual(by_contest[6123][0]["horario_oficial"],"11:00")
        self.assertEqual(by_contest[6127][0]["horario_oficial"],"21:00")
        self.assertTrue(all(len(x["raw_sha256"])==64 and x["source_excerpt"] for x in rows))

    def test_secondary_federal_csv_is_explicitly_provisional_and_not_direct_caixa(self):
        lines=["concurso,data,dia_semana,posicao,premio,dezena,grupo,animal"]
        for contest,day,weekday in [(5728,"2023-01-04","quarta-feira"),(5729,"2023-01-07","sábado")]:
            for pos in range(1,6):
                milhar=f"12{pos:02d}"
                dezena=int(milhar[-2:])
                group=25 if dezena==0 else (dezena-1)//4+1
                lines.append(f"{contest},{day},{weekday},{pos},{milhar},{dezena:02d},{group},Animal")
        rows=parse_secondary_csv(("\n".join(lines)+"\n").encode())
        self.assertEqual(len(rows),10)
        self.assertEqual(rows[0]["fonte_primaria"],"NAO_ACESSADA_DIRETAMENTE")
        self.assertEqual(rows[0]["fonte_secundaria"],"JOGOBICHOSORTE_CSV")
        self.assertIsNone(rows[0]["bilhete"])
        self.assertEqual(rows[0]["milhar"],"1201")

    def test_secondary_rows_import_as_provisional_federal_not_unknown(self):
        lines=["concurso,data,dia_semana,posicao,premio,dezena,grupo,animal"]
        for pos in range(1,6):
            milhar=f"45{pos:02d}"; dezena=int(milhar[-2:])
            group=25 if dezena==0 else (dezena-1)//4+1
            lines.append(f"5728,2023-01-04,quarta-feira,{pos},{milhar},{dezena:02d},{group},Animal")
        rows=parse_secondary_csv(("\n".join(lines)+"\n").encode())
        p=self.root/"secondary.jsonl"
        p.write_text("\n".join(json.dumps(x) for x in rows)+"\n",encoding="utf-8")
        imported=import_federal_caixa_jsonl(self.con,p)
        self.assertEqual(imported["inserted"],5)
        classify_records(self.con)
        assignments=self.con.execute("SELECT universe_id,classification_status FROM universe_assignments").fetchall()
        self.assertEqual(len(assignments),5)
        self.assertTrue(all(r["universe_id"]=="FEDERAL_OFICIAL" and r["classification_status"]=="PROVISORIA" for r in assignments))

    def test_documented_exception_overrides_schedule_with_provenance(self):
        lines=["concurso,data,dia_semana,posicao,premio,dezena,grupo,animal"]
        for pos in range(1,6):
            milhar=f"78{pos:02d}"; dezena=int(milhar[-2:])
            group=25 if dezena==0 else (dezena-1)//4+1
            lines.append(f"6106,2026-10-03,sábado,{pos},{milhar},{dezena:02d},{group},Animal")
        rows=parse_secondary_csv(("\n".join(lines)+"\n").encode())
        self.assertTrue(all(r["horario_oficial"]=="21:00" for r in rows))
        self.assertTrue(all(r["agenda_status"]=="EXCECAO_CALENDARIO_HISTORICO_CONFERIDA" for r in rows))
        self.assertTrue(all(r["horario_tipo"]=="CALENDARIO_HISTORICO_JOGO_BICHO" for r in rows))

    def test_recent_web_result_pages_import_as_federal_provisional(self):
        rows=[r for r in build_recent_web_supplement() if r["concurso"]==6127]
        p=self.root/"web-6127.jsonl"
        p.write_text("\n".join(json.dumps(x) for x in rows)+"\n",encoding="utf-8")
        imported=import_federal_caixa_jsonl(self.con,p)
        self.assertEqual(imported["inserted"],5)
        classify_records(self.con)
        assignments=self.con.execute("SELECT universe_id,classification_status FROM universe_assignments").fetchall()
        self.assertEqual(len(assignments),5)
        self.assertTrue(all(r["universe_id"]=="FEDERAL_OFICIAL" and r["classification_status"]=="PROVISORIA" for r in assignments))

    def test_dashboard_calendar_marks_actual_federal_dates_and_weekday_slots(self):
        self.seed_worlds()
        calculate_universe_strategies(self.con,min_history=20,k=3)
        page=render(self.con,self.root/"nova.db")
        self.assertIn("Federal · calendário mensal",page)
        self.assertIn("calendar-federal",page)
        self.assertIn("2026-01",page)
        self.assertIn("quarta-feira",page)
        self.assertIn("20:00",page)

    def test_each_world_has_independent_walk_forward_strategies_and_conflict_filter(self):
        self.seed_worlds()
        audit={"source_conflicts":[{"banca":"PT-RIO","draw_date":"2026-01-02","draw_time":"14:20",
          "position":2,"source_name":"AUDITORIA_FIXTURE","values":["1202","1298"]}]}
        self.con.execute("INSERT INTO comparison_runs(comparison_key,version,started_at,source_fingerprint,sample_n,result_json,verdict) VALUES('forensic_audit',1,'now','fixture',1,?,'TESTE')",(json.dumps(audit),))
        self.con.commit()
        result=calculate_universe_strategies(self.con,min_history=20,k=3)
        self.assertEqual(set(result["universes"]),{"PT_RIO_REGULAR","FEDERAL_OFICIAL","DESCONHECIDA"})
        pt=result["universes"]["PT_RIO_REGULAR"]
        fed=result["universes"]["FEDERAL_OFICIAL"]
        unk=result["universes"]["DESCONHECIDA"]
        self.assertEqual(pt["events"],23)
        self.assertEqual(pt["quality"]["conflict_events"],2)
        self.assertEqual(pt["quality"]["conflict_observations"],2)
        self.assertEqual(fed["events"],25)
        self.assertEqual(unk["events"],25)
        self.assertEqual(fed["evaluated_events"],5)
        self.assertEqual(unk["evaluated_events"],5)
        self.assertNotEqual(pt["source_fingerprint"],fed["source_fingerprint"])
        self.assertNotEqual(fed["source_fingerprint"],unk["source_fingerprint"])
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM universe_strategy_runs").fetchone()[0],3)
        self.assertGreater(self.con.execute("SELECT COUNT(*) FROM universe_strategy_predictions").fetchone()[0],0)
        # O resultado Federal não pode conter eventos nem previsões de PT-RIO.
        fed_keys=[r[0] for r in self.con.execute("SELECT DISTINCT event_key FROM universe_strategy_predictions WHERE universe_id='FEDERAL_OFICIAL'")]
        self.assertTrue(fed_keys and all("|SERIE_1" in key for key in fed_keys))
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM universe_strategy_predictions WHERE universe_id='FEDERAL_OFICIAL' AND event_key LIKE '2026-%'").fetchone()[0],0)

    def test_federal_without_homologated_time_stays_visible_but_is_excluded_from_training(self):
        self.seed_worlds()
        day="2026-02-01"
        for pos in range(1,6):
            group=((pos*3)%25)+1
            milhar=self.group_milhar(group)
            self.add("federal_caixa",f"fed-6200-{pos}",{
                "modalidade":"LOTERIA_FEDERAL_OFICIAL","fonte_primaria":"CAIXA_PORTAL_LOTERIAS",
                "concurso":6200,"data":day,"serie":"SERIE_1",
                "horario_oficial":None,"agenda_status":"EXCECAO_OU_CALENDARIO_NAO_HOMOLOGADO",
                "posicao":pos,"bilhete":f"9{milhar}","milhar":milhar,
                "grupo_derivado":group,"raw_sha256":"b"*64})
        self.con.commit()
        classify_records(self.con)
        result=calculate_universe_strategies(self.con,min_history=20,k=3)
        fed=result["universes"]["FEDERAL_OFICIAL"]
        self.assertEqual(fed["quality"]["complete_events"],26)
        self.assertEqual(fed["quality"]["unmapped_time_events"],1)
        self.assertEqual(fed["quality"]["training_events"],25)
        self.assertEqual(fed["events"],25)
        self.assertEqual(fed["evaluated_events"],5)
        preview=universe_event_preview(self.con,"FEDERAL_OFICIAL",100)
        pending=[e for e in preview["events"] if e["event_key"]=="6200|SERIE_1"]
        self.assertEqual(len(pending),1)
        self.assertFalse(pending[0]["training_eligible"])

    def test_each_world_has_its_own_versioned_strategy_configuration(self):
        self.seed_worlds()
        before=current_universe_configs(self.con)
        changed=set_universe_strategy_config(self.con,"FEDERAL_OFICIAL",
          {"k":2,"min_history":18,"recent_window":12,"strategies":["freq_all_v1"],"targets":["G1"]},
          "teste de configuração exclusiva Federal")
        after=current_universe_configs(self.con)
        self.assertEqual(changed["version"],2)
        self.assertEqual(after["FEDERAL_OFICIAL"]["config"]["k"],2)
        self.assertEqual(after["PT_RIO_REGULAR"]["version"],before["PT_RIO_REGULAR"]["version"])
        self.assertEqual(after["DESCONHECIDA"]["version"],before["DESCONHECIDA"]["version"])
        result=calculate_universe_strategies(self.con)
        fed=result["universes"]["FEDERAL_OFICIAL"]
        self.assertEqual(fed["evaluated_events"],7)
        self.assertEqual(fed["config_version"],2)
        self.assertEqual(fed["config"]["recent_window"],12)
        self.assertEqual(len(fed["results"]),1)
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM universe_strategy_predictions WHERE universe_id='FEDERAL_OFICIAL'").fetchone()[0],7)

    def test_walk_forward_history_is_strictly_isolated_by_time_slot(self):
        self.seed_worlds()
        base=date(2026,1,1)
        for i in range(25):
            day=(base+timedelta(days=i)).isoformat()
            for pos in range(1,6):
                group=((i*7+pos*3)%25)+1
                self.add("v_clean_results",f"pt-16h-{i}-{pos}",{
                    "banca":"PT-RIO","draw_date":day,"draw_time":"16:00",
                    "position":pos,"milhar":self.group_milhar(group),"grupo":group})
        self.con.commit()
        classify_records(self.con)
        result=calculate_universe_strategies(self.con,min_history=20,k=3)
        pt=result["universes"]["PT_RIO_REGULAR"]
        self.assertTrue(result["rules"]["slot_isolation"])
        self.assertFalse(result["rules"]["cross_slot_data_sharing"])
        self.assertEqual(pt["slot_quality"]["16:00"]["events"],25)
        self.assertEqual(pt["slot_quality"]["16:00"]["evaluated_events"],5)
        rows=self.con.execute("""SELECT event_time,history_n FROM universe_strategy_predictions
          WHERE universe_id='PT_RIO_REGULAR' AND event_time='16:00' AND target='G1'
          AND strategy='freq_all_v1' ORDER BY event_date""").fetchall()
        self.assertEqual(len(rows),5)
        self.assertTrue(all(r["history_n"]==20+i for i,r in enumerate(rows)))
        summary=pt["results"]["16:00|G1|freq_all_v1"]
        self.assertEqual(summary["n"],5)
        self.assertIn("14:20|G1|freq_all_v1",pt["results"])\n        self.assertEqual(pt["slot_quality"]["14:20"]["evaluated_events"],4)

    def test_legacy_capture_is_evidence_only_and_not_training(self):
        p=self.root/"legacy.jsonl"
        p.write_text(json.dumps({"capture_at":"2026-12-23T17:21:00-03:00","row_number":1,
          "universe_id":"PT_RIO_REGULAR","strategy":"gap_v1","target":"G1","picks":[1,7,17],
          "status_excerpt":"resultado confirmado · acerto..."})+"\n",encoding="utf-8")
        result=import_legacy_predictions(self.con,p)
        self.assertEqual(result["inserted"],1)
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM legacy_prediction_evidence").fetchone()[0],1)
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM universe_strategy_predictions").fetchone()[0],0)

if __name__=="__main__": unittest.main()
