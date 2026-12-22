import importlib.util
import pathlib
import unittest

MODULE = pathlib.Path(__file__).with_name("painel_tendencia.py")
SPEC = importlib.util.spec_from_file_location("painel_tendencia", MODULE)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)


def ev(day, groups):
    return {"date": day, "time": "14:00", "groups": groups}


class TrendTests(unittest.TestCase):
    def test_positional_and_aggregate_denominators(self):
        events = [ev(f"2026-01-{i:02d}", [1, 2, 3, 4, 5]) for i in range(1, 11)]
        g1 = mod.summarize(events, "G1")
        x5 = mod.summarize(events, "X5")
        self.assertEqual(g1["denominator"], 10)
        self.assertEqual(x5["denominator"], 50)
        self.assertEqual(g1["rows"][0]["count"], 10)
        self.assertEqual(x5["rows"][0]["count"], 10)

    def test_legacy_mapping_contract_documented(self):
        # Legacy G5 is aggregate; it must never be relabelled as positional G5.
        self.assertEqual(mod.summarize([ev("2026-01-01", [7, 7, 8, 9, 10])], "X5")["denominator"], 5)
        self.assertEqual(mod.summarize([ev("2026-01-01", [7, 7, 8, 9, 10])], "G5")["denominator"], 1)

    def test_direction(self):
        self.assertEqual(mod._direction([1.0] * 40)["arrow"], "→")
        self.assertEqual(mod._direction([float(i) for i in range(40)])["arrow"], "↑")
        self.assertEqual(mod._direction([float(40-i) for i in range(40)])["arrow"], "↓")
        self.assertEqual(mod._direction([1.0] * 4)["label"], "evidência insuficiente")

    def test_invalid_target(self):
        with self.assertRaises(ValueError):
            mod.summarize([], "G6")


if __name__ == "__main__":
    unittest.main()
