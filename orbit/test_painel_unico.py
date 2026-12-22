#!/usr/bin/env python3
"""Garante uma única entrada visual e preserva as análises solicitadas."""
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class PainelUnicoTests(unittest.TestCase):
    def test_menu_exposes_only_the_institutional_visual_panel(self):
        menu = (ROOT / "orbit" / "menu.sh").read_text(encoding="utf-8")
        self.assertIn("Abrir painel institucional no navegador", menu)
        self.assertNotIn("python3 orbit/tela.py", menu)
        self.assertNotIn("Tela de palpites", menu)
        self.assertNotIn("Tela ao vivo", menu)

    def test_dashboard_hub_does_not_link_parallel_terminal_screens(self):
        dashboard = (ROOT / "orbit" / "dashboard.py").read_text(encoding="utf-8")
        self.assertIn("Painel institucional único", dashboard)
        self.assertIn("CALENDARIO.audit", dashboard)
        self.assertNotIn("python3 orbit/tela.py", dashboard)

    def test_only_one_pairwise_comparison_and_no_redundant_evolution_charts(self):
        panel = (ROOT / "orbit" / "painel_inst.py").read_text(encoding="utf-8")
        self.assertIn("secao_coocorrencia(st)", panel)
        self.assertIn("def secao_comparador(st):", panel)
        self.assertNotIn("secao_comparador(st),", panel)
        self.assertNotIn("Evolução acumulada por combinação", panel)
        self.assertIn("Acertos recentes · previsões LIVE confirmadas", panel)
        self.assertIn("secao_mapa_propagacao(lab)", panel)
        self.assertIn("Comparações OOS", (ROOT / "orbit" / "painel_tendencia.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
