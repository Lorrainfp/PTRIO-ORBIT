#!/usr/bin/env python3
"""Regressoes da entrada, estatistica e comparacao pareada do painel."""
import os
import pathlib
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime
import json
import inspect
import re
import shutil
import subprocess
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runtime"))
sys.path.insert(0, str(ROOT / "orbit"))

import dashboard
import painel_inst
import motor_relacoes
import painel_ux
import artefatos_documentos
import pacote_0048
from ptrio_lab_core import binom_sf
from ptrio_data import DataStore


class DashboardPairAudit(unittest.TestCase):
    def test_todos_chance_and_mixed_exposure_tail(self):
        self.assertAlmostEqual(dashboard.p_acaso("TODOS", 3, positions=1), .12)
        self.assertAlmostEqual(dashboard.p_acaso("TODOS", 3, positions=5), 1 - .88 ** 5)
        probs = [.12, 1 - .88 ** 2]
        self.assertAlmostEqual(
            dashboard.poisson_binomial_sf(1, probs),
            1 - (1 - probs[0]) * (1 - probs[1]),
            places=12,
        )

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

    def test_official_panel_is_single_page_and_not_a_portal_hub(self):
        dashboard_source = (ROOT / "orbit/dashboard.py").read_text(encoding="utf-8")
        panel_source = (ROOT / "orbit/painel_inst.py").read_text(encoding="utf-8")
        self.assertNotIn("hub = integrated_navigation()", dashboard_source)
        self.assertIn('class="orbit-layout"', panel_source)
        self.assertIn('class="orbit-sidebar"', panel_source)
        self.assertIn("sidebar.remove()", painel_ux.SCRIPT)
        self.assertIn('nav.className="orbit-workspace-nav"', painel_ux.SCRIPT)
        self.assertIn('href="#previsoes-apuracao"', panel_source)
        self.assertIn('href="#comparador"', panel_source)
        self.assertIn('href="#documentos"', panel_source)
        for artifact in ("critica.html", "forense.html", "ptrio_sistema.pdf",
                         "relatorio.pdf", "ptrio_documentos.zip", "manifesto_artefatos.json",
                         "plots/h1.png", "plots/strategies.png", "plots/heatmap.png", "plots/draws.png"):
            self.assertIn(artifact, painel_inst.secao_documentos())

    def test_binomial_tail_is_stable_and_matches_lab(self):
        for h, n, p in ((3, 20, .12), (200, 1000, .12), (60, 500, .472)):
            self.assertAlmostEqual(dashboard.sf(h, n, p), binom_sf(h, n, p), places=12)
        self.assertGreater(dashboard.sf(200, 1000, .12), 0.0)
        self.assertEqual(dashboard.sf(1, 0, .12), 0.0)
        self.assertEqual(dashboard.sf(0, 0, .12), 1.0)

    def test_chance_uses_selected_k(self):
        self.assertAlmostEqual(dashboard.p_acaso("G1", 2), 2 / 25)
        self.assertAlmostEqual(dashboard.p_acaso("G5", 1), 1 / 25)
        self.assertAlmostEqual(dashboard.p_acaso("TODOS", 1), 1 - (24 / 25) ** 5)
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
                CREATE TABLE outcomes(pred_id INTEGER PRIMARY KEY,hit INTEGER,actual TEXT);
                INSERT INTO preds VALUES
                  (1,'LIVE','gap_v1','G1',3,99,'2026-12-20','09:00','[1,2,3]'),
                  (2,'LIVE','gap_v1','G1',3,101,'2026-12-20','11:00','[1,2,3]'),
                  (3,'BACKTEST','gap_v1','G2',3,98,'2026-12-19','09:00','[1,2,3]'),
                  (4,'BACKTEST','gap_v1','G3',3,98,'2026-12-19','09:00','[1,2,3]'),
                  (5,'BACKTEST','gap_v1','G4',3,98,'2026-12-19','09:00','[1,2,3]'),
                  (6,'BACKTEST','gap_v1','G5',3,98,'2026-12-19','09:00','[1,2,3]'),
                  (7,'BACKTEST','gap_v1','TODOS',2,98,'2026-12-19','09:00','[1,2]'),
                  (8,'LIVE','gap_v1','G1',3,102,'2026-12-19','09:00','[1,2,3]'),
                  (9,'LIVE','gap_v1','G1',3,103,'2026-12-23','00:00','[1,2,3]'),
                  (10,'LIVE','gap_v1','G1',3,104,'2026-12-24','09:00','[1,2,3]'),\n                  (11,'LIVE','random_v1','G2',3,105,'2026-12-20','10:00','[1,2,3]');
                INSERT INTO outcomes VALUES
                  (1,0,'[1]'),(2,1,'[2]'),(3,0,'[2]'),(4,0,'[3]'),
                  (5,0,'[4]'),(6,0,'[5]'),(7,1,'[1,2,3,4,5]');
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

            old_rev, old_forense, old_datetime = dashboard.REV, dashboard.FORENSE, dashboard.datetime
            class FixedDateTime(old_datetime):
                @classmethod
                def now(cls, tz=None):
                    return cls(2026, 12, 20, 10, 0, tzinfo=tz)
            dashboard.REV = None
            dashboard.FORENSE = None
            dashboard.datetime = FixedDateTime
            try:
                data = dashboard.collect(str(root))
            finally:
                dashboard.REV, dashboard.FORENSE, dashboard.datetime = old_rev, old_forense, old_datetime

            self.assertEqual(data["h1"]["n"], 1)
            self.assertEqual(data["h1"]["hits"], 1)
            self.assertEqual({row["target"] for row in data["strategies"]},
                             {"G1", "G2", "G3", "G4", "G5", "TODOS"})
            self.assertTrue(all(row["n"] == 0 for row in data["strategies"]
                                if row["target"] in {"G2", "G3", "G4", "G5", "TODOS"}))
            todos = next(row for row in data["strategies"] if row["target"] == "TODOS")
            self.assertEqual(todos["exposure"], "5 posições")
            self.assertEqual(data["draws_per_day"], [("2026-12-20", 1)])
            self.assertEqual(data["hourly"][("2026-12-20", "09:00")], 5)
            self.assertEqual(data["hourly"][("2026-12-20", "11:00")], 2)
            statuses = {row["status"] for row in data["today_predictions"]}
            self.assertIn("ATRASADO · SEM RESULTADO VINCULADO", statuses)
            self.assertIn("AGUARDANDO RESULTADO", statuses)
            self.assertIn("FUTURO · NÃO SORTEADO", statuses)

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
        data = painel_inst.comparar_grupos(con, "TODOS")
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
        self.assertIn('Painel A · Jogo do bicho regular', html)
        self.assertIn('Painel B · Federal do jogo do bicho (PT-RIO)', html)
        self.assertIn('par-alvo', html)
        self.assertIn('par-grafico', html)
        self.assertIn('par-inicio type=range', html)
        self.assertIn('par-fim type=range', html)
        self.assertIn('id=par-window-track', html)
        self.assertIn('function sliceWindow(events)', html)
        self.assertIn('const wa=sliceWindow(DATA.regular),wb=sliceWindow(DATA.federal)', html)
        self.assertIn('Amostras independentes', html)
        self.assertNotIn('par-federal', html)
        con.close()


    def test_comparator_splits_regular_and_federal_into_distinct_universes(self):
        con = sqlite3.connect(":memory:")
        con.executescript("""
            CREATE TABLE observations(
                id INTEGER PRIMARY KEY, banca TEXT, draw_date TEXT, draw_time TEXT,
                position INTEGER, milhar TEXT, grupo INTEGER, raw_id INTEGER
            );
            CREATE VIEW v_clean_results AS SELECT * FROM observations;
            CREATE TABLE raw_sources(id INTEGER PRIMARY KEY, source_name TEXT, original_name TEXT);
            INSERT INTO raw_sources VALUES(1, 'OJOGODOBICHO', 'PT-RIO');
            INSERT INTO raw_sources VALUES(2, 'FEDERAL', 'Federal');
        """)
        regular_groups = [8, 24, 1, 2, 3]
        legacy_federal_groups = [7, 9, 10, 11, 12]
        for raw_id, day, hour, groups in (
            (1, "2026-12-22", "09:00", regular_groups),
            (2, "2026-12-23", "20:00", legacy_federal_groups),
        ):
            for pos, group in enumerate(groups, 1):
                con.execute(
                    "INSERT INTO observations VALUES(?,?,?,?,?,?,?,?)",
                    (None, "", day, hour, pos, f"{group:02d}00", group, raw_id),
                )
        with tempfile.TemporaryDirectory() as tmp:
            federal_path = pathlib.Path(tmp) / "nova_orbit" / "data" / "ptrio_federal_dataset.jsonl"
            federal_path.parent.mkdir(parents=True)
            official_groups = [4, 8, 12, 16, 20]
            rows = []
            for pos, group in enumerate(official_groups, 1):
                dezena = f"{((group - 1) * 4 + 1) % 100:02d}"
                rows.append({
                    "evento_id": "2026-12-20|11:00", "concurso": 2026122011,
                    "serie": "PT_RIO_FEDERAL", "data": "2026-12-20",
                    "horario_jogo_bicho": "11:00", "horario_oficial": "11:00",
                    "modalidade": "FEDERAL_JOGO_BICHO", "fonte_primaria": "PT_RIO_RESULT_PAGE",
                    "fonte_secundaria": "PTRIO_INF_BR", "fonte_status": "PUBLICADO_PT_RIO_PROVISORIO",
                    "raw_sha256": "a" * 64, "posicao": pos, "grupo_derivado": group,
                    "milhar": f"{group:02d}{dezena}", "fonte_url": "https://ptrio.inf.br/loteria-federal-jogo-do-bicho/",
                })
            # Fonte de CAIXA e sidecar legado não podem entrar no Painel B.
            rows.append(dict(rows[0], evento_id="caixa", modalidade="LOTERIA_FEDERAL_OFICIAL",
                             fonte_primaria="CAIXA_PORTAL_LOTERIAS"))
            rows.append(dict(rows[0], evento_id="legado", modalidade="FEDERAL_JOGO_BICHO",
                             fonte_primaria="TERCEIRO", fonte_secundaria="OUTRA_FONTE"))
            federal_path.write_text(
                "\n".join(json.dumps(x, ensure_ascii=False) for x in rows) + "\n",
                encoding="utf-8",
            )
            html = painel_inst.secao_comparador(con, tmp)
            payload = html.split("const DATA=", 1)[1].split(",$=id", 1)[0]
            data = json.loads(payload)
            self.assertEqual(len(data["regular"]), 1)
            self.assertEqual(len(data["federal"]), 1)
            self.assertEqual(data["regular"][0]["origin"], "OUTRAS")
            self.assertEqual(data["regular"][0]["groups"], sorted(regular_groups))
            self.assertEqual(data["federal"][0]["origin"], "FEDERAL")
            self.assertEqual(data["federal"][0]["positions"], official_groups)
            self.assertEqual(data["federal"][0]["source"], "PT_RIO_RESULT_PAGE")
            self.assertEqual(data["federal"][0]["modality"], "FEDERAL_JOGO_BICHO")
            self.assertIn("Federal do jogo do bicho (PT-RIO)", html)
            self.assertIn("não é a Loteria Federal da CAIXA", html)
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
        for control in ("co-a", "co-inicio", "co-fim", "co-federal", "co-apuracoes",
                        "co-modalidades", "co-fontes", "co-semana", "co-mes", "co-de",
                        "co-ate", "co-resumo", "co-tabela"):
            self.assertIn(f"id={control}", html)
        self.assertIn("Janela histórica única", html)
        self.assertIn('id=co-window-track', html)
        self.assertIn('TRACK.style.setProperty("--start"', html)
        self.assertIn("limite inicial e o final", html)
        self.assertIn("seus eventos nunca são fundidos", html)
        self.assertNotIn("máximo 3", html)
        with self.assertRaises(ValueError):
            painel_inst.calcular_coocorrencia(events, 26, 3, 4)
        with self.assertRaises(ValueError):
            painel_inst.calcular_coocorrencia(events, 8, 3, 6)
        con.close()

    def test_generated_panel_scripts_filters_charts_and_buttons_parse(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("Node.js não está disponível neste executor")
        con = sqlite3.connect(":memory:")
        con.executescript("""
            CREATE TABLE observations(draw_date TEXT,draw_time TEXT,position INTEGER,milhar TEXT,grupo INTEGER);
            CREATE VIEW v_clean_results AS SELECT * FROM observations;
            CREATE TABLE preds(
                id INTEGER PRIMARY KEY,draw_date TEXT,draw_slot TEXT,predictor TEXT,target TEXT,
                k INTEGER,picks TEXT,mode TEXT,created_at INTEGER
            );
            CREATE TABLE outcomes(pred_id INTEGER PRIMARY KEY,hit INTEGER,actual TEXT);
        """)
        predictors = ("freq_all_v1", "freq_recent20_v1", "gap_v1", "repeat_prev_v1")
        pid = 1
        for day in range(1, 13):
            groups = [8, 24, (day % 25) + 1, ((day + 1) % 25) + 1, ((day + 2) % 25) + 1]
            for pos, group in enumerate(groups, 1):
                con.execute("INSERT INTO observations VALUES(?,?,?,?,?)",
                            (f"2026-12-{day:02d}", "09:00", pos, f"{group:04d}", group))
            for target in ("G1", "TODOS"):
                for method in predictors:
                    picks = json.dumps([((day + j) % 25) + 1 for j in range(3)])
                    con.execute("INSERT INTO preds VALUES(?,?,?,?,?,?,?,?,?)",
                                (pid, f"2026-12-{day:02d}", "09:00", method, target, 3,
                                 picks, "BACKTEST", 100 + pid))
                    con.execute("INSERT INTO outcomes VALUES(?,?,?)",
                                (pid, 0, json.dumps([groups[0]] if target == "G1" else groups)))
                    pid += 1
        html_sections = [
            painel_inst.secao_frequencia_posicional(con),
            painel_inst.secao_coocorrencia(con),
            painel_inst.secao_comparador(con),
            painel_inst.secao_mapa_propagacao(con),
            painel_inst.secao_previsoes(con),
            painel_inst.secao_filtros_calendario(con),
        ]
        freq, co, pair, propagation, predictions, calendar = html_sections
        self.assertIn("Calculando tendência…", freq)
        self.assertIn("countSpark", freq)
        self.assertIn("trendSpark", freq)
        for control in ("freq-alvo", "freq-apuracoes", "freq-modalidades", "freq-fontes", "freq-semana", "freq-mes"):
            self.assertIn(f"id={control}", freq)
        self.assertIn("par-grafico", pair)
        self.assertIn("pf-todos", predictions)
        self.assertIn("pf-limpar", predictions)
        self.assertIn("addEventListener", predictions)
        self.assertIn("cal-ranking", calendar)
        scripts = [painel_ux.SCRIPT]
        for html in html_sections:
            scripts.extend(re.findall(r"<script>(.*?)</script>", html, re.S))
        with tempfile.TemporaryDirectory() as tmp:
            for index, script in enumerate(scripts):
                path = pathlib.Path(tmp) / f"script_{index}.js"
                path.write_text(script, encoding="utf-8")
                result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, f"JavaScript inválido em {path.name}: {result.stderr}")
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
            for target in ("G1", "TODOS"):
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
        self.assertEqual(data["targets"]["TODOS"]["n"], 12)
        self.assertEqual(set(data["targets"]["G1"]["windows"]), {str(x) for x in range(10, 13)})
        self.assertEqual(data["targets"]["G1"]["windows"]["12"]["used"], 12)
        html_map = painel_inst.secao_mapa_propagacao(con)
        self.assertIn('id=mp-janela type=range', html_map)
        self.assertIn('addEventListener("input",render)', html_map)
        self.assertIn('id=mp-posicao type=range', html_map)
        self.assertIn('d.events.slice(pos-size,pos)', html_map)
        con.close()

    def test_source_modality_and_empty_legacy_bank_are_preserved(self):
        con = sqlite3.connect(":memory:")
        con.executescript("""
            CREATE TABLE raw_sources(id INTEGER PRIMARY KEY, source_name TEXT, original_name TEXT);
            CREATE TABLE observations(
                id INTEGER PRIMARY KEY, raw_id INTEGER, banca TEXT, draw_date TEXT,
                draw_time TEXT, position INTEGER, milhar TEXT, grupo INTEGER
            );
            CREATE VIEW v_clean_results AS SELECT * FROM observations;
        """)
        con.execute("INSERT INTO raw_sources VALUES(1,'PT-RIO','20261223T035439Z_PTN.html')")
        for pos, group in enumerate([8, 24, 1, 2, 3], 1):
            con.execute("INSERT INTO observations VALUES(?,?,?,?,?,?,?,?)",
                        (pos, 1, "", "2026-12-22", "09:00", pos, f"{group:04d}", group))
        events = painel_inst.eventos_coocorrencia(con)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["source"], "PT-RIO")
        self.assertEqual(events[0]["modality"], "PTN")
        self.assertEqual(events[0]["bank"], "09:00")
        self.assertEqual(events[0]["apuracao"], "PPT · 09:00")
        self.assertEqual(events[0]["original_banks"], ["[VAZIA]"])
        self.assertEqual(events[0]["positions"], [8, 24, 1, 2, 3])
        freq = painel_inst.secao_frequencia_posicional(con)
        self.assertIn("freq-fim", freq)
        self.assertIn("freq-modalidades", freq)
        self.assertIn("freq-fontes", freq)
        self.assertIn("freq-federal", freq)
        self.assertIn("freq-mes", freq)
        self.assertIn("G1–G5 e TODOS", freq)
        con.close()

    def test_temporal_windows_are_movable_in_both_historical_sections(self):
        con = sqlite3.connect(":memory:")
        con.executescript("""
            CREATE TABLE observations(draw_date TEXT,draw_time TEXT,position INTEGER,milhar TEXT,grupo INTEGER);
            CREATE VIEW v_clean_results AS SELECT * FROM observations;
            CREATE TABLE preds(id INTEGER PRIMARY KEY,mode TEXT,predictor TEXT,target TEXT,k INTEGER,
                               draw_date TEXT,draw_slot TEXT,picks TEXT);
            CREATE TABLE outcomes(pred_id INTEGER PRIMARY KEY,actual TEXT,hit INTEGER);
        """)
        for day in range(1, 13):
            for pos, group in enumerate([8, 24, 1, 2, 3], 1):
                con.execute("INSERT INTO observations VALUES(?,?,?,?,?)",
                            (f"2026-12-{day:02d}", "09:00", pos, f"{group:04d}", group))
        predictors = ("freq_all_v1", "freq_recent20_v1", "gap_v1", "repeat_prev_v1")
        pid = 1
        for day in range(1, 13):
            for target in ("G1", "TODOS"):
                for j, pred in enumerate(predictors):
                    picks = json.dumps([((day + j + k) % 25) + 1 for k in range(3)])
                    con.execute("INSERT INTO preds VALUES(?,?,?,?,?,?,?,?)",
                                (pid, "BACKTEST", pred, target, 3,
                                 f"2026-12-{day:02d}", "09:00", picks))
                    con.execute("INSERT INTO outcomes VALUES(?,?,?)",
                                (pid, json.dumps([day % 25 + 1]), 0))
                    pid += 1
        html_co = painel_inst.secao_coocorrencia(con)
        self.assertIn('id=co-inicio type=range', html_co)
        self.assertIn('id=co-fim type=range', html_co)
        self.assertIn('id=co-federal', html_co)
        self.assertIn("janela cronológica", html_co)
        html_freq = painel_inst.secao_frequencia_posicional(con)
        self.assertIn('id=freq-fim type=range', html_freq)
        html_map = painel_inst.secao_mapa_propagacao(con)
        self.assertIn('id=mp-posicao type=range', html_map)
        self.assertIn("d.events.slice(pos-size,pos)", html_map)
        panel_source = (ROOT / "orbit/painel_inst.py").read_text(encoding="utf-8")
        self.assertNotIn('detalhe("Evolução acumulada por combinação"', panel_source)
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
        self.assertIn("FUTURO · não sorteado", panel_source)
        self.assertIn("Palpites LIVE · futuros, aguardando e atrasados", panel_source)
        self.assertIn("ATRASADO · sem resultado vinculado", panel_source)
        self.assertIn("FUTURO · não sorteado", panel_source)
        self.assertIn("AGUARDANDO resultado", panel_source)
        self.assertIn("orbit-pinned-today", panel_source)

    def test_predictions_filter_is_multiselect_and_separates_live_from_backtest(self):
        con = sqlite3.connect(":memory:")
        con.executescript("""CREATE TABLE preds(
            id INTEGER PRIMARY KEY, draw_date TEXT, draw_slot TEXT, predictor TEXT, target TEXT,
            k INTEGER, picks TEXT, mode TEXT
        );
        CREATE TABLE outcomes(pred_id INTEGER PRIMARY KEY, hit INTEGER, actual TEXT);""")
        con.executemany("INSERT INTO preds VALUES(?,?,?,?,?,?,?,?)", [
            (1, "2026-12-21", "18:00", "gap_v1", "G1", 3, "[1,2,3]", "LIVE"),
            (2, "2026-12-22", "09:00", "freq_all_v1", "G5", 3, "[4,5,6]", "LIVE"),
            (3, "2026-12-22", "11:00", "gap_v1", "G2", 3, "[7,8,9]", "LIVE"),
            (4, "2026-12-22", "14:00", "gap_v1", "G3", 3, "[10,11,12]", "LIVE"),
            (5, "2026-12-22", "16:00", "gap_v1", "G4", 3, "[13,14,15]", "LIVE"),
            (6, "2026-12-22", "18:00", "gap_v1", "TODOS", 3, "[16,17,18]", "LIVE"),
            (7, "2026-12-23", "11:00", "gap_v1", "G1", 3, "[7,8,9]", "BACKTEST"),
        ])
        con.executemany("INSERT INTO outcomes VALUES(?,?,?)", [
            (1, 1, "[2]"), (2, 0, "[9]"), (3, 1, "[8]"),
            (4, 0, "[14]"), (5, 1, "[13]"), (6, 1, "[1,2,3,4,5]"),
            (7, 0, "[11]")
        ])
        html = painel_inst.secao_previsoes(con)
        for control in ("pf-apuracao", "pf-dia", "pf-semana", "pf-premio", "pf-estrategia"):
            self.assertIn(f"id={control}", html)
        self.assertIn("type=checkbox", html)
        self.assertIn("Marcar todos", html)
        self.assertIn("Limpar seleções", html)
        self.assertIn("Previsões e apuração · histórico + ao vivo", html)
        self.assertIn("2026-12-21", html)
        self.assertIn("18:00", html)
        self.assertIn("gap_v1", html)
        self.assertIn("freq_all_v1", html)
        self.assertIn("G1", html)
        self.assertIn("G5", html)
        self.assertIn("set.has(String(r[key]))", html)
        self.assertNotIn("id=pf-data", html)
        self.assertNotIn("Data mais recente", html)
        for target in ("G1", "G2", "G3", "G4", "G5", "TODOS"):
            self.assertIn(target, html)
        self.assertIn("1º prêmio · G1", html)
        self.assertIn("2º prêmio · G2", html)
        self.assertIn("3º prêmio · G3", html)
        self.assertIn("4º prêmio · G4", html)
        self.assertIn("5º prêmio · G5", html)
        self.assertIn("Todos os prêmios · 1º ao 5º", html)
        self.assertIn("TODOS é o agregado dos cinco prêmios", html)

        # BACKTEST aparece como reconstrução histórica, nunca como previsão LIVE.
        self.assertIn('"date":"2026-12-21"', html)
        self.assertIn('"date":"2026-12-22"', html)
        self.assertIn('"date":"2026-12-23"', html)
        self.assertIn("BACKTEST · histórico", html)
        self.assertIn("LIVE · pré-registrada", html)
        self.assertIn("ACERTOU", html)
        self.assertIn("NÃO ACERTOU", html)
        con.close()



    def test_calendar_filters_are_embedded_in_institutional_panel(self):
        con = sqlite3.connect(":memory:")
        con.executescript("""
            CREATE TABLE preds(
                id INTEGER PRIMARY KEY, draw_date TEXT, draw_slot TEXT,
                predictor TEXT, target TEXT, mode TEXT, picks TEXT
            );
            CREATE TABLE outcomes(pred_id INTEGER PRIMARY KEY, hit INTEGER, actual TEXT);
        """)
        rows = [
            (1, "2026-12-01", "09:00", "gap_v1", "G1", "BACKTEST", "[1,2,3]"),
            (2, "2026-12-02", "11:00", "gap_v1", "G2", "LIVE", "[1,2,3]"),
            (3, "2026-12-03", "09:00", "freq_all_v1", "G3", "BACKTEST", "[4,5,6]"),
            (4, "2026-12-04", "09:00", "freq_all_v1", "G4", "BACKTEST", "[4,5,6]"),
            (5, "2026-12-05", "09:00", "freq_all_v1", "G5", "BACKTEST", "[4,5,6]"),
            (6, "2026-12-06", "09:00", "freq_all_v1", "TODOS", "BACKTEST", "[4,5,6]"),
        ]
        actuals = ("[1]", "[2]", "[3]", "[4]", "[5]", "[1,2,3,4,5]")
        for row, actual in zip(rows, actuals):
            con.execute("INSERT INTO preds VALUES(?,?,?,?,?,?,?)", row)
            con.execute("INSERT INTO outcomes VALUES(?,?,?)", (row[0], row[0] % 2, actual))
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
        self.assertIn("gap_v1 G2", html)
        self.assertIn("freq_all_v1 G3", html)
        self.assertIn("freq_all_v1 G4", html)
        self.assertIn("freq_all_v1 G5", html)
        self.assertIn("freq_all_v1 TODOS", html)
        self.assertIn('"chance":0.12', html)
        self.assertIn("somente leitura", html.lower())
        con.close()




    def test_pairwise_engine_uses_one_two_handle_window_and_federal_isolation(self):
        events = [
            {"date": f"2026-12-{day:02d}", "time": "09:00",
             "apuracao": "FED · 11:00" if day in (2, 5) else "PPT · 09:00",
             "origin": "FEDERAL" if day in (2, 5) else "OUTRAS",
             "source": "Federal" if day in (2, 5) else "PT-RIO",
             "modality": "PT", "positions": [8, 24, 1, 2, 3],
             "groups": [1, 2, 3, 8, 24]}
            for day in range(1, 7)
        ]
        scoped = motor_relacoes.filtrar_eventos(events, federal="SEM_FEDERAL")
        self.assertEqual(len(scoped), 4)
        federal = motor_relacoes.filtrar_eventos(events, federal="SOMENTE_FEDERAL")
        self.assertEqual([e["date"] for e in federal], ["2026-12-02", "2026-12-05"])
        window = motor_relacoes.recortar_janela(events, 20, 70)
        self.assertEqual([e["date"] for e in window],
                         ["2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05"])
        result = motor_relacoes.executar_motor(events, 8, "G1", 0, 100, "SEM_FEDERAL")
        self.assertEqual(result["universe_n"], 4)
        self.assertEqual(result["n"], 4)
        self.assertEqual(len(result["rows"]), 24)
        pair = next(x for x in result["rows"] if x["id"] == 24)
        self.assertEqual(pair["both"], 4)
        with_federal = motor_relacoes.executar_motor(events, 8, "G1", 0, 100, "COM_FEDERAL")
        self.assertEqual(with_federal["universe_n"], 6)
        self.assertEqual(with_federal["n"], 4)
        self.assertEqual(with_federal["federal_excluded"], 2)
        only_federal = motor_relacoes.executar_motor(events, 8, "TODOS", 0, 100, "SOMENTE_FEDERAL")
        self.assertEqual(only_federal["universe_n"], 2)
        self.assertEqual(only_federal["n"], 0)
        self.assertEqual(only_federal["federal_excluded"], 2)
        duplicate = dict(events[0], source="PTN-SECOND")
        consolidated = motor_relacoes.filtrar_eventos(events + [duplicate], federal="COM_FEDERAL")
        self.assertEqual(len(consolidated), 6)
        conflict = dict(events[0], source="PTN-CONFLICT",
                        positions=[7, 24, 1, 2, 3], groups=[1, 2, 3, 7, 24])
        self.assertEqual(len(motor_relacoes.filtrar_eventos(events + [conflict])), 5)
        self.assertEqual(motor_relacoes.calcular_relacoes(events + [duplicate], 8, "G1")["n"], 4)
        self.assertEqual(motor_relacoes.classificar_origem_federal("FED · 11:00"), "FEDERAL")
        self.assertEqual(motor_relacoes.classificar_origem_federal("PPT · 09:00"), "OUTRAS")
        self.assertEqual(motor_relacoes.classificar_origem_federal("", "FONTE NÃO IDENTIFICADA"), "NAO_IDENTIFICADA")

    def test_calendar_weekday_buttons_and_federal_filter_are_touch_ready(self):
        con = sqlite3.connect(":memory:")
        con.executescript("""
            CREATE TABLE preds(id INTEGER PRIMARY KEY,mode TEXT,predictor TEXT,target TEXT,k INTEGER,
                               draw_date TEXT,draw_slot TEXT,picks TEXT);
            CREATE TABLE outcomes(pred_id INTEGER PRIMARY KEY,actual TEXT,hit INTEGER);
        """)
        con.execute("INSERT INTO preds VALUES(1,'BACKTEST','freq_all_v1','G1',3,'2026-12-20','11:00','[1,2,3]')")
        con.execute("INSERT INTO outcomes VALUES(1,'[1]',1)")
        html = painel_inst.secao_filtros_calendario(con)
        self.assertIn('id=cal-federal', html)
        self.assertIn('id=cal-weekdays', html)
        self.assertIn('data-weekday=0', html)
        self.assertIn('data-weekday=1', html)
        self.assertIn('min-height:54px', html)
        self.assertNotIn('id=cal-semana></select>', html)
        con.close()


