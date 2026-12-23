#!/usr/bin/env python3
"""Testes da camada de organização e navegação do painel ORBIT."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "orbit"))
import painel_ux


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
