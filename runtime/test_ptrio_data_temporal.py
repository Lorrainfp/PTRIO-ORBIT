import sqlite3
import tempfile
import unittest
from pathlib import Path

from ptrio_data import DataStore


class TemporalQuarantineViewTests(unittest.TestCase):
    def test_view_migration_excludes_pre_draw_without_deleting_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = DataStore(Path(tmp) / "store")
            store.initialize()

            with sqlite3.connect(store.db) as con:
                # Simula o esquema antigo: apenas a quarentena por divergência.
                con.execute("DROP VIEW v_clean_results")
                con.execute("DROP VIEW v_temporal_quarantine")
                con.execute(
                    "CREATE VIEW v_clean_results AS "
                    "SELECT * FROM observations "
                    "WHERE id NOT IN (SELECT observation_id FROM quarantine)"
                )
                raws = [
                    (1, "a" * 64, 10, "OJOGODOBICHO", "20261220T052925Z.html",
                     "raw/a.html", 1797782400),
                    (2, "b" * 64, 10, "PIXNOBICHO", "20261220T213000Z.html",
                     "raw/b.html", 1797782401),
                ]
                con.executemany(
                    "INSERT INTO raw_sources VALUES(?,?,?,?,?,?,?)", raws
                )
                con.executemany(
                    "INSERT INTO parse_runs VALUES(?,?,?,?,?,?,?,?)",
                    [
                        (1, 1, "test", "1", 1797782400, 1, 1, 0),
                        (2, 2, "test", "1", 1797782401, 1, 1, 0),
                    ],
                )
                con.executemany(
                    "INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?)",
                    [
                        (1, 1, 1, "PT-RIO", "2026-12-20", "18:00", 1, "1086", 22),
                        (2, 2, 2, "PT-RIO", "2026-12-20", "18:00", 1, "8374", 19),
                    ],
                )

            self.assertTrue(store.ensure_views())
            with sqlite3.connect(store.db) as con:
                temporal = [r[0] for r in con.execute(
                    "SELECT observation_id FROM v_temporal_quarantine ORDER BY observation_id"
                )]
                clean = [r[0] for r in con.execute(
                    "SELECT id FROM v_clean_results ORDER BY id"
                )]
                original_count = con.execute("SELECT COUNT(*) FROM observations").fetchone()[0]
                log_count = con.execute("SELECT COUNT(*) FROM ingest_log").fetchone()[0]

            self.assertEqual(temporal, [1])
            self.assertEqual(clean, [2])
            self.assertEqual(original_count, 2)
            self.assertEqual(log_count, 1)
            self.assertFalse(store.ensure_views())
            self.assertEqual(store.report()["em_quarentena_temporal"], 1)
            self.assertEqual(store.report()["em_quarentena"], 1)
            self.assertEqual(store.report()["resultados_limpos"], 1)


if __name__ == "__main__":
    unittest.main()
