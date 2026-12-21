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
                    sha256 TEXT, stored_rel TEXT
                );
                CREATE TABLE observations(
                    id INTEGER PRIMARY KEY, draw_date TEXT, draw_time TEXT,
                    position INTEGER, milhar TEXT, grupo INTEGER, banca TEXT,
                    run_id INTEGER, raw_id INTEGER
                );
            """)
            captures = [
                ("OJOGODOBICHO", "20261220T052925Z.html", "1086", 22, 64),
                ("OJOGODOBICHO", "20261220T193815Z.html", "8374", 19, 73),
                ("RESULTADO_FACIL", "20261221T024441Z.html", "8374", 19, 86),
                ("BANCA_TESTE", "20261221T024500Z.html", "1086", 22, 87),
            ]
            for i, (source, name, milhar, group, run) in enumerate(captures, 1):
                rel = "raw/" + str(i) + ".html"
                payload = ("<html><body>Resultado " + milhar + "</body></html>").encode()
                with open(os.path.join(store, rel), "wb") as f:
                    f.write(payload)
                sha = hashlib.sha256(payload).hexdigest()
                con.execute(
                    "INSERT INTO raw_sources VALUES(?,?,?,?,?)",
                    (i, source, name, sha, rel),
                )
                banca = "BANCA_TESTE" if source == "BANCA_TESTE" else "PT-RIO"
                con.execute(
                    "INSERT INTO observations(draw_date,draw_time,position,milhar,grupo,banca,run_id,raw_id) "
                    "VALUES(?,?,?,?,?,?,?,?)",
                    ("2026-12-20", "09:00", 1, milhar, group, banca, run, i),
                )
            # Um raw simbolico deve ser detectado, nunca seguido.
            target = os.path.join(store, "raw", "1.html")
            link = os.path.join(store, "raw", "5.html")
            os.symlink(target, link)
            with open(target, "rb") as fh:
                payload = fh.read()
            sha = hashlib.sha256(payload).hexdigest()
            con.execute("INSERT INTO raw_sources VALUES(?,?,?,?,?)",
                        (5, "OJOGODOBICHO", "20261221T030000Z.html", sha, "raw/5.html"))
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
            self.assertEqual(report["summary"]["events"], 3)
            self.assertEqual(report["summary"]["divergent_events"], 1)
            self.assertEqual(report["summary"]["raw_files"], 5)
            self.assertEqual(report["summary"]["raw_symlink_files"], 1)
            self.assertEqual(report["summary"]["raw_unreferenced_files"], 0)
            self.assertEqual(report["summary"]["repeated_observations"], 1)
            self.assertEqual(report["summary"]["same_source_conflicts"], 1)
            self.assertEqual(report["summary"]["raw_missing_files"], 0)
            self.assertEqual(report["summary"]["hash_mismatch_files"], 0)
            self.assertEqual(report["summary"]["milhar_not_found_observations"], 0)
            self.assertEqual(report["summary"]["group_mismatch_observations"], 0)
            self.assertTrue(all(x["hash_ok"] for e in report["events"] for x in e["observations"] if not x["raw_symlink"]))
            symlink = next(x for x in report["raw_file_details"] if x["raw_id"] == 5)
            self.assertTrue(symlink["raw_symlink"])
            self.assertEqual(symlink["read_error"], "symlink recusado")
            _, html_path = forense.gerar(root)
            self.assertTrue(os.path.isfile(html_path))
            after = sqlite3.connect(db).execute("SELECT COUNT(*) FROM observations").fetchone()[0]
            self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
