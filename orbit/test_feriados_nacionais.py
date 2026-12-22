import importlib.util
import unittest
from datetime import date

MODULE = __import__("pathlib").Path(__file__).with_name("feriados_nacionais.py")
SPEC = importlib.util.spec_from_file_location("feriados_nacionais", MODULE)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


class FeriadosNacionaisTests(unittest.TestCase):
    def test_consiencia_negra_e_feriado_nacional(self):
        item = mod.classificar_data("2026-11-20")
        self.assertTrue(item["national_holiday"])
        self.assertEqual(item["events"][0]["classification"], "FERIADO_NACIONAL")
        self.assertIn("Lei 14.759/2023", item["events"][0]["legal_basis"])

    def test_feriados_fixos_nacionais(self):
        expected = (
            "2026-01-01", "2026-04-21", "2026-05-01", "2026-09-07",
            "2026-10-12", "2026-11-02", "2026-11-15", "2026-11-20",
            "2026-12-25",
        )
        for day in expected:
            with self.subTest(day=day):
                self.assertTrue(mod.classificar_data(day)["national_holiday"])

    def test_pascoa_e_sexta_feira_da_paixao(self):
        self.assertEqual(mod.pascoa(2026), date(2026, 4, 5))
        item = mod.classificar_data("2026-04-03")
        event = next(x for x in item["events"] if x["classification"] == "FERIADO_RELIGIOSO_LOCAL")
        self.assertTrue(event["federal_calendar_2026"])
        self.assertFalse(item["national_holiday"])

    def test_ponto_facultativo_nao_vira_feriado(self):
        item = mod.classificar_data("2026-02-16")
        self.assertFalse(item["national_holiday"])
        self.assertTrue(item["point_facultative_federal"])
        self.assertEqual(item["events"][0]["classification"], "PONTO_FACULTATIVO_FEDERAL")

    def test_ponto_facultativo_nao_e_extrapolado_para_outros_anos(self):
        item = mod.classificar_data("2027-02-08")
        self.assertFalse(item["point_facultative_federal"])

    def test_feriado_nao_cancela_horario_operacional(self):
        import sys
        sys.path.insert(0, str(MODULE.parent))
        import calendario
        # 20/11/2026 é feriado nacional, mas a regra do calendário de apurações
        # continua independente: sexta-feira às 14h permanece slot permitido.
        self.assertTrue(calendario.existe("2026-11-20", "14:00"))

    def test_data_comum_sem_classificacao(self):
        item = mod.classificar_data("2026-03-10")
        self.assertEqual(item["events"], [])
        self.assertFalse(item["national_holiday"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
