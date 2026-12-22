import importlib.util
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE = Path(__file__).with_name("calendario_historico.py")
SPEC = importlib.util.spec_from_file_location("calendario_historico", MODULE)
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)

MONTH = """<!doctype html><html><body><table>
<tr><th>Dia</th><th>PPT 9h</th><th>PTM 11h</th><th>PT 14h</th><th>PTV 16h</th><th>PTN 18h</th><th>Federal</th><th>Coruja 21h</th></tr>
<tr><td><a>1 ter</a></td><td>1111 Leão</td><td>2222 Águia</td><td>3333 Burro</td><td>4444 Gato</td><td>5555 Tigre</td><td>—</td><td>6666 Cobra</td></tr>
<tr><td><a>2 qua</a></td><td>1112 Leão</td><td>2223 Águia</td><td>3334 Burro</td><td>4445 Gato</td><td>—</td><td>7777 Vaca</td><td>6667 Cobra</td></tr>
<tr><td><a>3 qui</a></td><td>—</td><td>—</td><td>—</td><td>—</td><td>—</td><td>—</td><td>—</td></tr>
<tr><td><a>5 sáb</a></td><td>1115 Leão</td><td>2226 Águia</td><td>3337 Burro</td><td>4448 Gato</td><td>5559 Tigre</td><td>—</td><td>6660 Cobra</td></tr>
</table></body></html>"""


DAY = """<!doctype html><html><body>
<h3>Resultado PT — 14h20</h3>
<table>
<tr><th>Prêmio</th><th>Milhar</th><th>Grupo</th><th>Bicho</th></tr>
<tr><td>1º</td><td>1234</td><td>09</td><td>Cobra</td></tr>
<tr><td>2º</td><td>1234</td><td>09</td><td>Cobra</td></tr>
<tr><td>3º</td><td>0000</td><td>25</td><td>Vaca</td></tr>
<tr><td>4º</td><td>5678</td><td>20</td><td>Peru</td></tr>
<tr><td>5º</td><td>9012</td><td>03</td><td>Burro</td></tr>
</table></body></html>"""


def make_db(path):
    con = sqlite3.connect(path)
    con.executescript("""
      CREATE TABLE raw_sources(id INTEGER PRIMARY KEY, source_name TEXT, original_name TEXT);
      CREATE TABLE parse_runs(id INTEGER PRIMARY KEY, raw_id INTEGER, parser_name TEXT, parser_version TEXT, run_at TEXT);
      CREATE TABLE observations(id INTEGER PRIMARY KEY, raw_id INTEGER, banca TEXT, draw_date TEXT,
        draw_time TEXT, position INTEGER, milhar TEXT, grupo INTEGER);
      CREATE TABLE rejected_rows(run_id INTEGER, row_number INTEGER, reason TEXT, row_json TEXT);
      CREATE VIEW v_clean_results AS SELECT banca,draw_date,draw_time,position,milhar,grupo FROM observations WHERE grupo BETWEEN 1 AND 25;
      INSERT INTO raw_sources VALUES(1,'OJOGODOBICHO','capture.html');
      INSERT INTO parse_runs VALUES(1,1,'ojogo_v1','1','2026-12-01T12:00:00');
    """)
    # 01/12: five positions for 09:00; four for 11:00; 14:00 absent.
    for slot in ("09:00", "11:00"):
        upto = 5 if slot == "09:00" else 4
        for p in range(1, upto + 1):
            milhar = f"{(p * 4):04d}"
            dezena = int(milhar[-2:])
            group = 25 if dezena == 0 else (dezena - 1) // 4 + 1
            con.execute("INSERT INTO observations(raw_id,banca,draw_date,draw_time,position,milhar,grupo) VALUES(1,'PT-RIO','2026-12-01',?,?,?,?)",
                        (slot, p, milhar, group))
    # Grupo zero em observação armazenada: milhar 1234 deveria ser grupo 9.
    con.execute("INSERT INTO observations(raw_id,banca,draw_date,draw_time,position,milhar,grupo) VALUES(1,'PT-RIO','2026-12-01','14:00',1,'1234',0)")
    con.execute("INSERT INTO observations(raw_id,banca,draw_date,draw_time,position,milhar,grupo) VALUES(1,'PT-RIO','2026-12-01','16:00',1,'1234',9)")
    con.execute("INSERT INTO observations(raw_id,banca,draw_date,draw_time,position,milhar,grupo) VALUES(1,'PT-RIO','2026-12-01','16:00',6,'1234',9)")
    con.execute("INSERT INTO observations(raw_id,banca,draw_date,draw_time,position,milhar,grupo) VALUES(1,'PT-RIO','2026-12-01','16:00',1,'1234',9)")
    con.execute("INSERT INTO rejected_rows VALUES(1,99,'grupo inconsistente (informado 0, derivado 9)',?)",
                (json.dumps({"banca":"PT-RIO","data":"01/12/2026","hora":"14:00","posicao":"2","milhar":"1234","grupo":"0"}),))
    con.execute("INSERT INTO rejected_rows VALUES(1,100,'grupo inconsistente (informado 0, derivado 25)',?)",
                (json.dumps({"banca":"PT-RIO","data":"01/12/2026","hora":"14:00","posicao":"3","milhar":"0000","grupo":"0"}),))
    con.commit()
    con.close()


