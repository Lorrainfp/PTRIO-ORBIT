#!/usr/bin/env python3
"""Testes do catálogo canônico de grupos e emojis do painel."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "orbit"))
import grupos
import painel_inst


class CatalogoGrupos(unittest.TestCase):
    def test_catalog_has_exactly_25_aligned_entries(self):
        self.assertEqual(len(grupos.BICHOS), 25)
        self.assertEqual(len(grupos.EMOJIS), 25)
        self.assertEqual(grupos.BICHOS[0], "Avestruz")
        self.assertEqual(grupos.EMOJIS[0], "🐦")
        self.assertNotEqual(grupos.EMOJIS[0], "🦩")

    def test_group_visual_is_canonical_and_rejects_invalid_values(self):
        self.assertEqual(grupos.grupo_visual(1), ("01", "🐦", "Avestruz"))
        self.assertEqual(grupos.grupo_visual(25), ("25", "🐄", "Vaca"))
        self.assertEqual(grupos.group_label(1), "01 🐦 Avestruz")
        for value in (0, 26, -1, "x"):
            with self.assertRaises(ValueError):
                grupos.grupo_visual(value)

    def test_institutional_panel_uses_canonical_catalog(self):
        self.assertEqual(painel_inst.B, list(grupos.BICHOS))
        self.assertEqual(tuple(painel_inst.EMOJI), grupos.EMOJIS)
        self.assertEqual(painel_inst.grupos_curto([1, 25]), "01 🐦 · 25 🐄")
        self.assertEqual(painel_inst.nomes([1]), "01 🐦 Avestruz")


if __name__ == "__main__":
    unittest.main(verbosity=2)
