"""Testes de regressão do parser OJOGODOBICHO, incluindo a coluna COR."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runtime"))
from ptrio_parsers import parse_ojogodobicho


def fixture(cor="1234-9"):
    headers = ["", "PPT", "PTM", "PT", "PTV", "PTN", "COR"]
    cells = "".join(f"<th>{h}</th>" for h in headers)
    rows = []
    for pos in range(1, 6):
        values = ["0000-0"] * 5 + [cor]
        rows.append("<tr><td>{}</td>{}</tr>".format(
            pos, "".join(f"<td>{v}</td>" for v in values)))
    return ("<table><caption>Segunda-Feira, 21 de Dezembro de 2026</caption>"
            f"<thead><tr>{cells}</tr></thead><tbody>{''.join(rows)}</tbody></table>")


class TestCorujinha(unittest.TestCase):
    def test_coluna_cor_original_e_extraida(self):
        result = parse_ojogodobicho(fixture())
        cor = [r for r in result["rows"] if r["hora"] == "21:00"]
        self.assertEqual(len(cor), 5)
        self.assertEqual({r["posicao"] for r in cor}, {1, 2, 3, 4, 5})
        self.assertTrue(all(r["milhar"] == "1234" for r in cor))

    def test_placeholder_0000_nao_vira_resultado(self):
        result = parse_ojogodobicho(fixture("0000-0"))
        self.assertFalse([r for r in result["rows"] if r["hora"] == "21:00"])

    def test_html_original_preservado_em_2026_12_21(self):
        path = (ROOT / "data/raw_in/COLETA_AUTOMATICA/OJOGODOBICHO/"
                "2026-12-21/20261221T231346Z.html")
        if not path.is_file():
            self.skipTest("HTML bruto de referência não está neste checkout")
        result = parse_ojogodobicho(path.read_text(encoding="utf-8", errors="replace"))
        cor = [r for r in result["rows"] if r["hora"] == "21:00"]
        self.assertEqual(len(cor), 5)
        self.assertEqual({r["data"] for r in cor}, {"21/12/2026"})


if __name__ == "__main__":
    unittest.main()
