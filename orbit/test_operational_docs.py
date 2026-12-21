#!/usr/bin/env python3
"""Testes de governança, logs e leitura operacional do PT-RIO ORBIT."""
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "orbit"))
import dashboard
import pendencias


class OperationalDocsTests(unittest.TestCase):
    def test_operational_logs_are_read_only_and_summarized(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "data/raw_in/COLETA_AUTOMATICA").mkdir(parents=True)
            (root / "data/runs.jsonl").write_text(
                json.dumps({"ts": 1797891208, "modo": "auto", "rc": 0, "seg": 19}) + "\n",
                encoding="utf-8")
            log_path = root / "data/raw_in/COLETA_AUTOMATICA/COLETA_LOG.jsonl"
            log_path.write_text("\n".join([
                json.dumps({"site": "FONTE_A", "data": "2026-12-21", "resultado": "salvo",
                            "bytes": 120, "ts": "2026-12-21T22:13:09Z"}),
                json.dumps({"site": "FONTE_B", "data": "2026-12-21",
                            "resultado": "robots.txt indisponivel: pulado",
                            "ts": "2026-12-21T22:13:13Z"}),
                "{linha quebrada"]) + "\n", encoding="utf-8")
            before = (root / "data/runs.jsonl").read_bytes()
            data = dashboard.collect_operational_logs(str(root))
            self.assertEqual(data["last_run"]["mode"], "auto")
            self.assertEqual(data["last_run"]["rc"], 0)
            self.assertEqual(len(data["collections"]), 2)
            self.assertEqual(data["invalid_collection_lines"], 1)
            self.assertEqual((root / "data/runs.jsonl").read_bytes(), before)

    def test_pending_investigation_is_not_reported_as_resolved(self):
        lines = ["1. Item de exemplo",
                 "   - [2026-12-21] ESTADO: INVESTIGADA -- causa identificada",
                 "   - [2026-12-21] RESOLUCAO_PENDENTE: falta corrigir", "",
                 "2. Outro item",
                 "   - [2026-12-21] ESTADO: RESOLVIDA -- corrigido e testado"]
        self.assertEqual(pendencias.estado_item(lines, 0), "PENDENTE")
        self.assertEqual(pendencias.estado_item(lines, 4), "RESOLVIDA")

    def test_readme_links_point_to_existing_repository_files(self):
        import re
        for rel in ("README.md", "LEIAME.md", "docs/GUIA_OPERACIONAL_HUMANO.md"):
            content = (ROOT / rel).read_text(encoding="utf-8")
            for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", content):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                path = target.split("#", 1)[0]
                self.assertTrue((ROOT / path).is_file(), f"{rel}: link quebrado {target}")

    def test_termux_panel_dependency_is_preserved_until_migrated(self):
        tela = (ROOT / "orbit/tela.py").read_text(encoding="utf-8")
        menu = (ROOT / "orbit/menu.sh").read_text(encoding="utf-8")
        self.assertIn("import painel2 as P", tela)
        self.assertTrue((ROOT / "orbit/painel2.py").is_file())
        self.assertIn("python3 orbit/tela.py", menu)

    def test_governance_docs_explain_the_operational_layers(self):
        guide = (ROOT / "docs/GUIA_OPERACIONAL_HUMANO.md").read_text(encoding="utf-8")
        for term in ("data/runs.jsonl", "COLETA_LOG.jsonl", "PENDENCIAS.md",
                     "CHANGELOG.md", "DIARIO_OPERACIONAL.md", "site/index.html",
                     "runtime/SHA256SUMS", "somente leitura", "Telegram"):
            self.assertIn(term, guide)


if __name__ == "__main__":
    unittest.main(verbosity=2)
