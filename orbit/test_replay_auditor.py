import importlib.util
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "runtime"
sys.path.insert(0, str(RUNTIME))
from ptrio_lab_x5 import X5Replay

SPEC = importlib.util.spec_from_file_location("replay_auditor", Path(__file__).with_name("replay_auditor.py"))
auditor = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(auditor)


def make_store(path, count=16):
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE observations(id INTEGER PRIMARY KEY, draw_date TEXT, draw_time TEXT,
            position INTEGER, milhar TEXT, grupo INTEGER, banca TEXT);
        CREATE VIEW v_clean_results AS
            SELECT id,draw_date,draw_time,position,milhar,grupo,banca FROM observations;
    """)
    for i in range(count):
        day = f"2026-01-{i+1:02d}"
        for position in range(1, 6):
            group = ((i * 3 + position * 5 - 1) % 25) + 1
            dezena = 0 if group == 25 else (group - 1) * 4 + 1
            milhar = f"{(i * 17 + position):02d}{dezena:02d}"[-4:]
            con.execute(
                "INSERT INTO observations(draw_date,draw_time,position,milhar,grupo,banca) VALUES(?,?,?,?,?,'PT-RIO')",
                (day, "14:00", position, milhar, group),
            )
    con.commit()
    con.close()


class ReplayAuditorTests(unittest.TestCase):
    def test_auditoria_independente_reexecuta_previsoes(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store.db"
            ledger = Path(tmp) / "ledger.db"
            make_store(store)
            engine = X5Replay(ledger)
            engine.initialize()
            result = engine.run(store, k=3, min_hist=12)
            self.assertEqual(result["draws"], 16)
            checked = auditor.audit(ledger, store)
            self.assertTrue(checked["ok"], checked["problems"])
            self.assertEqual(checked["counts"]["backtest"], 120)

    def test_detecta_payload_de_previsao_adulterado(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store.db"
            ledger = Path(tmp) / "ledger.db"
            make_store(store)
            engine = X5Replay(ledger)
            engine.initialize()
            engine.run(store, k=3, min_hist=12)
            con = sqlite3.connect(ledger)
            con.execute("DROP TRIGGER x5_predictions_no_update")
            row = con.execute("SELECT id,picks FROM x5_predictions LIMIT 1").fetchone()
            picks = __import__("json").loads(row[1])
            replacement = [g for g in range(1, 26) if g not in picks][:3]
            con.execute("UPDATE x5_predictions SET picks=? WHERE id=?",
                        (__import__("json").dumps(replacement), row[0]))
            con.commit()
            con.close()
            checked = auditor.audit(ledger, store)
            self.assertFalse(checked["ok"])
            self.assertTrue(any("previsão não reproduzida" in p or "payload não confere" in p
                                for p in checked["problems"]))

    def test_evento_com_grupo_incoerente_e_excluido_da_populacao(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store.db"
            make_store(store)
            con = sqlite3.connect(store)
            con.execute("UPDATE observations SET grupo=1 WHERE id=1")
            con.commit()
            con.close()
            draws = auditor.load_store_draws(store)
            self.assertEqual(len(draws), 15)
            self.assertNotEqual(draws[0][0], "2026-01-01")

    def test_view_legada_sem_coluna_banca_continua_compativel(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "store.db"
            make_store(store)
            con = sqlite3.connect(store)
            con.execute("DROP VIEW v_clean_results")
            con.execute(
                "CREATE VIEW v_clean_results AS SELECT id,draw_date,draw_time,position,milhar,grupo FROM observations"
            )
            con.commit()
            con.close()
            self.assertEqual(len(auditor.load_store_draws(store)), 16)

    def test_predicao_usa_apenas_prefixo_fornecido(self):
        prefix = [
            ("2026-01-01", "14:00", ("0001", "0005", "0009", "0013", "0017")),
            ("2026-01-02", "14:00", ("0002", "0006", "0010", "0014", "0018")),
        ]
        seed = "freq_all_v1|G2|3|2026-01-03|14:00"
        first = auditor.independent_predict(prefix, "G2", 3, seed)
        future_changed = prefix + [("2026-01-03", "14:00", ("9999",) * 5)]
        second = auditor.independent_predict(prefix, "G2", 3, seed)
        self.assertEqual(first, second)
        self.assertEqual(len(future_changed), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
