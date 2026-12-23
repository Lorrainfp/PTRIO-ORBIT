import unittest

from orbit.painel_inst import secao_previsoes


class FakeLab:
    def __init__(self):
        self.sql = ""

    def execute(self, sql):
        self.sql = sql
        return [
            ("LIVE", "2026-12-22", "21:00", "gap_v1", "G1", 3, "[1, 2, 3]", 1, "[2]"),
            ("BACKTEST", "2026-12-21", "18:00", "freq_all_v1", "G2", 3, "[4, 5, 6]", 0, "[7]"),
            ("BACKTEST", "2026-12-21", "18:00", "freq_all_v1", "G3", 3, "[7, 8, 9]", 1, "[8]"),
            ("BACKTEST", "2026-12-21", "18:00", "freq_all_v1", "G4", 3, "[10, 11, 12]", 0, "[13]"),
            ("BACKTEST", "2026-12-21", "18:00", "freq_all_v1", "G5", 3, "[13, 14, 15]", 1, "[14]"),
            ("BACKTEST", "2026-12-21", "18:00", "freq_all_v1", "TODOS", 3, "[16, 17, 18]", 1, "[1, 2, 3, 4, 5]"),
        ]


class PredictionRenderingTests(unittest.TestCase):
    def test_query_reads_live_and_backtest_with_outcomes(self):
        lab = FakeLab()
        html = secao_previsoes(lab)
        self.assertIn("p.mode IN ('LIVE','BACKTEST')", lab.sql)
        self.assertIn("LEFT JOIN outcomes", lab.sql)
        self.assertIn("Resultado real", html)
        self.assertIn("BACKTEST", html)
        self.assertIn("LIVE", html)

    def test_all_six_targets_are_rendered(self):
        html = secao_previsoes(FakeLab())
        for target in ('"G1"', '"G2"', '"G3"', '"G4"', '"G5"', '"TODOS"'):
            self.assertIn(target, html)

    def test_committed_database_has_historical_backtest_for_all_six_targets(self):
        import sqlite3
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        db_path = root / "data" / "lab" / "lab.db"
        self.assertTrue(db_path.is_file(), "Banco histórico do laboratório ausente")
        con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            rows = con.execute(
                "SELECT target,COUNT(*) FROM preds WHERE mode='BACKTEST' GROUP BY target"
            ).fetchall()
        finally:
            con.close()
        counts = dict(rows)
        expected = {"G1", "G2", "G3", "G4", "G5", "TODOS"}
        self.assertEqual(set(counts), expected, f"Cobertura BACKTEST incompleta: {counts}")
        self.assertTrue(all(counts[target] > 0 for target in expected), counts)

    def test_live_and_backtest_are_explicitly_distinguished(self):
        html = secao_previsoes(FakeLab())
        self.assertIn("não significa que o palpite tenha sido registrado ao vivo", html)
        self.assertIn("ACERTOU", html)
        self.assertIn("NÃO ACERTOU", html)
        self.assertIn("AGUARDANDO", html)


if __name__ == "__main__":
    unittest.main()
