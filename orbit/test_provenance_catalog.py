import pathlib
import sqlite3
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "orbit"))

import grupos
import painel_inst


class SharedCatalogAndProvenanceTests(unittest.TestCase):
    def test_catalog_has_exactly_25_groups_and_correct_ostrich_symbol(self):
        self.assertEqual(len(grupos.NAMES), 25)
        self.assertEqual(len(grupos.EMOJIS), 25)
        self.assertEqual(grupos.group_label(1), "01 🐦 Avestruz")
        self.assertEqual(grupos.group_label(25), "25 🐄 Vaca")
        with self.assertRaises(ValueError):
            grupos.group_label(0)

    def test_source_filter_is_not_confused_with_normalized_bank(self):
        con = sqlite3.connect(":memory:")
        con.executescript("""
            CREATE TABLE raw_sources(id INTEGER PRIMARY KEY, source_name TEXT);
            CREATE TABLE observations(id INTEGER PRIMARY KEY, raw_id INTEGER, banca TEXT,
                draw_date TEXT, draw_time TEXT, position INTEGER, milhar TEXT, grupo INTEGER);
            CREATE VIEW v_clean_results AS SELECT * FROM observations;
            INSERT INTO raw_sources VALUES(1,'RESULTADO_FACIL'),(2,'PIX_NOBICHO');
        """)
        for raw_id in (1, 2):
            for pos in range(1, 6):
                group = ((pos + raw_id - 2) % 25) + 1
                con.execute(
                    "INSERT INTO observations(raw_id,banca,draw_date,draw_time,position,milhar,grupo) "
                    "VALUES(?,?,?,?,?,?,?)",
                    (raw_id, "PT-RIO", "2026-12-21", "11:00", pos, f"{group:02d}00", group)
                )
        html = painel_inst.secao_resultados_bancas(con, "2026-12-21")
        self.assertIn("RESULTADO_FACIL", html)
        self.assertIn("PIX_NOBICHO", html)
        self.assertIn("id=rb-fonte", html)
        self.assertIn("r.source===source", html)
        self.assertIn("r.banca===bank", html)
        con.close()

    def test_legacy_fixture_without_raw_sources_remains_readable(self):
        con = sqlite3.connect(":memory:")
        con.executescript("""
            CREATE TABLE observations(banca TEXT,draw_date TEXT,draw_time TEXT,
                position INTEGER,milhar TEXT,grupo INTEGER);
            CREATE VIEW v_clean_results AS SELECT * FROM observations;
            INSERT INTO observations VALUES('PT-RIO','2026-12-21','11:00',1,'0100',1);
        """)
        html = painel_inst.secao_resultados_bancas(con, "2026-12-21")
        self.assertIn("PT-RIO", html)
        self.assertIn("FONTE NÃO IDENTIFICADA", html)
        con.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
