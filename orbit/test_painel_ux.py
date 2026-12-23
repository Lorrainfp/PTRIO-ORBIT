#!/usr/bin/env python3
"""Testes da camada de organização e navegação do painel ORBIT."""
import pathlib
import sys
import unittest
import inspect

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "orbit"))
import painel_ux
import painel_inst


class WorkspaceUXTests(unittest.TestCase):
    def test_enhance_preserves_original_document_and_adds_workspace(self):
        source = "<html><head><title>ORBIT</title></head><body><main class='orbit-content'><header>ORBIT</header></main></body></html>"
        result = painel_ux.enhance(source)
        self.assertIn("<title>ORBIT</title>", result)
        self.assertIn("ORBIT Workspace UX v2", result)
        self.assertIn('nav.className="orbit-workspace-nav"', painel_ux.SCRIPT)
        self.assertIn("sidebar.remove()", painel_ux.SCRIPT)
        self.assertIn("@media print", painel_ux.CSS)
        self.assertIn('id="orbit-quick-search"', painel_ux.SCRIPT)
        self.assertIn("Visão geral", painel_ux.SCRIPT)
        self.assertIn("Resultados", painel_ux.SCRIPT)
        self.assertIn("sempre entre dois grupos", painel_ux.SCRIPT)
        self.assertIn("Os filtros são aplicados dentro do universo", painel_ux.SCRIPT)
        self.assertIn("g.button.hidden=false", painel_ux.SCRIPT)
        self.assertIn('root.dataset.orbitWorkspace="2"', painel_ux.SCRIPT)
        self.assertIn('orbit-pinned-today', painel_ux.SCRIPT)
        self.assertIn('root.replaceChildren(...masthead,...pinned,nav,tools,status,scope', painel_ux.SCRIPT)
        self.assertIn('@media(max-width:650px)', painel_ux.CSS)
        self.assertIn('overflow-x:auto', painel_ux.CSS)
        self.assertIn('min-height:40px', painel_ux.CSS)

    def test_daily_prediction_table_is_pinned_outside_workspace_tabs(self):
        source = inspect.getsource(painel_inst.render)
        self.assertIn("Palpites de hoje · passados, aguardando e próximos", source)
        self.assertIn('class="orbit-pinned-today"', source)
        self.assertIn("orbit-pinned-today", painel_ux.SCRIPT)
        self.assertIn("...masthead,...pinned,nav", painel_ux.SCRIPT)

    def test_frequency_window_is_one_double_handle_percentage_window(self):
        source = inspect.getsource(painel_inst.secao_frequencia_posicional)
        self.assertIn('min=0 max=100 step=1 value=20', source)
        self.assertIn('min=0 max=100 step=1 value=100', source)
        self.assertIn("startPct/100", source)
        self.assertIn("freq-window-fill", source)
        self.assertIn("32,71", source)
        self.assertIn("endPct/100", source)
        self.assertIn("freq-window-periodo", source)
        self.assertNotIn('id=freq-de', source)
        self.assertNotIn('id=freq-ate', source)


    def test_walk_forward_exit_stay_model_is_scoped_and_no_future_leakage(self):
        source = inspect.getsource(painel_inst.secao_frequencia_posicional)
        self.assertIn("Walk-forward", source)
        self.assertIn("origin+horizon<=currentStart", source)
        self.assertIn("x.origin+horizon<=origin", source)
        self.assertIn("wilson", source)
        self.assertIn('"EXIT"', source)
        self.assertIn('"STAY"', source)
        self.assertIn("freq-top-n", source)
        self.assertIn("SAIR / NÃO SAIR", source)
        self.assertIn("movements", source)
        self.assertIn("moveHits", source)
        self.assertIn("Seta · projeção recente", source)

    def test_filters_have_search_and_clear_controls(self):
        source = inspect.getsource(painel_inst.secao_frequencia_posicional)
        self.assertIn("data-search-for=freq-apuracoes", source)
        self.assertIn("data-clear-filter=freq-apuracoes", source)
        self.assertIn("data-search-for=freq-fontes", source)

    def test_enhance_is_idempotent(self):
        source = "<html><head></head><body><main></main></body></html>"
        once = painel_ux.enhance(source)
        twice = painel_ux.enhance(once)
        self.assertEqual(once, twice)
        self.assertEqual(once.count("ORBIT Workspace UX v2"), 1)

    def test_rejects_incomplete_html(self):
        with self.assertRaises(ValueError):
            painel_ux.enhance("<html><body>sem head</body></html>")
        with self.assertRaises(ValueError):
            painel_ux.enhance("texto comum")

    def test_navigation_groups_cover_existing_panel_sections(self):
        for marker in (
            "hoje", "h1", "estrategias", "rankings", "coocorrencia",
            "comparador", "previsoes-apuracao", "calendario",
            "propagacao", "operacao", "auditoria", "documentos",
        ):
            self.assertIn(marker, painel_ux.SCRIPT)


if __name__ == "__main__":
    unittest.main()
