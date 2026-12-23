import unittest

from ptrio_parsers import parse_ojogodobicho


def page(day, weekday, fed_values):
    rows = "".join(
        f"<tr><td>{i}</td><td>{(i*4-3):04d}-{i}</td><td>{value}</td></tr>"
        for i, value in enumerate(fed_values, 1)
    )
    return (
        "<table><caption>"
        f"{weekday}, {day}"
        "</caption><thead><tr><th></th><th>PPT</th><th>FED</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


class FederalParserTests(unittest.TestCase):
    def test_wednesday_federal_is_separate_and_uses_20h(self):
        out = parse_ojogodobicho(page(
            "23 de Dezembro de 2026", "Quarta-Feira",
            ["8019-05", "3506-02", "6462-16", "1478-20", "6823-06"],
        ))
        self.assertEqual(len(out["federal_rows"]), 5)
        self.assertEqual(out["federal_rows"][0]["hora"], "20:00")
        self.assertEqual(out["federal_rows"][0]["calendario"], "REGULAR")
        self.assertTrue(all(x["source"] == "OJOGODOBICHO" for x in out["federal_rows"]))
        self.assertTrue(all(x["hora"] == "20:00" for x in out["federal_rows"]))

    def test_sunday_federal_is_separate_and_uses_morning_slot(self):
        out = parse_ojogodobicho(page(
            "27 de Dezembro de 2026", "Domingo",
            ["8019-05", "3506-02", "6462-16", "1478-20", "6823-06"],
        ))
        self.assertEqual({x["hora"] for x in out["federal_rows"]}, {"11:00"})

    def test_special_calendar_day_is_not_guessed_as_regular(self):
        out = parse_ojogodobicho(page(
            "26 de Dezembro de 2026", "Sábado",
            ["8019-05", "3506-02", "6462-16", "1478-20", "6823-06"],
        ))
        self.assertEqual({x["hora"] for x in out["federal_rows"]}, {None})
        self.assertEqual({x["calendario"] for x in out["federal_rows"]}, {"EXCECAO_CALENDARIO"})

    def test_inconsistent_group_is_rejected(self):
        out = parse_ojogodobicho(page(
            "23 de Dezembro de 2026", "Quarta-Feira",
            ["8019-25", "3506-02", "6462-16", "1478-20", "6823-06"],
        ))
        self.assertEqual(len(out["federal_rows"]), 4)
        self.assertNotIn("8019", {x["milhar"] for x in out["federal_rows"]})

    def test_zero_federal_column_does_not_create_rows(self):
        out = parse_ojogodobicho(page(
            "23 de Dezembro de 2026", "Quarta-Feira",
            ["0000-0"] * 5,
        ))
        self.assertEqual(out["federal_rows"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
