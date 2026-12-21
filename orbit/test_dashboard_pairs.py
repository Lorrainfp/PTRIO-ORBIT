#!/usr/bin/env python3
"""Regressoes da entrada, estatistica e comparacao pareada do painel."""
import os
import pathlib
import sqlite3
import sys
import tempfile
import unittest
import json

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runtime"))
sys.path.insert(0, str(ROOT / "orbit"))

import dashboard
import painel_inst
from ptrio_lab_core import binom_sf
from ptrio_data import DataStore


class DashboardPairAudit(unittest.TestCase):
    def test_institutional_hub_exposes_integrated_modules(self):
        html = dashboard.integrated_navigation()
        self.assertIn('id="modulos-integrados"', html)
        for target in (
            "critica.html", "forense.html", "forense_resumo.txt",
            "ptrio_sistema.pdf", "relatorio.pdf", "ptrio_documentos.zip",
            "manifesto_artefatos.json", "plots/h1.png",
            "plots/strategies.png", "plots/heatmap.png", "plots/draws.png",
            "python3 orbit/tela.py", "/integracao",
        ):
            self.assertIn(target, html)
        self.assertIn("não é um segundo painel web", html)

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
        data = painel_inst.comparar_grupos(con, "G5")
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
        self.assertIn('G1 · 1º contra 2º–5º', html)
        self.assertIn('CURRENT=DATA.G5', html)
        self.assertIn('orbit-target-change', html)
        self.assertIn('par-grafico', html)
        self.assertIn('chartRows=ga.rows', html)
        self.assertIn('P(B | A)', html)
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
        self.assertEqual(data["targets"]["G5"]["n"], 12)
        self.assertEqual(set(data["targets"]["G1"]["windows"]), {str(x) for x in range(10, 13)})
        self.assertEqual(data["targets"]["G1"]["windows"]["12"]["used"], 12)
        html_map = painel_inst.secao_mapa_propagacao(con)
        self.assertIn('id=mp-janela type=range', html_map)
        self.assertIn('addEventListener("input",render)', html_map)
        self.assertIn('windows[String(size)]', html_map)
        con.close()

    def test_top_shot_uses_only_complete_draws_and_discloses_denominator(self):
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE observations(draw_date TEXT,draw_time TEXT,position INTEGER,milhar TEXT,grupo INTEGER)")
        con.execute("CREATE VIEW v_clean_results AS SELECT * FROM observations")
        for day, groups in (
            ("2026-12-19", [1, 1, 2, 3, 4]),
            ("2026-12-20", [1, 2, 2, 3, 4]),
        ):
            for pos, group in enumerate(groups, 1):
                con.execute("INSERT INTO observations VALUES(?,?,?,?,?)",
                            (day, "09:00", pos, f"{group:02d}00", group))
        con.execute("INSERT INTO observations VALUES('2026-12-21','09:00',1,'2500',25)")
        html = painel_inst.secao_top_shot(con, 50)
        self.assertIn("Top Shot", html)
        self.assertIn("usados 2 (10 posições)", html)
        self.assertIn("10 posições", html)
        self.assertIn("01 🦩", html)
        self.assertIn("não é previsão", html)
        con.close()

    def test_explorer_filters_period_position_and_search(self):
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE observations(draw_date TEXT,draw_time TEXT,position INTEGER,milhar TEXT,grupo INTEGER)")
        con.execute("CREATE VIEW v_clean_results AS SELECT * FROM observations")
        for day, groups in (
            ("2026-12-19", [1, 8, 2, 3, 4]),
            ("2026-12-20", [8, 8, 2, 3, 4]),
        ):
            for pos, group in enumerate(groups, 1):
                con.execute("INSERT INTO observations VALUES(?,?,?,?,?)",
                            (day, "09:00", pos, f"{group:02d}00", group))
        # Um evento parcial não entra na base do explorador.
        con.execute("INSERT INTO observations VALUES('2026-12-21','09:00',1,'2500',25)")
        html = painel_inst.secao_explorador(con)
        for control in ("ex-janela", "ex-posicao", "ex-ordem", "ex-busca"):
            self.assertIn(f"id={control}", html)
        self.assertIn("Histórico completo", html)
        self.assertIn("G5 · qualquer dos cinco", html)
        self.assertIn("Frequência histórica é descritiva", html)
        con.close()

    def test_operational_section_distinguishes_run_from_source_failure(self):
        data = {"operation": {
            "last_run": {"at": "21/12/2026 19:13", "mode": "auto", "rc": 0, "seconds": 19},
            "collections": [
                {"name": "FONTE_A", "date": "2026-12-21", "at": "21/12/2026 19:13",
                 "result": "salvo", "bytes": 120},
                {"name": "FONTE_B", "date": "2026-12-21", "at": "21/12/2026 19:13",
                 "result": "robots.txt indisponivel: pulado", "bytes": 0},
            ],
            "invalid_run_lines": 0, "invalid_collection_lines": 0
        }}
        html = painel_inst.secao_operacao(data)
        self.assertIn("Rotina", html)
        self.assertIn("OK", html)
        self.assertIn("FONTE_A", html)
        self.assertIn("ATENÇÃO", html)
        self.assertIn("Execução e coleta são verificações diferentes", html)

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


    def test_bank_results_show_five_prizes_and_interactive_filters(self):
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE observations(banca TEXT,draw_date TEXT,draw_time TEXT,position INTEGER,milhar TEXT,grupo INTEGER)")
        con.execute("CREATE VIEW v_clean_results AS SELECT * FROM observations")
        for banca, day, hour, base in (
            ("LOTERJ", "2026-12-20", "09:00", 1),
            ("PT-RIO", "2026-12-21", "11:00", 6),
        ):
            for pos in range(1, 6):
                group = ((base + pos - 2) % 25) + 1
                con.execute("INSERT INTO observations VALUES(?,?,?,?,?,?)",
                            (banca, day, hour, pos, f"{group:02d}00", group))
        html = painel_inst.secao_resultados_bancas(con, "2026-12-21")
        for control in ("rb-banca", "rb-data", "rb-semana", "rb-dia", "rb-premio"):
            self.assertIn(f"id={control}", html)
        self.assertIn("cinco prêmios", html)
        self.assertIn("loterj", html.lower())
        self.assertIn("rb-tabela", html)
        self.assertIn("1º prêmio", html)
        con.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