class CalendarArchiveTests(unittest.TestCase):
    def test_archive_detects_weekday_saturday_and_no_draw(self):
        parsed = mod.parse_month_archive(MONTH, 2026, 12)
        self.assertEqual(set(parsed["days"]["2026-12-01"]["slots"]), {
            "09:00", "11:00", "14:00", "16:00", "18:00", "21:00"
        })
        self.assertNotIn("18:00", parsed["days"]["2026-12-02"]["slots"])
        self.assertTrue(parsed["days"]["2026-12-02"]["federal_reference"])
        self.assertEqual(parsed["days"]["2026-12-05"]["slots"]["19:00"], "PTN")
        self.assertEqual(parsed["days"]["2026-12-03"]["slots"], {})
        self.assertEqual(mod._group_from_milhar("0000"), 25)
        daily = mod.parse_day_archive(DAY, "2026-12-01")
        self.assertEqual(daily["results"][("14:00", 3)]["milhar"], "0000")
        self.assertEqual(daily["results"][("14:00", 3)]["group"], 25)
        self.assertIn("14:00", daily["slots"])

    def test_0000_without_daily_reference_remains_ambiguous(self):
        finding = {
            "kind": "rejected_group_row", "date": "2026-12-01", "time": "14:00",
            "position": "1", "milhar": "0000", "informed_group": "0",
            "derived_group": 25, "classification": "informed_zero_with_valid_milhar",
        }
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(mod, "_fetch_day", side_effect=OSError("sem conexão")):
                sources, warnings = mod._enrich_group_zero([finding], Path(tmp))
        self.assertEqual(sources, [])
        self.assertTrue(warnings)
        self.assertEqual(finding["classification"], "ambiguous_0000_group_zero")
        self.assertEqual(finding["reference_state"], "DAY_PAGE_UNAVAILABLE")

    def test_daily_reference_group_is_itself_checked_against_milhar(self):
        bad_html = DAY.replace("<td>0000</td><td>25</td>", "<td>0000</td><td>00</td>")
        parsed = mod.parse_day_archive(bad_html, "2026-12-01")
        self.assertEqual(parsed["results"][("14:00", 3)]["group"], 0)
        self.assertEqual(parsed["results"][("14:00", 3)]["derived_group"], 25)
        finding = {
            "kind": "rejected_group_row", "date": "2026-12-01", "time": "14:00",
            "position": "3", "milhar": "0000", "informed_group": "0",
            "derived_group": 25, "classification": "informed_zero_with_valid_milhar",
        }
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(mod, "_fetch_day", return_value=(parsed, {"date": "2026-12-01", "url": "fixture", "sha256": "x", "fetched": False})):
                mod._enrich_group_zero([finding], Path(tmp))
        self.assertEqual(finding["classification"], "reference_source_inconsistent")
        self.assertEqual(finding["reference_state"], "SOURCE_PAGE_GROUP_INCONSISTENT")

    def test_full_audit_five_prize_coverage_and_group_zero_classification(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "data/store").mkdir(parents=True)
            (root / "reports/calendario_referencia/dias").mkdir(parents=True)
            (root / "site").mkdir()
            db = root / "data/store/data.db"
            make_db(db)
            (root / "reports/calendario_referencia/2026-12.html").write_text(MONTH, encoding="utf-8")
            (root / "reports/calendario_referencia/dias/2026-12-01.html").write_text(DAY, encoding="utf-8")
            report, json_path, csv_path = mod.audit(
                root, root / "site", root / "reports/calendario_referencia"
            )
            self.assertEqual(report["range"], {"start":"2026-12-01","end":"2026-12-01"})
            day = report["days"][0]
            by_slot = {x["time"]: x for x in day["slots"]}
            self.assertEqual(by_slot["09:00"]["state"], "COMPLETE_5_PRIZES")
            self.assertEqual(by_slot["11:00"]["state"], "INCOMPLETE_OR_CONFLICT")
            self.assertEqual(by_slot["11:00"]["missing_positions"], [5])
            self.assertEqual(by_slot["14:00"]["state"], "INCOMPLETE_OR_CONFLICT")
            self.assertEqual(by_slot["14:00"]["invalid_positions"], [1])
            self.assertEqual(by_slot["16:00"]["state"], "INCOMPLETE_OR_CONFLICT")
            self.assertEqual(by_slot["16:00"]["duplicate_positions"], [1])
            self.assertEqual(by_slot["16:00"]["extra_positions"], [6])
            self.assertEqual(report["summary"]["duplicate_positions"], 1)
            self.assertEqual(report["summary"]["extra_positions"], 1)
            self.assertEqual(report["group_zero_summary"]["placeholder_0000"], 0)
            self.assertEqual(report["group_zero_summary"]["informed_zero_total"], 3)
            self.assertEqual(report["group_zero_summary"]["stored_zero_total"], 1)
            self.assertEqual(report["group_zero_summary"]["informed_zero_with_valid_milhar"], 3)
            self.assertEqual(report["group_zero_summary"]["confirmed_group_mismatch"], 3)
            self.assertEqual(report["group_zero_summary"]["stored_invalid"], 1)
            self.assertTrue(json_path.is_file())
            self.assertTrue(csv_path.is_file())
            self.assertTrue(Path(report["group_zero_csv"]).is_file())
            self.assertEqual(report["summary"]["expected_draws"], 6)


if __name__ == "__main__":
    unittest.main()
