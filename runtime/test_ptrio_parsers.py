"""Regressão independente do parser OJOGODOBICHO/COR com estrutura real."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runtime"))
from ptrio_parsers import parse_ojogodobicho, data_pagina_ojogo


def pagina(cor_diaria="0000-0", historico_cor=None, caption="Domingo, 20 de Dezembro de 2026"):
    headers = ["", "PPT", "PTM", "PT", "PTV"]
    if caption.startswith("Segunda"):
        headers.append("PTN")
        headers.append("COR")
    daily = (
        "<table><caption>" + caption + "</caption><thead><tr>"
        + "".join(f"<th>{h}</th>" for h in headers)
        + "</tr></thead><tbody>"
    )
    for pos in range(1, 6):
        vals = ["1111-3", "2222-6", "3333-9", "4444-12"]
        if "PTN" in headers:
            vals += ["5555-15", cor_diaria]
        daily += f"<tr><td>{pos}</td>" + "".join(f"<td>{v}</td>" for v in vals) + "</tr>"
    daily += "</tbody></table>"
    hist = (
        "<table><thead><tr><th>DATA</th><th>TIPO</th><th>1º</th><th>2º</th>"
        "<th>3º</th><th>4º</th><th>5º</th></tr></thead><tbody>"
    )
    if historico_cor:
        hist += "<tr>" + "".join(f"<td>{v}</td>" for v in
            ["18/12", "COR", *historico_cor]) + "</tr>"
    hist += "</tbody></table>"
    return daily + hist


class TestCorujinha(unittest.TestCase):
    def test_data_do_caption_e_autenticada(self):
        dt = data_pagina_ojogo(pagina(caption="Segunda-Feira, 21 de Dezembro de 2026"))
        self.assertEqual(dt.strftime("%Y-%m-%d"), "2026-12-21")

    def test_sem_caption_falha_fechado(self):
        with self.assertRaises(ValueError):
            data_pagina_ojogo("<html><table><tr><td>sem data</td></tr></table></html>")

    def test_cor_historica_usa_data_da_linha_nao_data_da_captura(self):
        result = parse_ojogodobicho(pagina(
            historico_cor=["4167", "4813", "7559", "3005", "7186"]))
        cor = [r for r in result["rows"] if r["hora"] == "21:00"]
        self.assertEqual(result["page_date"], "20/12/2026")
        self.assertEqual({r["data"] for r in cor}, {"18/12/2026"})
        self.assertEqual([r["milhar"] for r in sorted(cor, key=lambda x:x["posicao"])],
                         ["4167", "4813", "7559", "3005", "7186"])
        self.assertEqual([r["grupo"] for r in sorted(cor, key=lambda x:x["posicao"])],
                         ["17", "4", "15", "2", "22"])

    def test_coluna_cor_diaria_so_gera_resultado_se_nao_for_zero(self):
        result = parse_ojogodobicho(pagina(
            cor_diaria="1234-9",
            caption="Segunda-Feira, 21 de Dezembro de 2026"))
        cor = [r for r in result["rows"] if r["hora"] == "21:00"]
        self.assertEqual(len(cor), 5)
        self.assertEqual({r["data"] for r in cor}, {"21/12/2026"})

    def test_placeholder_0000_nao_vira_resultado(self):
        result = parse_ojogodobicho(pagina(
            cor_diaria="0000-0",
            caption="Segunda-Feira, 21 de Dezembro de 2026"))
        self.assertFalse([r for r in result["rows"] if r["hora"] == "21:00"])

    def test_pagina_real_20_dezembro_tem_cor_historica_em_18(self):
        path = (ROOT / "data/raw_in/COLETA_AUTOMATICA/OJOGODOBICHO/"
                "2026-12-17/20261221T024517Z.html")
        if not path.is_file():
            self.skipTest("HTML bruto de referência não está neste checkout")
        result = parse_ojogodobicho(path.read_text(encoding="utf-8", errors="replace"))
        cor = [r for r in result["rows"] if r["hora"] == "21:00" and r["data"] == "18/12/2026"]
        self.assertEqual(result["page_date"], "20/12/2026")
        self.assertEqual(len(cor), 5)
        self.assertEqual({r["data"] for r in cor}, {"18/12/2026"})

    def test_pagina_real_21_dezembro_nao_fabrica_cor_com_0000(self):
        path = (ROOT / "data/raw_in/COLETA_AUTOMATICA/OJOGODOBICHO/"
                "2026-12-21/20261221T231346Z.html")
        if not path.is_file():
            self.skipTest("HTML bruto de referência não está neste checkout")
        result = parse_ojogodobicho(path.read_text(encoding="utf-8", errors="replace"))
        cor = [r for r in result["rows"] if r["hora"] == "21:00" and r["data"] == "21/12/2026"]
        self.assertEqual(result["page_date"], "21/12/2026")
        self.assertEqual(cor, [])


if __name__ == "__main__":
    unittest.main()
