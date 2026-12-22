import importlib.util
import pathlib
import re
import shutil
import sqlite3
import subprocess
import unittest
from datetime import date, timedelta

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


    def test_render_keeps_all_filters_and_separates_arrow_from_occurrence(self):
        con = sqlite3.connect(":memory:")
        con.execute(
            "CREATE TABLE v_clean_results(draw_date TEXT,draw_time TEXT,position INTEGER,"
            "grupo INTEGER,milhar TEXT,banca TEXT)"
        )
        for i in range(40):
            day = (date(2026, 1, 1) + timedelta(days=i)).isoformat()
            for pos in range(1, 6):
                group = ((i + pos - 1) % 25) + 1
                milhar = f"{(group - 1) * 4 + 1:04d}"
                con.execute(
                    "INSERT INTO v_clean_results VALUES(?,?,?,?,?,?)",
                    (day, "09:00", pos, group, milhar, "PT-RIO"),
                )
        html = mod.render(con, [f"Animal {i}" for i in range(1, 26)], [""] * 25)
        for control in ("trend-target", "trend-window", "trend-hours", "trend-week",
                        "trend-month", "trend-start", "trend-end"):
            self.assertIn(f"id={control}", html)
        self.assertIn("trend-direction", html)
        self.assertIn("trend-occ", html)
        self.assertIn("Comparações OOS", html)
        self.assertIn("walk-forward", html)
        self.assertIn("atraso é somente referência comparativa", html)
        node = shutil.which("node")
        if node:
            script = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
            checked = subprocess.run([node, "--check", "-"], input=script, text=True, capture_output=True)
            self.assertEqual(checked.returncode, 0, checked.stderr)
        for label in ("1º prêmio", "2º prêmio", "3º prêmio", "4º prêmio", "5º prêmio", "1º ao 5º"):
            self.assertIn(label, html)
        con.close()

    def test_invalid_target(self):
        with self.assertRaises(ValueError):
            mod.summarize([], "G6")


if __name__ == "__main__":
    unittest.main()
