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
        self.assertIn('label:"Hoje"', painel_ux.SCRIPT)
        self.assertIn('label:"Análise"', painel_ux.SCRIPT)
        self.assertIn('label:"Estratégias"', painel_ux.SCRIPT)
        self.assertIn('label:"Dados e Auditoria"', painel_ux.SCRIPT)
        self.assertIn('label:"Ajuda"', painel_ux.SCRIPT)
        self.assertIn("comparações pareadas", painel_ux.SCRIPT)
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
        self.assertIn("Palpites LIVE · futuros, aguardando e atrasados", source)
        self.assertIn('class="orbit-pinned-today"', source)
        self.assertIn("orbit-pinned-today", painel_ux.SCRIPT)
        self.assertIn("...masthead,...pinned,nav", painel_ux.SCRIPT)

    def test_frequency_window_is_one_double_handle_percentage_window(self):
        source = inspect.getsource(painel_inst.secao_frequencia_posicional)
        self.assertIn('min=0 max=100 step=1 value=0', source)
        self.assertIn('min=0 max=100 step=1 value=100', source)
        self.assertIn("startPct/100", source)
        self.assertIn("endPct/100", source)
        self.assertIn("freq-window-periodo", source)
        self.assertNotIn('id=freq-de', source)
        self.assertNotIn('id=freq-ate', source)

    def test_filter_drawer_is_transactional_and_contains_existing_module_filters(self):
        script = painel_ux.SCRIPT
        for marker in (
            "orbit-filter-drawer", "orbit-filter-apply", "orbit-filter-restore",
            "analysis-frequency", "analysis-pairs", "strategy-live",
            "strategy-calendar", "stopImmediatePropagation", "appliedState",
        ):
            self.assertIn(marker, script)
        self.assertIn("root.replaceChildren(...masthead,...pinned,nav,tools,status,scope,drawer", script)

    def test_mobile_tables_are_converted_to_labeled_cards_and_details_start_collapsed(self):
        self.assertIn("orbit-mobile-cards", painel_ux.SCRIPT)
        self.assertIn("cell.dataset.label=labels[i]", painel_ux.SCRIPT)
        self.assertIn('matchMedia("(max-width:650px)")', painel_ux.SCRIPT)
        self.assertIn("el.open=false", painel_ux.SCRIPT)
        self.assertIn(".orbit-content table.orbit-mobile-cards td:before", painel_ux.CSS)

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

    def test_reading_mode_is_persistent_and_accessible(self):
        script = painel_ux.SCRIPT
        for marker in (
            "orbit-reading-toggle", "ptrio-orbit-reading-mode-v1",
            "localStorage.getItem", "localStorage.setItem",
            "aria-pressed", "orbit-reading-mode",
        ):
            self.assertIn(marker, script)
        self.assertIn("min-height:44px", painel_ux.CSS)
        self.assertIn("@media(prefers-reduced-motion:reduce)", painel_ux.CSS)

    def test_overview_separates_data_publication_and_statistics_states(self):
        source = inspect.getsource(painel_inst.render)
        for marker in (
            "Dados observados", "Último resultado completo",
            "Painel", "HTML gerado às",
            "Publicação externa: não verificada nesta execução",
            "Estatísticas", "Cálculos executados nesta geração",
        ):
            self.assertIn(marker, source)
        self.assertIn("PAINEL GERADO", source)
        self.assertNotIn("PAINEL PUBLICADO", source)

    def test_update_timeline_uses_real_log_and_keeps_deploy_unverified(self):
        import json
        import tempfile
        from datetime import datetime, timezone
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = pathlib.Path(tmp) / "data" / "raw_in" / "COLETA_AUTOMATICA"
            log_dir.mkdir(parents=True)
            log = log_dir / "COLETA_LOG.jsonl"
            records = [
                {"ts": "2026-12-23T17:40:00-03:00", "data": "2026-12-23",
                 "site": "PIXNOBICHO", "resultado": "falha HTTP 503"},
                {"ts": "2026-12-23T17:42:00-03:00", "data": "2026-12-23",
                 "site": "OJOGODOBICHO", "resultado": "salvo", "bytes": 1234},
            ]
            log.write_text("\\n".join(json.dumps(x) for x in records) + "\\n", encoding="utf-8")
            html = painel_inst.resumo_linha_tempo(
                tmp, {("2026-12-23", "14:00"): {1: 12345}},
                datetime(2026, 12, 23, 18, 0, tzinfo=timezone.utc),
                "23/12 14:00", 12, 250,
            )
            self.assertIn("Linha do tempo de atualização", html)
            self.assertIn("23/12/2026 17:42:00", html)
            self.assertIn("OJOGODOBICHO", html)
            self.assertIn("Página capturada · 1234 bytes", html)
            self.assertIn("Resultado completo no banco", html)
            self.assertIn("banco legado não fornece timestamp confiável de gravação", html)
            self.assertIn("Publicação externa", html)
            self.assertIn("não verificada", html)
            self.assertIn("12/250", html)

    def test_update_timeline_does_not_invent_collection_attempts(self):
        import tempfile
        from datetime import datetime, timezone
        with tempfile.TemporaryDirectory() as tmp:
            html = painel_inst.resumo_linha_tempo(
                tmp, {}, datetime(2026, 12, 23, 18, 0, tzinfo=timezone.utc),
                "sem dados", 0, 250,
            )
            self.assertIn("não registrado", html)
            self.assertIn("não verificada", html)
            self.assertIn("nenhum resultado completo", html)

    def test_navigation_groups_cover_existing_panel_sections(self):
        for marker in (
            "hoje", "h1", "estrategias", "rankings", "coocorrencia",
            "comparador", "previsoes-apuracao", "calendario",
            "propagacao", "operacao", "auditoria", "documentos",
        ):
            self.assertIn(marker, painel_ux.SCRIPT)


if __name__ == "__main__":
    unittest.main()
