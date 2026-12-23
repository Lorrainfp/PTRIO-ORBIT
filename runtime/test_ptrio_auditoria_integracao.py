import unittest
from runtime.ptrio_auditoria_integracao import modality_evidence, group_from_milhar

class TestClassificacaoIntegracao(unittest.TestCase):
    def test_ptrio_nao_e_modalidade_pt(self):
        modalidade, status, _ = modality_evidence("PT-RIO", "resultado_PT-RIO_20261223.html")
        self.assertEqual(modalidade, "NAO_IDENTIFICADA")
        self.assertEqual(status, "SEM_EVIDENCIA_EXPLICITA")

    def test_ptn_explicito(self):
        modalidade, status, _ = modality_evidence("PIXNOBICHO", "PTN_20261223.html")
        self.assertEqual(modalidade, "PTN")
        self.assertEqual(status, "EVIDENCIA_NOME_ARQUIVO")

    def test_pt_explicito(self):
        modalidade, _, _ = modality_evidence("RESULTADO_FACIL", "modalidade_PT_20261223.html")
        self.assertEqual(modalidade, "PT")

    def test_conflito_permanece_ambiguo(self):
        modalidade, status, _ = modality_evidence("PT", "arquivo_PTN.html")
        self.assertEqual(modalidade, "AMBIGUA")
        self.assertEqual(status, "EVIDENCIA_CONFLITANTE")

    def test_grupo_25_dezena_zero(self):
        self.assertEqual(group_from_milhar("12300"), 25)

    def test_grupo_1(self):
        self.assertEqual(group_from_milhar("12301"), 1)

if __name__ == "__main__":
    unittest.main()
