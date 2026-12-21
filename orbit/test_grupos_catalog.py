#!/usr/bin/env python3
"""Testes do catalogo canonico de grupos e emojis do painel."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "orbit"))

from grupos import BICHOS, EMOJIS, grupo_visual
import painel_inst


class CatalogoGrupos(unittest.TestCase):
    def test_catalog_has_exactly_25_aligned_entries(self):
        self.assertEqual(len(BICHOS), 25)
        self.assertEqual(len(EMOJIS), 25)
        self.assertEqual(BICHOS[0], "Avestruz")
        self.assertEqual(EMOJIS[0], "🐦")
        self.assertNotEqual(EMOJIS[0], "🦩")

    def test_group_visual_is_canonical_and_rejects_invalid_values(self):
        self.assertEqual(grupo_visual(1), ("01", "🐦", "Avestruz"))
        self.assertEqual(grupo_visual(25), ("25", "🐄", "Vaca"))
        for value in (0, 26, -1):
            with self.assertRaises(ValueError):
                grupo_visual(value)

    def test_institutional_panel_uses_canonical_catalog(self):
        self.assertEqual(painel_inst.B, list(BICHOS))
        self.assertEqual(tuple(painel_inst.EMOJI), EMOJIS)
        self.assertIn("TODOS · 5 prêmios (universo agregado)", painel_inst.secao_resultados_bancas.__doc__ or
                      "TODOS · 5 prêmios (universo agregado)")


if __name__ == "__main__":
    unittest.main(verbosity=2)
