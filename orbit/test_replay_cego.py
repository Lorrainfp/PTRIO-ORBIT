import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from orbit.replay_cego import (
    TARGETS, freeze_next, prepare, reveal_next, verify,
)


def make_store(path, count=16, mutate_future=False):
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE observations(id INTEGER PRIMARY KEY, draw_date TEXT, draw_time TEXT,
            position INTEGER, milhar TEXT, grupo INTEGER, banca TEXT);
        CREATE VIEW v_clean_results AS
            SELECT id,draw_date,draw_time,position,milhar,grupo,banca FROM observations;
    """)
    for i in range(count):
        for position in range(1, 6):
            offset = 9 if mutate_future and i >= 12 else 0
            group = ((i * 3 + position * 5 - 1 + offset) % 25) + 1
            dezena = 0 if group == 25 else (group - 1) * 4 + 1
            milhar = f"{(i * 17 + position):02d}{dezena:02d}"[-4:]
            con.execute(
                "INSERT INTO observations(draw_date,draw_time,position,milhar,grupo,banca) "
                "VALUES(?,?,?,?,?,'PT-RIO')",
                (f"2026-01-{i+1:02d}", "14:00", position, milhar, group),
            )
    con.commit()
    con.close()


class ReplayCegoTests(unittest.TestCase):
    def paths(self, root, prefix="a"):
        return tuple(root / f"{prefix}_{name}.db" for name in ("vault", "ledger", "reveals"))

    def test_congela_sem_resultado_no_ledger_e_revela_um_premio_por_vez(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = root / "store.db"
            vault, ledger, reveals = self.paths(root)
            make_store(store)
            prepared = prepare(store, vault, ledger, reveals, min_hist=12, k=3)
            self.assertEqual(prepared["first_target_seq"], 13)

            frozen = freeze_next(vault, ledger, reveals)
            self.assertEqual(frozen["event_seq"], 13)
            self.assertEqual(frozen["frozen"], 30)

            con = sqlite3.connect(ledger)
            columns = {row[1] for row in con.execute("PRAGMA table_info(blind_predictions)")}
            self.assertNotIn("actual", columns)
            con.close()

            first = reveal_next(vault, ledger, reveals)
            self.assertEqual(first["revealed_target"], "G1")
            self.assertFalse(first["all_targets_revealed"])
            with self.assertRaisesRegex(RuntimeError, "não foi revelado por completo"):
                freeze_next(vault, ledger, reveals)

            for expected in TARGETS[1:]:
                result = reveal_next(vault, ledger, reveals)
                self.assertEqual(result["revealed_target"], expected)
            self.assertTrue(result["all_targets_revealed"])

            next_event = freeze_next(vault, ledger, reveals)
            self.assertEqual(next_event["event_seq"], 14)
            checked = verify(vault, ledger, reveals, store)
            self.assertTrue(checked["ok"], checked["problems"])
            self.assertEqual(checked["events_frozen"], 2)
            self.assertEqual(checked["events_fully_revealed"], 1)

    def test_resultados_futuros_nao_alteram_previsao_do_primeiro_evento_alvo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store_a, store_b = root / "a_store.db", root / "b_store.db"
            make_store(store_a, mutate_future=False)
            make_store(store_b, mutate_future=True)
            va, la, ra = self.paths(root, "a")
            vb, lb, rb = self.paths(root, "b")
            prepare(store_a, va, la, ra, min_hist=12, k=3)
            prepare(store_b, vb, lb, rb, min_hist=12, k=3)
            freeze_next(va, la, ra)
            freeze_next(vb, lb, rb)
            a = sqlite3.connect(la).execute(
                "SELECT target,predictor,picks FROM blind_predictions ORDER BY target,predictor"
            ).fetchall()
            b = sqlite3.connect(lb).execute(
                "SELECT target,predictor,picks FROM blind_predictions ORDER BY target,predictor"
            ).fetchall()
            self.assertEqual(a, b)

    def test_nao_revela_sem_previsao_congelada(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = root / "store.db"
            vault, ledger, reveals = self.paths(root)
            make_store(store)
            prepare(store, vault, ledger, reveals, min_hist=12, k=3)
            with self.assertRaisesRegex(RuntimeError, "nenhuma previsão"):
                reveal_next(vault, ledger, reveals)


if __name__ == "__main__":
    unittest.main(verbosity=2)