class ApuracaoAndCollectionAttemptTests(unittest.TestCase):
    def test_single_workspace_navigation_and_print_mode_are_injected(self):
        source = (
            "<html><head></head><body><main class='orbit-layout'>"
            "<aside class='orbit-sidebar'>old menu</aside>"
            "<div class='orbit-content'><nav aria-label='Navegação do painel'>old nav</nav>"
            "<header>PT-RIO ORBIT</header><section id='hoje'>Resultados</section>"
            "</div></main></body></html>"
        )
        rendered = painel_ux.enhance(source)
        self.assertIn("ORBIT Workspace UX v2", rendered)
        self.assertIn("sidebar.remove()", rendered)
        self.assertIn("orbit-workspace-nav", rendered)
        self.assertIn("@media print", rendered)
        self.assertIn('root.dataset.orbitWorkspace="2"', rendered)
        self.assertEqual(painel_ux.enhance(rendered), rendered)

    def test_event_grouping_normalizes_equivalent_time_formats_and_keeps_raw_values(self):
        con = sqlite3.connect(":memory:")
        con.executescript("""
            CREATE TABLE observations(
                id INTEGER PRIMARY KEY, banca TEXT, draw_date TEXT, draw_time TEXT,
                position INTEGER, milhar TEXT, grupo INTEGER
            );
            CREATE VIEW v_clean_results AS SELECT * FROM observations;
        """)
        for pos, group in enumerate([8, 24, 1, 2, 3], 1):
            slot = "9:00" if pos == 1 else "09:00"
            con.execute("INSERT INTO observations VALUES(?,?,?,?,?,?,?)",
                        (pos, "", "2026-12-22", slot, pos, f"{group:04d}", group))
        events = painel_inst.eventos_coocorrencia(con)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["time"], "09:00")
        self.assertEqual(events[0]["time_original"], ["09:00", "9:00"])
        self.assertEqual(events[0]["apuracao"], "PPT · 09:00")
        self.assertEqual(events[0]["origin"], "OUTRAS")
        con.close()

    def test_time_normalization_is_format_only_and_never_guesses_an_apuracao(self):
        self.assertEqual(painel_inst.normalizar_horario("9:00"), "09:00")
        self.assertEqual(painel_inst.normalizar_horario("09h20"), "09:20")
        self.assertEqual(painel_inst.normalizar_horario("09:20:00"), "09:20")
        self.assertEqual(painel_inst.normalizar_horario("25:00"), "25:00")
        self.assertEqual(painel_inst.normalizar_horario("hora incerta"), "hora incerta")
        self.assertEqual(
            painel_inst.classificar_apuracao("2026-12-23", "09:20"),
            "NÃO IDENTIFICADA · 09:20",
        )

    def test_frequency_initial_table_assigns_the_same_competition_rank_to_ties(self):
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE observations(draw_date TEXT,draw_time TEXT,position INTEGER,milhar TEXT,grupo INTEGER)")
        con.execute("CREATE VIEW v_clean_results AS SELECT * FROM observations")
        for pos, group in enumerate([8, 24, 1, 2, 3], 1):
            con.execute("INSERT INTO observations VALUES(?,?,?,?,?)",
                        ("2026-12-22", "09:00", pos, f"{group:04d}", group))
        html = painel_inst.secao_frequencia_posicional(con)
        rows = re.findall(r"<tr><td>G1</td><td>.*?</td><td>(\d+)</td><td>.*?</td><td>(\d+)</td>", html)
        tied = [rank for count, rank in rows if count == "0"]
        self.assertEqual(len(tied), 24)
        self.assertEqual(set(tied), {"2"})
        con.close()

    def test_frequency_ranks_share_position_when_counts_tie(self):
        source = inspect.getsource(painel_inst.secao_frequencia_posicional)
        self.assertIn("initial_positions[group] = current_position", source)
        self.assertIn("r.rank=displayRank", source)
        self.assertIn("r.rank+'</td>", source)

    def test_health_reads_epoch_ts_and_reports_captures_separately(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "data/raw_in/COLETA_AUTOMATICA").mkdir(parents=True)
            now = 1_800_000_000
            from datetime import timezone
            captured = datetime.fromtimestamp(now - 1800, timezone.utc).isoformat().replace("+00:00", "Z")
            (root / "data/runs.jsonl").write_text(
                json.dumps({"ts": now - 3600, "modo": "auto", "rc": 0, "seg": 120}) + "\n"
                + json.dumps({"ts": now - 90000, "modo": "auto", "rc": 0, "seg": 60}) + "\n",
                encoding="utf-8",
            )
            (root / "data/raw_in/COLETA_AUTOMATICA/COLETA_LOG.jsonl").write_text(
                json.dumps({"ts": captured, "site": "PIXNOBICHO", "resultado": "salvo"}) + "\n"
                + json.dumps({"ts": captured, "site": "RESULTADO_FACIL", "resultado": "robots.txt indisponivel: pulado"}) + "\n",
                encoding="utf-8",
            )
            health = pacote_0048.health(str(root), now=now)
            self.assertEqual(health["runs24"], 1)
            self.assertEqual(health["attempts24"], 2)
            self.assertEqual(health["captures24"], 1)
            self.assertAlmostEqual(health["minutes24"], 2.0)

    def test_apuracao_names_are_derived_from_day_and_slot(self):
        self.assertEqual(painel_inst.classificar_apuracao("2026-12-23", "09:00"), "PPT · 09:00")
        self.assertEqual(painel_inst.classificar_apuracao("2026-12-23", "21:00"), "COR/Corujinha · 21:00")
        self.assertEqual(painel_inst.classificar_apuracao("2026-12-23", "18:00"), "NÃO IDENTIFICADA · 18:00")
        self.assertEqual(painel_inst.classificar_apuracao("2026-12-26", "19:00"), "PTN · 19:00")
        self.assertEqual(painel_inst.classificar_apuracao("2026-12-27", "14:00"), "PT · 14:00")
        self.assertEqual(painel_inst.classificar_apuracao("2026-12-23", "20:00"), "FED · 20:00")
        self.assertEqual(painel_inst.classificar_apuracao("2026-12-27", "11:00"), "FED · 11:00")
        self.assertEqual(painel_inst.classificar_apuracao("2026-12-26", "20:00"), "NÃO IDENTIFICADA · 20:00")

    def test_live_csv_hides_legacy_todos_triple_when_double_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            lab_db = pathlib.Path(tmp) / "lab.db"
            store_db = pathlib.Path(tmp) / "store.db"
            con = sqlite3.connect(lab_db)
            con.executescript("""
                CREATE TABLE preds(
                    id INTEGER PRIMARY KEY, mode TEXT, draw_date TEXT, draw_slot TEXT,
                    predictor TEXT, target TEXT, k INTEGER, picks TEXT, created_at INTEGER
                );
                CREATE TABLE outcomes(pred_id INTEGER, hit INTEGER);
            """)
            con.execute("INSERT INTO preds VALUES(1,'LIVE','2026-12-23','21:00','freq_all_v1','TODOS',3,'[1,2,3]',1)")
            con.execute("INSERT INTO preds VALUES(2,'LIVE','2026-12-23','21:00','freq_all_v1','TODOS',2,'[4,5]',2)")
            con.execute("INSERT INTO preds VALUES(3,'LIVE','2026-12-22','21:00','freq_all_v1','TODOS',3,'[6,7,8]',3)")
            con.commit()
            con.close()
            con = sqlite3.connect(store_db)
            con.executescript("""
                CREATE TABLE v_clean_results(draw_date TEXT,draw_time TEXT,position INTEGER,milhar TEXT,grupo INTEGER,raw_id INTEGER);
                CREATE TABLE raw_sources(id INTEGER,source_name TEXT);
            """)
            con.close()
            pacote_0048.export_csv(tmp, str(store_db), str(lab_db), str(pathlib.Path(tmp) / "exports"))
            lines = (pathlib.Path(tmp) / "exports/previsoes_live.csv").read_text(encoding="utf-8-sig").splitlines()
            current = [x for x in lines if x.startswith("2026-12-23;")]
            legacy = [x for x in lines if x.startswith("2026-12-22;")]
            self.assertEqual(len(current), 1)
            self.assertIn(";TODOS;2;", current[0])
            self.assertEqual(legacy, [])
            check = sqlite3.connect(lab_db)
            self.assertEqual(check.execute("SELECT COUNT(*) FROM preds").fetchone()[0], 3)
            check.close()

    def test_previsoes_oculta_trinca_legacy_quando_dupla_nova_existe(self):
        class FakeLab:
            def execute(self, _query):
                return [
                    ("LIVE", "2026-12-23", "21:00", "freq_all_v1", "TODOS", 3,
                     "[1,2,3]", None, "[]"),
                    ("LIVE", "2026-12-23", "21:00", "freq_all_v1", "TODOS", 2,
                     "[4,5]", None, "[]"),
                    ("LIVE", "2026-12-23", "21:00", "freq_all_v1", "G1", 3,
                     "[6,7,8]", None, "[]"),
                    ("LIVE", "2026-12-22", "21:00", "freq_all_v1", "TODOS", 3,
                     "[9,10,11]", 1, "[9,10]"),
                ]
        html = painel_inst.secao_previsoes(FakeLab())
        self.assertIn('"picks":[4,5]', html)
        self.assertNotIn('"picks":[1,2,3]', html)
        self.assertIn('"picks":[6,7,8]', html)
        self.assertIn('"legacy":true', html)
        self.assertIn("LEGADO · REGRA ANTERIOR", html)

    def test_federal_dataset_is_rendered_separately_from_unknown_third_party_draws(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp) / "data/store"
            base.mkdir(parents=True)
            official = {
                "modalidade":"LOTERIA_FEDERAL_OFICIAL",
                "fonte_primaria":"CAIXA_PORTAL_LOTERIAS",
                "concurso":6109,"data":"2026-10-14","posicao":1,
                "bilhete":"087637","milhar":"7637","grupo_derivado":10,
                "raw_sha256":"a"*64,
            }
            unknown = {
                "data":"23/12/2026","hora":"20:00","posicao":1,"milhar":"8019",
                "grupo":25,"calendario":"REGULAR","source_name":"OJOGODOBICHO","raw_id":10,
            }
            (base / "federal_caixa_dataset.jsonl").write_text(
                json.dumps(official, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            (base / "federal_dataset.jsonl").write_text(
                json.dumps(unknown, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            federal_html = painel_inst.secao_dataset_federal(tmp)
            unknown_html = painel_inst.secao_dataset_desconhecida(tmp)
            self.assertIn("Pesquisa Federal · Loteria Federal oficial", federal_html)
            self.assertIn("6109", federal_html)
            self.assertIn("087637", federal_html)
            self.assertNotIn("8019", federal_html)
            self.assertIn("Pesquisa desconhecida", unknown_html)
            self.assertIn("8019", unknown_html)
            self.assertNotIn("087637", unknown_html)

    def test_collection_attempt_is_visible_without_result_rows(self):
        day = "2026-12-23"
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp) / "data/raw_in/COLETA_AUTOMATICA"
            pix_dir = base / "PIXNOBICHO" / day
            pix_dir.mkdir(parents=True)
            raw_name = "20261223T112226Z.html"
            (pix_dir / raw_name).write_text(
                "<html><body><p>Hoje (quarta-feira, 23 de dezembro de 2026), "
                "a PT Rio sorteia às 09:20, 11:20, 14:20, 16:00 e 21:20.</p>"
                "<p>atualizado às 08:18</p></body></html>",
                encoding="utf-8",
            )
            records = [
                {"site":"PIXNOBICHO","data":day,"resultado":"salvo","bytes":2000,
                 "arquivo":"/runner/data/raw_in/COLETA_AUTOMATICA/PIXNOBICHO/"+day+"/"+raw_name,
                 "ts":"2026-12-23T11:22:26Z"},
                {"site":"OJOGODOBICHO","data":day,"resultado":"salvo","bytes":1000,
                 "arquivo":"/runner/data/raw_in/COLETA_AUTOMATICA/OJOGODOBICHO/"+day+"/x.html",
                 "ts":"2026-12-23T11:22:32Z"},
                {"site":"RESULTADO_FACIL","data":day,"resultado":"robots.txt indisponivel: pulado",
                 "ts":"2026-12-23T11:22:25Z"},
            ]
            (base / "COLETA_LOG.jsonl").write_text(
                "\n".join(json.dumps(x, ensure_ascii=False) for x in records) + "\n",
                encoding="utf-8",
            )
            view = painel_inst.secao_tentativas_atualizacao(
                tmp, day, {}, datetime.fromisoformat("2026-12-23T08:22:26-03:00"))
            self.assertIn("Última captura PixNoBicho", view)
            self.assertIn("Horário futuro", view)
            self.assertIn("08:22:26", view)
            self.assertIn("08:18", view)
            self.assertIn("NÃO IDENTIFICADA · 09:20", view)
            self.assertIn("COR/Corujinha · 21:20", view)
            self.assertIn("Horário futuro", view)
            self.assertIn("Bloqueado: robots.txt indisponível", view)
            self.assertIn("Página capturada", view)
            vencida = painel_inst.secao_tentativas_atualizacao(
                tmp, day, {}, datetime.fromisoformat("2026-12-23T10:00:00-03:00"))
            self.assertIn("Horário já passou; última captura foi antes dele", vencida)


if __name__ == "__main__":
    unittest.main(verbosity=2)
