#!/usr/bin/env python3
import hashlib
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forense


class ForenseTest(unittest.TestCase):
    def test_group_mapping(self):
        self.assertEqual(forense.grupo_calculado("1086"), 22)
        self.assertEqual(forense.grupo_calculado("8374"), 19)
        self.assertEqual(forense.grupo_calculado("0000"), 25)
        self.assertEqual(forense.grupo_calculado("0001"), 1)

    def test_read_only_audit_and_html_evidence(self):
        with tempfile.TemporaryDirectory() as root:
            store = os.path.join(root, "data", "store")
            rawdir = os.path.join(store, "raw")
            os.makedirs(rawdir)
            db = os.path.join(store, "data.db")
            con = sqlite3.connect(db)
            con.executescript("""
                CREATE TABLE raw_sources(
                    id INTEGER PRIMARY KEY, source_name TEXT, original_name TEXT,
                    sha256 TEXT, stored_rel TEXT, ingested_at INTEGER NOT NULL
                );
                CREATE TABLE observations(
                    id INTEGER PRIMARY KEY, draw_date TEXT, draw_time TEXT,
                    position INTEGER, milhar TEXT, grupo INTEGER, banca TEXT,
                    run_id INTEGER, raw_id INTEGER
                );
                CREATE TABLE parse_runs(
                    id INTEGER PRIMARY KEY, raw_id INTEGER, parser_name TEXT,
                    parser_version TEXT, run_at INTEGER, rows_total INTEGER,
                    rows_ok INTEGER, rows_rejected INTEGER
                );
                CREATE TABLE rejected_rows(
                    id INTEGER PRIMARY KEY, run_id INTEGER, row_number INTEGER,
                    reason TEXT, row_json TEXT
                );
                CREATE TABLE quarantine(observation_id INTEGER PRIMARY KEY,divergence_id INTEGER);
            """)
            captures = [
                ("OJOGODOBICHO", "20261220T052925Z.html", "1086", 22, 64),
                ("OJOGODOBICHO", "20261220T193815Z.html", "8374", 19, 73),
                ("RESULTADO_FACIL", "20261221T024441Z.html", "8374", 19, 86),
                ("BANCA_TESTE", "LEGACY.html", "1086", 22, 87),
            ]
            for i, (source, name, milhar, group, run) in enumerate(captures, 1):
                rel = "raw/" + str(i) + ".html"
                payload = ("<html><body>Resultado " + milhar + "</body></html>").encode()
                with open(os.path.join(store, rel), "wb") as f:
                    f.write(payload)
                sha = hashlib.sha256(payload).hexdigest()
                con.execute(
                    "INSERT INTO raw_sources VALUES(?,?,?,?,?,?)",
                    (i, source, name, sha, rel, 1797782400 + i),
                )
                banca = "BANCA_TESTE" if source == "BANCA_TESTE" else "PT-RIO"
                con.execute(
                    "INSERT INTO observations(draw_date,draw_time,position,milhar,grupo,banca,run_id,raw_id) "
                    "VALUES(?,?,?,?,?,?,?,?)",
                    ("2026-12-20", "09:00", 1, milhar, group, banca, run, i),
                )
            con.execute("INSERT INTO quarantine VALUES(1,1)")
            con.execute("INSERT INTO parse_runs VALUES(1,1,'TEST','1',100,2,1,1)")
            con.execute("INSERT INTO rejected_rows VALUES(?,?,?,?,?)",
                        (1, 1, 2, "grupo_invalido", '{"grupo":99}'))
            # Um raw simbolico deve ser detectado, nunca seguido.
            target = os.path.join(store, "raw", "1.html")
            link = os.path.join(store, "raw", "5.html")
            os.symlink(target, link)
            with open(target, "rb") as fh:
                payload = fh.read()
            sha = hashlib.sha256(payload).hexdigest()
            con.execute("INSERT INTO raw_sources VALUES(?,?,?,?,?,?)",
                        (5, "OJOGODOBICHO", "20261221T030000Z.html", sha, "raw/5.html", 1797782400))
            con.execute(
                "INSERT INTO observations(draw_date,draw_time,position,milhar,grupo,banca,run_id,raw_id) "
                "VALUES(?,?,?,?,?,?,?,?)",
                ("2026-12-21", "09:00", 1, "1086", 22, "PT-RIO", 88, 5),
            )
            con.commit()
            con.close()

            before = sqlite3.connect(db).execute("SELECT COUNT(*) FROM observations").fetchone()[0]
            report = forense.audit(root)
            self.assertEqual(report["summary"]["observations"], 5)
            self.assertEqual(report["summary"]["quarantined_observations"], 1)
            self.assertEqual(report["summary"]["events"], 3)
            self.assertEqual(report["summary"]["divergent_events"], 1)
            self.assertEqual(report["summary"]["raw_files"], 5)
            self.assertEqual(report["summary"]["raw_symlink_files"], 1)
            self.assertEqual(report["summary"]["raw_unreferenced_files"], 0)
            self.assertEqual(report["summary"]["raw_without_parse_run"], 4)
            self.assertEqual(report["summary"]["parse_rows_rejected"], 1)
            self.assertEqual(len(report["rejected_rows"]), 1)
            self.assertEqual(report["rejected_rows"][0]["reason"], "grupo_invalido")
            self.assertEqual(report["summary"]["repeated_observations"], 1)
            self.assertEqual(report["summary"]["same_source_conflicts"], 1)
            self.assertEqual(report["summary"]["raw_missing_files"], 0)
            self.assertEqual(report["summary"]["hash_mismatch_files"], 0)
            self.assertEqual(report["summary"]["milhar_not_found_observations"], 0)
            self.assertEqual(report["summary"]["group_mismatch_observations"], 0)
            self.assertTrue(all(x["hash_ok"] for e in report["events"] for x in e["observations"] if not x["raw_symlink"]))
            legacy = next(x for e in report["events"] for x in e["observations"] if x["raw_id"] == 4)
            self.assertIsNone(legacy["captured_at_utc"])
            self.assertTrue(next(x for e in report["events"] for x in e["observations"] if x["raw_id"] == 1)["is_quarantined"])
            self.assertFalse(legacy["is_quarantined"])
            self.assertEqual(legacy["capture_time_basis"], "ingested_at_only")
            self.assertEqual(legacy["ingested_at_utc"], "2026-12-20T16:00:04+00:00")
            symlink = next(x for x in report["raw_file_details"] if x["raw_id"] == 5)
            self.assertTrue(symlink["raw_symlink"])
            self.assertEqual(symlink["read_error"], "symlink recusado")
            _, html_path = forense.gerar(root)
            self.assertTrue(os.path.isfile(html_path))
            with open(html_path, encoding="utf-8") as fh:
                self.assertIn("grupo_invalido", fh.read())
            after = sqlite3.connect(db).execute("SELECT COUNT(*) FROM observations").fetchone()[0]
            self.assertEqual(before, after)


    def test_pixnobicho_previous_day_last_result_is_no_result_capture(self):
        html = r"""<script>self.__next_f.push([1,
        "\"pt-rio\":{\"prizes\":{},\"lastResult\":{\"time\":\"21:20\",\"date\":\"19-12-26\"}}"
        ])</script>"""
        with tempfile.TemporaryDirectory() as root:
            runtime = os.path.join(root, "runtime")
            os.makedirs(runtime)
            source_parser = os.path.join(os.path.dirname(__file__), "..", "runtime", "ptrio_parsers.py")
            with open(source_parser, encoding="utf-8") as src, open(
                    os.path.join(runtime, "ptrio_parsers.py"), "w", encoding="utf-8") as dst:
                dst.write(src.read())
            result = forense.diagnose_zero_rows(
                root, "PIXNOBICHO", html, "20261220T052925Z.html"
            )
        self.assertEqual(result["classification"], "SEM_RESULTADO_ATUAL_NO_CAPTURA")
        self.assertEqual(result["source_last_result_date"], "2026-12-19")

    def test_pixnobicho_current_day_result_without_rows_stays_blocked(self):
        html = r"""<script>"pt-rio":{"prizes":{},"lastResult":{"time":"09:20","date":"20-12-26"}}</script>"""
        with tempfile.TemporaryDirectory() as root:
            runtime = os.path.join(root, "runtime")
            os.makedirs(runtime)
            source_parser = os.path.join(os.path.dirname(__file__), "..", "runtime", "ptrio_parsers.py")
            with open(source_parser, encoding="utf-8") as src, open(
                    os.path.join(runtime, "ptrio_parsers.py"), "w", encoding="utf-8") as dst:
                dst.write(src.read())
            result = forense.diagnose_zero_rows(
                root, "PIXNOBICHO", html, "20261220T052925Z.html"
            )
        self.assertEqual(result["classification"], "RESULTADO_ATUAL_EMBEDDED_NAO_PARSEADO")

    def test_resultado_facil_explicit_no_result_is_classified(self):
        with tempfile.TemporaryDirectory() as root:
            runtime = os.path.join(root, "runtime")
            os.makedirs(runtime)
            source_parser = os.path.join(os.path.dirname(__file__), "..", "runtime", "ptrio_parsers.py")
            with open(source_parser, encoding="utf-8") as src, open(
                    os.path.join(runtime, "ptrio_parsers.py"), "w", encoding="utf-8") as dst:
                dst.write(src.read())
            result = forense.diagnose_zero_rows(
                root, "RESULTADO_FACIL",
                '<html><img alt="Nenhum Resultado Encontrado"></html>',
                "20261221T100300Z.html"
            )
        self.assertEqual(result["classification"], "SEM_RESULTADO_ATUAL_NO_CAPTURA")

    def test_capture_before_draw_is_temporally_quarantined(self):
        row = {
            "captured_at_utc": "2026-12-20T05:29:25+00:00",
            "draw_date": "2026-12-20",
            "draw_time": "18:00",
        }
        self.assertTrue(forense.is_temporally_quarantined(row))
        row["captured_at_utc"] = "2026-12-20T21:30:00+00:00"
        self.assertFalse(forense.is_temporally_quarantined(row))

    def test_zero_row_diagnostic_distinguishes_result_label_without_rows(self):
        with tempfile.TemporaryDirectory() as root:
            runtime = os.path.join(root, "runtime")
            os.makedirs(runtime)
            source_parser = os.path.join(os.path.dirname(__file__), "..", "runtime", "ptrio_parsers.py")
            with open(source_parser, encoding="utf-8") as src, open(
                    os.path.join(runtime, "ptrio_parsers.py"), "w", encoding="utf-8") as dst:
                dst.write(src.read())
            html = """<html><body><p>Deu no poste das 9 h PT Rio 20/12/2026</p>
            <table><tr><th>Posição</th><th>Milhar</th><th>Grupo</th></tr></table>
            </body></html>"""
            result = forense.diagnose_zero_rows(root, "PIXNOBICHO", html)
            self.assertEqual(result["classification"], "ROTULO_DE_RESULTADO_SEM_LINHAS_VALIDAS")
            self.assertEqual(result["labels"], 1)
            self.assertEqual(result["parsed_rows"], 0)


if __name__ == "__main__":
    unittest.main()
