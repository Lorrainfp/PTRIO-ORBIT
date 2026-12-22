import sqlite3
import tempfile
import unittest
from pathlib import Path

from orbit.painel_replay_cego import render
from orbit.replay_cego import freeze_next, prepare, reveal_next


def make_store(path, count=14):
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE observations(id INTEGER PRIMARY KEY,draw_date TEXT,draw_time TEXT,
            position INTEGER,milhar TEXT,grupo INTEGER,banca TEXT);
        CREATE VIEW v_clean_results AS SELECT * FROM observations;
    """)
    for i in range(count):
        for position in range(1, 6):
            group = ((i * 2 + position * 4 - 1) % 25) + 1
            dezena = 0 if group == 25 else (group - 1) * 4 + 1
            milhar = f"{i+1:02d}{dezena:02d}"
            con.execute(
                "INSERT INTO observations(draw_date,draw_time,position,milhar,grupo,banca) "
                "VALUES(?,?,?,?,?,'PT-RIO')",
                (f"2026-02-{i+1:02d}", "14:00", position, milhar, group),
            )
    con.commit()
    con.close()


class PainelReplayCegoTests(unittest.TestCase):
    def test_painel_sem_replay_mostra_instrucoes_sem_acessar_vault(self):
        with tempfile.TemporaryDirectory() as tmp:
            html = render(tmp)
            self.assertIn("Ainda não preparado", html)
            self.assertIn("replay_cego_vault.db", html)

    def test_painel_mostra_so_resultados_ja_revelados(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = root / "store.db"
            out = root / "reports" / "replay_cego"
            out.mkdir(parents=True)
            vault = out / "replay_cego_vault.db"
            ledger = out / "replay_cego_ledger.db"
            reveals = out / "replay_cego_reveals.db"
            make_store(store)
            prepare(store, vault, ledger, reveals, min_hist=12, k=3)
            freeze_next(vault, ledger, reveals)
            opened = reveal_next(vault, ledger, reveals)
            self.assertEqual(opened["revealed_target"], "G1")
            html = render(root)
            self.assertIn("1º prêmio", html)
            self.assertIn("REVELADO", html)
            self.assertIn("OCULTO · 0/5", html)
            self.assertIn("não abre nem consulta o vault", html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
