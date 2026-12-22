#!/usr/bin/env python3
"""Regressoes da entrada, estatistica e comparacao pareada do painel."""
import os
import pathlib
import sqlite3
import sys
import tempfile
import unittest
import json
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runtime"))
sys.path.insert(0, str(ROOT / "orbit"))

import dashboard
import painel_inst
import ptrio_lab_x5
import artefatos_documentos
from ptrio_lab_core import binom_sf
from ptrio_data import DataStore


class DashboardPairAudit(unittest.TestCase):
    def test_csv_link_targets_are_in_official_package(self):
        csv_expected = {
            "site/exports/previsoes_live.csv",
            "site/exports/resultados_limpos.csv",
        }
        manifest_expected = {
            "site/manifesto_artefatos.json",
            "site/manifesto_artefatos.txt",
        }
        self.assertTrue(csv_expected.issubset(set(artefatos_documentos.REQUIRED)))
        self.assertTrue(csv_expected | manifest_expected <= {item[0] for item in artefatos_documentos.PACKAGE_LINKS})

    def test_navigation_link_validator_detects_missing_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            site = root / "site"
            site.mkdir()
            (site / "index.html").write_text(
                '<div id="hoje"></div><a href="critica.html">Crítica</a><a href="plots/h1.png">H1</a><a href="#hoje">Hoje</a>',
                encoding="utf-8",
            )
            (site / "critica.html").write_text("<html>ok</html>", encoding="utf-8")
            (site / "plots").mkdir()
            (site / "plots/h1.png").write_bytes(b"PNG")
            self.assertTrue(artefatos_documentos.validate_navigation_links(root))
            with zipfile.ZipFile(site / "ptrio_documentos.zip", "w") as archive:
                archive.write(site / "critica.html", "site/critica.html")
                archive.write(site / "plots/h1.png", "site/plots/h1.png")
            self.assertTrue(artefatos_documentos.validate_navigation_links(root))
            with zipfile.ZipFile(site / "ptrio_documentos.zip", "w") as archive:
                archive.write(site / "critica.html", "site/critica.html")
            with self.assertRaisesRegex(RuntimeError, "ausente no ZIP oficial"):
                artefatos_documentos.validate_navigation_links(root)
            (site / "plots/h1.png").unlink()
            with self.assertRaisesRegex(RuntimeError, "plots/h1.png"):
                artefatos_documentos.validate_navigation_links(root)

    def test_institutional_hub_exposes_integrated_modules(self):
        html = dashboard.integrated_navigation()
        self.assertIn('id="modulos-integrados"', html)
        for target in (
            "critica.html", "forense.html", "forense_resumo.txt",
            "ptrio_sistema.pdf", "relatorio.pdf", "ptrio_documentos.zip",
            "manifesto_artefatos.json", "plots/h1.png",
            "plots/strategies.png", "plots/heatmap.png", "plots/draws.png",
            "Painel institucional único",
            "python3 orbit/dashboard.py . site",
        ):
            self.assertIn(target, html)
        self.assertNotIn("python3 orbit/tela.py", html)

    def test_binomial_tail_is_stable_and_matches_lab(self):
        for h, n, p in ((3, 20, .12), (200, 1000, .12), (60, 500, .472)):
            self.assertAlmostEqual(dashboard.sf(h, n, p), binom_sf(h, n, p), places=12)
        self.assertGreater(dashboard.sf(200, 1000, .12), 0.0)
        self.assertEqual(dashboard.sf(1, 0, .12), 0.0)
        self.assertEqual(dashboard.sf(0, 0, .12), 1.0)

    def test_chance_uses_selected_k(self):
        self.assertAlmostEqual(dashboard.p_acaso("G1", 2), 2 / 25)
        self.assertAlmostEqual(dashboard.p_acaso("G5", 1), 1 - (24 / 25) ** 5)
        with self.assertRaises(ValueError):
            dashboard.p_acaso("G5", 25)

    def test_dashboard_h1_uses_only_predictions_after_preregistration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "data/lab").mkdir(parents=True)
            (root / "data/store").mkdir(parents=True)
            lab_path = root / "data/lab/lab.db"
            con = sqlite3.connect(lab_path)
            con.executescript("""
                CREATE TABLE lab_log(id INTEGER PRIMARY KEY,event TEXT,event_time INTEGER,ref TEXT);
                INSERT INTO lab_log VALUES(1,'HIPOTESE',100,'H1');
                CREATE TABLE preds(id INTEGER PRIMARY KEY,mode TEXT,predictor TEXT,target TEXT,k INTEGER,
                                   created_at INTEGER,draw_date TEXT,draw_slot TEXT,picks TEXT);
                CREATE TABLE outcomes(pred_id INTEGER PRIMARY KEY,hit INTEGER);
                INSERT INTO preds VALUES
                  (1,'LIVE','gap_v1','G1',3,99,'2026-12-20','09:00','[1,2,3]'),
                  (2,'LIVE','gap_v1','G1',3,101,'2026-12-20','11:00','[1,2,3]');
                INSERT INTO outcomes VALUES(1,0),(2,1);
            """)
            con.commit()
            con.close()

            store_path = root / "data/store/data.db"
            con = sqlite3.connect(store_path)
            con.executescript("""
                CREATE TABLE observations(draw_date TEXT,draw_time TEXT,position INTEGER,milhar TEXT);
                CREATE VIEW v_clean_results AS SELECT * FROM observations;
            """)
            # Um sorteio completo e um parcial: o parcial nao pode entrar na contagem diaria de sorteios.
            for pos in range(1, 6):
                con.execute("INSERT INTO observations VALUES('2026-12-20','09:00',?,?)", (pos, f"{pos:04d}"))
            con.execute("INSERT INTO observations VALUES('2026-12-20','11:00',1,'1111')")
            con.execute("INSERT INTO observations VALUES('2026-12-20','11:00',2,'2222')")
            con.commit()
            con.close()

            old_rev, old_forense = dashboard.REV, dashboard.FORENSE
            dashboard.REV = None
            dashboard.FORENSE = None
            try:
                data = dashboard.collect(str(root))
            finally:
                dashboard.REV, dashboard.FORENSE = old_rev, old_forense

            self.assertEqual(data["h1"]["n"], 1)
            self.assertEqual(data["h1"]["hits"], 1)
            self.assertEqual(data["draws_per_day"], [("2026-12-20", 1)])
            self.assertEqual(data["hourly"][("2026-12-20", "09:00")], 5)
            self.assertEqual(data["hourly"][("2026-12-20", "11:00")], 2)

    def test_pair_metrics_use_only_complete_five_prize_draws(self):
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE observations(draw_date TEXT,draw_time TEXT,position INTEGER,milhar TEXT,grupo INTEGER)")
        con.execute("CREATE VIEW v_clean_results AS SELECT * FROM observations")
        rows = []
        draws = [
            [8, 24, 1, 2, 3],
            [8, 24, 4, 5, 6],
            [8, 7, 9, 10, 11],
            [7, 9, 10, 11, 12],
        ]
        for day, groups in enumerate(draws, 1):
            for pos, group in enumerate(groups, 1):
                rows.append((f"2026-12-{day:02d}", "09:00", pos, f"{group:02d}00", group))
        # Quinto evento parcial deve ser descartado.
        rows.extend([
            ("2026-12-05", "09:00", 1, "0800", 8),
            ("2026-12-05", "09:00", 2, "2400", 24),
        ])
        con.executemany("INSERT INTO observations VALUES(?,?,?,?,?)", rows)
        data = painel_inst.comparar_grupos(con, "X5")
        self.assertEqual(data["n"], 4)
        a = next(g for g in data["groups"] if g["id"] == 8)
        b = next(r for r in a["rows"] if r["id"] == 24)
        self.assertEqual(a["count"], 3)
        self.assertEqual(b["both"], 2)
        self.assertAlmostEqual(b["cond_a"], 2 / 3)
        self.assertAlmostEqual(b["cond_not"], 0.0)
        self.assertAlmostEqual(b["joint"], 2 / 4)

        # G1: referencia exclusivamente no 1o premio; comparado nos premios 2..5.
        g1 = painel_inst.comparar_grupos(con, "G1")
        self.assertEqual(g1["n"], 4)
        a1 = next(g for g in g1["groups"] if g["id"] == 8)
        b1 = next(r for r in a1["rows"] if r["id"] == 24)
        self.assertEqual(a1["count"], 3)
        self.assertEqual(b1["both"], 2)
        self.assertAlmostEqual(b1["cond_a"], 2 / 3)
        self.assertAlmostEqual(b1["cond_not"], 0.0)

        html = painel_inst.secao_comparador(con)
        self.assertIn('id=par-a', html)
        self.assertIn('id=par-b', html)
        self.assertNotIn('id=par-c', html)
        self.assertIn('P(A e B) conjunta', html)
        self.assertIn('P(B | nao A)', html)
        self.assertIn('par-alvo', html)
        self.assertIn('1º prêmio', html)
        self.assertIn('1º ao 5º', html)
        self.assertIn('CURRENT=DATA.X5', html)
        self.assertIn('orbit-target-change', html)
        self.assertIn('par-grafico', html)
        self.assertIn('chartRows=ga.rows', html)
        self.assertIn('P(B | A)', html)
        con.close()


    def test_cooccurrence_pairwise_window_and_reference_end(self):
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE observations(draw_date TEXT,draw_time TEXT,position INTEGER,milhar TEXT,grupo INTEGER)")
        con.execute("CREATE VIEW v_clean_results AS SELECT * FROM observations")
        draws = [
            [8, 24, 1, 2, 3],
            [8, 24, 4, 5, 6],
            [8, 7, 9, 10, 11],
            [7, 24, 10, 11, 12],
            [8, 24, 13, 14, 15],
        ]
        for day, groups in enumerate(draws, 1):
            for pos, group in enumerate(groups, 1):
                con.execute(
                    "INSERT INTO observations VALUES(?,?,?,?,?)",
                    (f"2026-12-{day:02d}", "09:00", pos, f"{group:02d}00", group),
                )
        events = painel_inst.eventos_coocorrencia(con)
        self.assertEqual(len(events), 5)
        self.assertEqual(events[0]["positions"], draws[0])
        data = painel_inst.calcular_coocorrencia(events, 8, 3, 4)
        self.assertEqual(data["n"], 3)
        self.assertEqual(data["a_count"], 2)
        pair = next(row for row in data["rows"] if row["id"] == 24)
        self.assertEqual(pair["count"], 2)
        self.assertEqual(pair["both"], 1)
        self.assertAlmostEqual(pair["cond_a"], 0.5)
        self.assertAlmostEqual(pair["cond_not"], 1.0)
        self.assertAlmostEqual(pair["delta"], -0.5)
        self.assertEqual(len(data["rows"]), 24)
        html = painel_inst.secao_coocorrencia(con)
        for control in ("co-a", "co-pct-inicio", "co-pct-fim", "co-premios",
                        "co-horas", "co-semana", "co-mes", "co-resumo", "co-tabela"):
            self.assertIn(f"id={control}", html)
        self.assertNotIn("co-bancas", html)
        self.assertNotIn("co-fim", html)
        self.assertNotIn("Até o sorteio", html)
        self.assertNotIn("Bancas", html)
        self.assertIn("Math.floor(filtered.length*startPercent/100)", html)
        self.assertIn("Math.ceil(filtered.length*endPercent/100)", html)
        self.assertIn("filtered.slice(startIndex,endIndex)", html)
        self.assertIn("20%–100%", html)
        self.assertIn("Dias da semana", html)
        self.assertIn("Dias do mês", html)
        with self.assertRaises(ValueError):
            painel_inst.calcular_coocorrencia(events, 26, 3, 4)
        with self.assertRaises(ValueError):
            painel_inst.calcular_coocorrencia(events, 8, 3, 6)
        con.close()

    def test_propagation_windows_cover_every_available_size(self):
        con = sqlite3.connect(":memory:")
        con.executescript("""
            CREATE TABLE preds(id INTEGER PRIMARY KEY,mode TEXT,predictor TEXT,target TEXT,k INTEGER,
                               draw_date TEXT,draw_slot TEXT,picks TEXT);
            CREATE TABLE outcomes(pred_id INTEGER PRIMARY KEY,actual TEXT,hit INTEGER);
        """)
        predictors = ("freq_all_v1", "freq_recent20_v1", "gap_v1", "repeat_prev_v1")
        pid = 1
        for day in range(1, 13):
            for target in ("G1", "G5"):
                for j, pred in enumerate(predictors):
                    picks = json.dumps([((day + j + k) % 25) + 1 for k in range(3)])
                    con.execute("INSERT INTO preds VALUES(?,?,?,?,?,?,?,?)",
                                (pid, "BACKTEST", pred, target, 3,
                                 f"2026-12-{day:02d}", "09:00", picks))
                    con.execute("INSERT INTO outcomes VALUES(?,?,?)",
                                (pid, json.dumps([day % 25 + 1]), 0))
                    pid += 1
        data = painel_inst.dados_mapa_propagacao(con)
        self.assertEqual(data["targets"]["G1"]["n"], 12)
        self.assertEqual(data["targets"]["X5"]["n"], 12)
        self.assertEqual(set(data["targets"]["G1"]["windows"]), {str(x) for x in range(10, 13)})
        self.assertEqual(data["targets"]["G1"]["windows"]["12"]["used"], 12)
        html_map = painel_inst.secao_mapa_propagacao(con)
        self.assertIn('id=mp-janela type=range', html_map)
        self.assertIn('addEventListener("input",render)', html_map)
        self.assertIn('windows[String(size)]', html_map)
        con.close()

    def test_orphan_raw_file_is_reused_only_when_hash_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = pathlib.Path(tmp) / "data"
            parent.mkdir()
            root = parent / "store"
            store = DataStore(root)
            store.initialize()
            source = pathlib.Path(tmp) / "capture.html"
            payload = b"<html><body>raw</body></html>"
            source.write_bytes(payload)
            import hashlib
            digest = hashlib.sha256(payload).hexdigest()
            orphan = root / "raw" / f"{digest}.html"
            orphan.write_bytes(payload)
            raw_id, got, created = store.ingest_raw(source, "TEST_SOURCE")
            self.assertEqual(got, digest)
            self.assertTrue(created)
            self.assertTrue(orphan.is_file())
            self.assertEqual(store.verify()["ok"], True)


    def test_daily_predictions_include_all_future_weekday_slots(self):
        script = (ROOT / "orbit/orbit.sh").read_text(encoding="utf-8")
        self.assertIn("09:00 11:00 14:00 16:00 18:00 21:00", script)
        self.assertIn("sort -u", script)
        self.assertIn('[[ "$s" > "$AGORA" ]] || continue', script)
        self.assertNotIn('dt -gt $((JAN * 60))', script)
        dashboard_source = (ROOT / "orbit/dashboard.py").read_text(encoding="utf-8")
        self.assertIn("LEFT JOIN outcomes o ON o.pred_id=p.id", dashboard_source)
        self.assertIn("FUTURO · NÃO SORTEADO", dashboard_source)
        self.assertIn("AGUARDANDO RESULTADO", dashboard_source)
        panel_source = (ROOT / "orbit/painel_inst.py").read_text(encoding="utf-8")
        self.assertIn("futuro · não sorteado", panel_source)
        self.assertIn("resultado confirmado", panel_source)
        self.assertIn("sujeita a viés de seleção", panel_source)

    def test_predictions_filter_is_multiselect_and_uses_only_live_predictions(self):
        con = sqlite3.connect(":memory:")
        con.execute("""CREATE TABLE preds(
            draw_date TEXT, draw_slot TEXT, predictor TEXT, target TEXT,
            k INTEGER, picks TEXT, mode TEXT
        )""")
        con.executemany("INSERT INTO preds VALUES(?,?,?,?,?,?,?)", [
            ("2026-12-21", "18:00", "gap_v1", "G1", 3, "[1,2,3]", "LIVE"),
            ("2026-12-22", "09:00", "freq_all_v1", "G5", 3, "[4,5,6]", "LIVE"),
            ("2026-12-23", "11:00", "gap_v1", "G1", 3, "[7,8,9]", "BACKTEST"),
        ])
        html = painel_inst.secao_previsoes(con)
        for control in ("pf-apuracao", "pf-dia", "pf-semana", "pf-premio", "pf-estrategia"):
            self.assertIn(f"id={control}", html)
        self.assertIn("type=checkbox", html)
        self.assertIn("Marcar todos", html)
        self.assertIn("Limpar seleções", html)
        self.assertIn("Previsões por apuração", html)
        self.assertIn("2026-12-21", html)
        self.assertIn("18:00", html)
        self.assertIn("gap_v1", html)
        self.assertIn("freq_all_v1", html)
        self.assertIn('"G1":"1º prêmio"', html)
        self.assertIn('"G5":"5º prêmio"', html)
        self.assertIn('"X5":"1º ao 5º"', html)
        self.assertIn('TARGET_LABELS[r.target]', html)
        self.assertIn("set.has(String(r[key]))", html)
        self.assertNotIn("id=pf-data", html)
        self.assertNotIn("Data mais recente", html)
        self.assertIn("Os cinco prêmios são alvos posicionais independentes", html)
        self.assertIn("1º ao 5º é o agregado", html)
        # O backtest nao pode ser exibido como previsao LIVE.
        self.assertIn('"date":"2026-12-21"', html)
        self.assertIn('"date":"2026-12-22"', html)
        self.assertNotIn('"date":"2026-12-23"', html)
        con.close()



    def test_calendar_filters_are_embedded_in_institutional_panel(self):
        con = sqlite3.connect(":memory:")
        con.executescript("""
            CREATE TABLE preds(
                id INTEGER PRIMARY KEY, draw_date TEXT, draw_slot TEXT,
                predictor TEXT, target TEXT, mode TEXT, picks TEXT
            );
            CREATE TABLE outcomes(pred_id INTEGER PRIMARY KEY, hit INTEGER);
        """)
        rows = [
            (1, "2026-12-01", "09:00", "gap_v1", "G1", "BACKTEST", "[1,2,3]"),
            (2, "2026-12-02", "11:00", "gap_v1", "G1", "LIVE", "[1,2,3]"),
            (3, "2026-12-03", "09:00", "freq_all_v1", "G5", "BACKTEST", "[4,5,6]"),
        ]
        for row in rows:
            con.execute("INSERT INTO preds VALUES(?,?,?,?,?,?,?)", row)
            con.execute("INSERT INTO outcomes VALUES(?,?)", (row[0], row[0] % 2))
        html = painel_inst.secao_filtros_calendario(con)
        for control in (
            "cal-estrategia", "cal-modo", "cal-horario",
            "cal-semana", "cal-semana-mes", "cal-dia-mes",
            "cal-kpis", "cal-ranking", "cal-lista",
        ):
            self.assertIn(f"id={control}", html)
        self.assertIn("Melhores cortes", html)
        self.assertIn("Sorteios incluídos no filtro", html)
        self.assertIn("gap_v1 G1", html)
        self.assertIn("freq_all_v1 X5", html)
        self.assertIn("somente leitura", html.lower())
        con.close()


    def test_daily_panel_renders_three_strategies_for_all_six_targets(self):
        lab = sqlite3.connect(":memory:")
        lab.executescript("""
            CREATE TABLE preds(mode TEXT,predictor TEXT,target TEXT);
            CREATE TABLE outcomes(pred_id INTEGER,hit INTEGER);
        """)
        x5 = sqlite3.connect(":memory:")
        x5.executescript("""
            CREATE TABLE x5_predictions(
                target TEXT,predictor TEXT,k INTEGER,hit INTEGER
            );
            CREATE TABLE x5_live_predictions(
                id INTEGER PRIMARY KEY,predictor TEXT,target TEXT,k INTEGER,
                draw_date TEXT,draw_slot TEXT,picks TEXT
            );
            CREATE TABLE x5_live_outcomes(prediction_id INTEGER,hit INTEGER);
        """)
        predictors = ("freq_all_v1","freq_recent20_v1","gap_v1","repeat_prev_v1")
        targets = ("G1","G2","G3","G4","G5","X5")
        pid = 1
        dia = []
        for target in targets:
            for index, predictor in enumerate(predictors):
                x5.execute("INSERT INTO x5_predictions VALUES(?,?,3,?)",
                           (target,predictor,(index + 1) % 2))
                if target in ("G2","G3","G4","G5"):
                    x5.execute(
                        "INSERT INTO x5_live_predictions VALUES(?,?,?,?,?,?,?)",
                        (pid,predictor,target,3,"2026-12-22","14:00","[1,2,3]")
                    )
                    pid += 1
                else:
                    legacy_target = "G1" if target == "G1" else "G5"
                    dia.append(("14:00",predictor,legacy_target,"01 · 🦩 02 · 🦅 03 · 🫏",
                                "<span>futuro · não sorteado</span>"))
        html = painel_inst.render_palpites_dia(dia,lab,"2026-12-22",x5)
        labels = {"G1":"1º prêmio","G2":"2º prêmio","G3":"3º prêmio","G4":"4º prêmio","G5":"5º prêmio","X5":"1º ao 5º"}
        for target in targets:
            self.assertIn(f"<b>{labels[target]}</b>",html)
        self.assertEqual(html.count('class="today-strategy"'),18)
        self.assertNotIn("random_v1",html)
        x5.close()
        lab.close()

    def test_cooccurrence_filters_have_no_empty_bank_or_cutoff_controls(self):
        con=sqlite3.connect(":memory:")
        con.execute("CREATE TABLE observations(draw_date TEXT,draw_time TEXT,position INTEGER,milhar TEXT,grupo INTEGER)")
        con.execute("CREATE VIEW v_clean_results AS SELECT * FROM observations")
        for pos,group in enumerate((1,2,3,4,5),1):
            con.execute("INSERT INTO observations VALUES(?,?,?,?,?)",
                        ("2026-12-20","19:00",pos,f"{group:02d}00",group))
        html=painel_inst.secao_coocorrencia(con)
        self.assertIn("PTN · 19h30 (sábado)",html)
        self.assertIn("Dias da semana",html)
        self.assertIn("Dias do mês",html)
        self.assertNotIn("co-bancas",html)
        self.assertNotIn("co-fim",html)
        self.assertNotIn("Até o sorteio",html)
        self.assertNotIn("PT-RIO",html)
        con.close()


    def test_x5_replay_is_incremental_idempotent_and_scores_positional_live(self):
        with tempfile.TemporaryDirectory() as tmp:
            store_db = pathlib.Path(tmp) / "store.db"
            x5_db = pathlib.Path(tmp) / "x5.db"
            con = sqlite3.connect(store_db)
            con.execute("""CREATE TABLE observations(
                id INTEGER PRIMARY KEY, draw_date TEXT, draw_time TEXT,
                position INTEGER, milhar TEXT, grupo INTEGER
            )""")
            con.execute("CREATE VIEW v_clean_results AS SELECT * FROM observations")

            def add_draw(day, slot, offset):
                for pos in range(1, 6):
                    group = ((offset + pos * 3) % 25) + 1
                    dezena = (group - 1) * 4 + 1
                    con.execute(
                        "INSERT INTO observations(draw_date,draw_time,position,milhar,grupo) VALUES(?,?,?,?,?)",
                        (day, slot, pos, f"{dezena:04d}", group)
                    )
            for i in range(1, 16):
                add_draw(f"2026-12-{i:02d}", "09:00", i)
            con.commit()
            engine = ptrio_lab_x5.X5Replay(x5_db)
            engine.initialize()
            first = engine.run(store_db, k=3, min_hist=3, start_date="2026-12-05")
            self.assertEqual(first["draws"], 15)
            self.assertEqual(first["inserted"], 11 * 5 * 6)
            self.assertEqual(first["start_date"], "2026-12-05")
            self.assertTrue(engine.verify()["ok"])
            self.assertEqual(engine.run(store_db, k=3, min_hist=3, start_date="2026-12-05")["inserted"], 0)
            add_draw("2026-12-16", "09:00", 16)
            con.commit()
            grown = engine.run(store_db, k=3, min_hist=3, start_date="2026-12-05")
            self.assertEqual(grown["inserted"], 5 * 6)
            forecast = engine.forecast_live(store_db, "2026-12-17", ["09:00"], k=3, min_hist=3)
            self.assertEqual(forecast["inserted"], 4 * 5)
            self.assertEqual(engine.forecast_live(store_db, "2026-12-17", ["09:00"], k=3, min_hist=3)["inserted"], 0)
            add_draw("2026-12-17", "09:00", 17)
            con.commit()
            engine.run(store_db, k=3, min_hist=3, start_date="2026-12-05")
            scored = engine.score_live(store_db)
            self.assertEqual(scored["scored"], 4 * 5)
            live = engine.live_rows("2026-12-17")
            self.assertEqual(len(live), 20)
            self.assertTrue(all(row["hit"] in (0, 1) for row in live))
            self.assertTrue(all(row["cutoff"] < "2026-12-17 09:00" for row in live))
            self.assertTrue(engine.verify()["ok"])
            con.execute("UPDATE observations SET milhar='9999',grupo=25 WHERE id=1")
            con.commit()
            with self.assertRaises(RuntimeError):
                engine.run(store_db, k=3, min_hist=3, start_date="2026-12-05")
            con.close()

    def test_x5_verifier_detects_row_tampering_even_when_chain_is_intact(self):
        with tempfile.TemporaryDirectory() as tmp:
            store_db=pathlib.Path(tmp)/"store.db"
            x5_db=pathlib.Path(tmp)/"x5.db"
            con=sqlite3.connect(store_db)
            con.execute("""CREATE TABLE observations(
                id INTEGER PRIMARY KEY,draw_date TEXT,draw_time TEXT,
                position INTEGER,milhar TEXT,grupo INTEGER
            )""")
            con.execute("CREATE VIEW v_clean_results AS SELECT * FROM observations")
            for day in range(1,16):
                for pos in range(1,6):
                    group=((day+pos*3)%25)+1
                    dezena=(group-1)*4+1
                    con.execute("INSERT INTO observations(draw_date,draw_time,position,milhar,grupo) VALUES(?,?,?,?,?)",
                                (f"2026-12-{day:02d}","09:00",pos,f"{dezena:04d}",group))
            con.commit()
            engine=ptrio_lab_x5.X5Replay(x5_db)
            engine.initialize()
            engine.run(store_db,k=3,min_hist=3)
            self.assertTrue(engine.verify()["ok"])
            tamper=sqlite3.connect(x5_db)
            tamper.execute("DROP TRIGGER x5_predictions_no_update")
            tamper.execute("UPDATE x5_predictions SET picks='[25]' WHERE id=(SELECT MIN(id) FROM x5_predictions)")
            tamper.commit()
            tamper.close()
            audit=engine.verify()
            self.assertFalse(audit["ok"])
            self.assertTrue(any("conteúdo da linha" in x or "grupos previstos inválidos" in x
                                for x in audit["problems"]),audit["problems"])
            con.close()

    def test_x5_maps_each_prize_position_and_aggregate_separately(self):
        draw=("2026-12-22","09:00",("0001","0005","0009","0013","0017"))
        self.assertEqual(ptrio_lab_x5.target_groups(draw,"G1"),[1])
        self.assertEqual(ptrio_lab_x5.target_groups(draw,"G2"),[2])
        self.assertEqual(ptrio_lab_x5.target_groups(draw,"G3"),[3])
        self.assertEqual(ptrio_lab_x5.target_groups(draw,"G4"),[4])
        self.assertEqual(ptrio_lab_x5.target_groups(draw,"G5"),[5])
        self.assertEqual(ptrio_lab_x5.target_groups(draw,"X5"),[1,2,3,4,5])

    def test_predictions_filter_reads_x5_live_and_replay_history(self):
        legacy=sqlite3.connect(":memory:")
        legacy.execute("""CREATE TABLE preds(
            draw_date TEXT,draw_slot TEXT,predictor TEXT,target TEXT,k INTEGER,picks TEXT,mode TEXT
        )""")
        legacy.execute("INSERT INTO preds VALUES('2026-12-22','16:00','gap_v1','G1',3,'[1,2,3]','LIVE')")
        x5=sqlite3.connect(":memory:")
        x5.executescript("""
            CREATE TABLE x5_live_predictions(
                id INTEGER PRIMARY KEY,draw_date TEXT,draw_slot TEXT,predictor TEXT,target TEXT,k INTEGER,picks TEXT
            );
            CREATE TABLE x5_live_outcomes(prediction_id INTEGER PRIMARY KEY,hit INTEGER);
            CREATE TABLE x5_predictions(
                draw_date TEXT,draw_slot TEXT,target TEXT,predictor TEXT,picks TEXT,
                actual TEXT,hit INTEGER,n_hist INTEGER,cutoff TEXT,k INTEGER
            );
        """)
        x5.execute("INSERT INTO x5_predictions VALUES(?,?,?,?,?,?,?,?,?,?)",
                   ("2026-12-20","09:00","G2","freq_all_v1","[1,2,3]","[2]",1,20,"2026-12-19 21:00",3))
        for i,target in enumerate(("G2","G3","G4","G5"),1):
            x5.execute("INSERT INTO x5_live_predictions VALUES(?,?,?,?,?,?,?)",
                       (i,"2026-12-22","16:00","freq_all_v1",target,3,"[4,5,6]"))
        html=painel_inst.secao_previsoes(legacy,x5)
        for target in ("G1","G2","G3","G4","G5","X5"):
            self.assertIn(target,html)
        self.assertIn('"target":"G2"',html)
        self.assertIn('"target":"G5"',html)
        self.assertIn('class="x5-history"',html)
        self.assertIn("Backtest retroativo",html)
        self.assertIn("2026-12-20",html)
        legacy.close()
        x5.close()


    def test_x5_official_store_readonly_snapshot_benchmark(self):
        import hashlib
        import shutil
        import time
        store = ROOT / "data" / "store" / "data.db"
        if not store.is_file():
            self.skipTest("banco oficial de resultados não versionado neste ambiente")
        original_hash = hashlib.sha256(store.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            snapshot = pathlib.Path(tmp) / "store_snapshot.db"
            x5_db = pathlib.Path(tmp) / "x5_snapshot.db"
            shutil.copy2(store, snapshot)
            started = time.perf_counter()
            engine = ptrio_lab_x5.X5Replay(x5_db)
            engine.initialize()
            result = engine.run(snapshot, k=3, min_hist=12)
            audit = engine.verify()
            elapsed = time.perf_counter() - started
            self.assertGreater(result["draws"], 12)
            self.assertGreater(result["inserted"], 0)
            self.assertTrue(audit["ok"], audit["problems"])
            self.assertEqual(hashlib.sha256(store.read_bytes()).hexdigest(), original_hash)
            print(
                "X5_OFFICIAL_BENCHMARK "
                f"draws={result['draws']} inserted={result['inserted']} "
                f"elapsed={elapsed:.3f}s verify=OK source_sha256={original_hash}"
            )



if __name__ == "__main__":
    unittest.main(verbosity=2)
