#!/usr/bin/env python3
"""Regressao do comando publico unico e dos menus Telegram sem duplicidade."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "orbit"))
import catalogo_comandos as catalogo


class TelegramCatalogTests(unittest.TestCase):
    def test_exactly_one_public_command(self):
        self.assertEqual(catalogo.COMANDOS, [
            ("orbit", "Central PT-RIO ORBIT: operacao, painel, auditoria e administracao")
        ])

    def test_menu_actions_are_unique(self):
        actions = [
            action
            for menu in catalogo.MENUS.values()
            for _, action, _ in menu["acoes"]
        ]
        self.assertEqual(len(actions), len(set(actions)))
        self.assertEqual(len(catalogo.ARQUIVOS), len({key for _, key in catalogo.ARQUIVOS}))

    def test_every_callback_fits_telegram_limit(self):
        for category in (None, *catalogo.MENUS.keys(), "arquivos"):
            keyboard = catalogo.inline_keyboard(category)
            for row in keyboard["inline_keyboard"]:
                for button in row:
                    self.assertLessEqual(len(button["callback_data"].encode("utf-8")), 64)

    def test_main_menu_has_only_categories(self):
        rows = catalogo.inline_keyboard()["inline_keyboard"]
        callbacks = [button["callback_data"] for row in rows for button in row]
        self.assertEqual(callbacks, [
            "act:cat:painel", "act:cat:operacao", "act:cat:auditoria",
            "act:cat:gestao", "act:cat:arquivos", "act:ajuda",
        ])

    def test_individual_delivery_has_no_zip_and_preserves_file_types(self):
        self.assertIn("documentos", [action for menu in catalogo.MENUS.values()
                                     for _label, action, _desc in menu["acoes"]])
        self.assertNotIn("pacote", [action for menu in catalogo.MENUS.values()
                                    for _label, action, _desc in menu["acoes"]])
        self.assertEqual(len(catalogo.ENTREGAS_INDIVIDUAIS),
                         len(set(catalogo.ENTREGAS_INDIVIDUAIS)))
        for key in catalogo.ENTREGAS_INDIVIDUAIS:
            self.assertIn(key, catalogo.ARQUIVO_PATHS)
            self.assertIn(catalogo.ARQUIVO_TIPOS[key], ("document", "photo"))
        self.assertEqual(catalogo.ARQUIVO_TIPOS["h1"], "photo")
        self.assertEqual(catalogo.ARQUIVO_TIPOS["sistema"], "document")
        self.assertIn("sem ZIP", catalogo.ajuda_texto())
        self.assertIn("DOSSIE_PAINEL.md", catalogo.ARQUIVO_PATHS["dossie"])

    def test_document_tree_is_generated_from_catalog(self):
        exporter = (ROOT / "orbit/exportar_catalogo_telegram.py").read_text(encoding="utf-8")
        termux = (ROOT / "orbit/telegram_termux.py").read_text(encoding="utf-8")
        self.assertIn("from catalogo_comandos import", exporter)
        self.assertIn("ENTREGAS_INDIVIDUAIS", exporter)
        self.assertIn("ENTREGAS_INDIVIDUAIS", termux)
        self.assertIn("ARQUIVO_TIPOS", termux)
        doc = (ROOT / "docs/CATALOGO_TELEGRAM.md").read_text(encoding="utf-8")
        for menu in catalogo.MENUS.values():
            for label, _action, _description in menu["acoes"]:
                self.assertIn(label, doc)
        for label, key in catalogo.ARQUIVOS:
            self.assertIn(label, doc)
            self.assertIn(catalogo.ARQUIVO_PATHS[key], doc)

    def test_help_contains_all_unique_actions_and_files(self):
        help_text = catalogo.ajuda_texto()
        for menu in catalogo.MENUS.values():
            for label, action, description in menu["acoes"]:
                self.assertIn(label, help_text)
                self.assertIn(description, help_text)
        for _, key in catalogo.ARQUIVOS:
            self.assertIn(key, help_text)


    def test_individual_delivery_counts_documents_photos_and_total(self):
        documentos = sum(
            catalogo.ARQUIVO_TIPOS[key] == "document"
            for key in catalogo.ENTREGAS_INDIVIDUAIS
        )
        fotos = sum(
            catalogo.ARQUIVO_TIPOS[key] == "photo"
            for key in catalogo.ENTREGAS_INDIVIDUAIS
        )
        self.assertEqual(documentos, 22)
        self.assertEqual(fotos, 4)
        self.assertEqual(len(catalogo.ENTREGAS_INDIVIDUAIS), 26)

if __name__ == "__main__":
    unittest.main(verbosity=2)
