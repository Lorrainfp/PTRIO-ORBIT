"""Testes da grade semanal e da visualização de cobertura do painel."""
import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "orbit"))
import painel_inst


class TestGradePT_RIO(unittest.TestCase):
    def test_segunda_tem_seis_apuracoes(self):
        self.assertEqual(set(painel_inst.grade_esperada("2026-12-21")),
                         {"PPT", "PTM", "PT", "PTV", "PTN", "COR"})

    def test_quarta_nao_tem_ptn_mas_tem_cor(self):
        grade = painel_inst.grade_esperada("2026-12-23")
        self.assertNotIn("PTN", grade)
        self.assertIn("COR", grade)

    def test_sabado_ptn_usa_slot_19_e_tem_cor(self):
        grade = painel_inst.grade_esperada("2026-12-26")
        self.assertEqual(grade["PTN"], "19:00")
        self.assertEqual(grade["COR"], "21:00")

    def test_domingo_so_pt_e_ptv(self):
        self.assertEqual(painel_inst.grade_esperada("2026-12-27"),
                         {"PT": "14:00", "PTV": "16:00"})

    def test_secao_exibe_cor_observada_e_nao_cria_resultado(self):
        con = sqlite3.connect(":memory:")
        con.execute("""CREATE TABLE observations(
            banca TEXT, draw_date TEXT, draw_time TEXT,
            position INTEGER, milhar TEXT, grupo INTEGER)""")
        con.execute("CREATE VIEW v_clean_results AS SELECT * FROM observations")
        for pos in range(1, 6):
            con.execute("INSERT INTO observations VALUES(?,?,?,?,?,?)",
                        ("PT-RIO", "2026-12-21", "21:00", pos,
                         f"{pos:04d}", 1))
        html = painel_inst.secao_resultados_bancas(con, "2026-12-21")
        self.assertIn("COR", html)
        self.assertIn("Calendário de cobertura", html)
        self.assertIn("Não observado", html)
        con.close()


if __name__ == "__main__":
    unittest.main()
