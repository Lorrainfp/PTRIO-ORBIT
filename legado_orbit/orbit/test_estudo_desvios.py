import sqlite3
import unittest

from orbit.estudo_desvios import position_metrics, lab_metrics, LEGACY


class StudyDeviationTests(unittest.TestCase):
    def test_partial_positions_are_counted_independently(self):
        c = sqlite3.connect(":memory:")
        c.execute("CREATE TABLE v_clean_results(draw_date,draw_time,position,milhar,grupo)")
        c.executemany("INSERT INTO v_clean_results VALUES(?,?,?,?,?)", [
            ("2026-12-20","09:00",1,"0001",1),
            ("2026-12-20","09:00",3,"0009",3),
            ("2026-12-20","09:00",5,"0000",None),
            ("2026-12-21","09:00",1,"0005",2),
            ("2026-12-21","09:00",1,"0005",2),
            ("2026-12-21","09:00",2,"0010",3),
        ])
        m = position_metrics(c)
        self.assertEqual(m["G1"]["n"], 2)
        self.assertEqual(m["G1"]["counts"][0], 1)
        self.assertEqual(m["G1"]["counts"][1], 1)
        self.assertEqual(m["G2"]["n"], 1)
        self.assertEqual(m["G3"]["n"], 1)
        self.assertEqual(m["G5"]["n"], 0)
        self.assertEqual(m["TODOS"]["n"], 4)

    def test_legacy_g5_is_aggregate_not_fifth_prize(self):
        self.assertEqual(LEGACY["TODOS"]["uniform_n"], 580)
        self.assertNotIn("G5", LEGACY)
        self.assertEqual(LEGACY["G1"]["h1_hits"], 2)

    def test_lab_metrics_keep_targets_separate(self):
        c = sqlite3.connect(":memory:")
        c.row_factory = sqlite3.Row
        c.executescript("""
        CREATE TABLE preds(id INTEGER,mode TEXT,target TEXT,predictor TEXT,
          draw_date TEXT,draw_slot TEXT,picks TEXT);
        CREATE TABLE outcomes(pred_id INTEGER,hit INTEGER,actual TEXT);
        INSERT INTO preds VALUES(1,'BACKTEST','G1','gap','2026-12-20','09:00','[1,2,3]');
        INSERT INTO preds VALUES(2,'BACKTEST','TODOS','gap','2026-12-20','11:00','[1,2,3]');
        INSERT INTO preds VALUES(3,'LIVE','G5','freq','2026-12-21','09:00','[1,2,3]');
        INSERT INTO preds VALUES(4,'LIVE','G5','freq','2026-12-21','11:00','[1,2,4]');
        INSERT INTO outcomes VALUES(1,1,'[1]');
        INSERT INTO outcomes VALUES(2,0,'[2,3]');
        INSERT INTO preds VALUES(5,'BACKTEST','TODOS','gap','2026-12-19','11:00','[1,2,3]');
        INSERT INTO outcomes VALUES(5,1,'[1,2,3,4,5]');
        """)
        perf, stability = lab_metrics(c)
        self.assertEqual({x["target"] for x in perf}, {"G1","TODOS"})
        todos = next(x for x in perf if x["target"] == "TODOS")
        expected_chance = ((1 - .88 ** 2) + (1 - .88 ** 5)) / 2
        self.assertAlmostEqual(todos["chance"], expected_chance)
        self.assertEqual(stability[0]["unique_sets"], 2)
        self.assertEqual(stability[0]["changes"], 1)


if __name__ == "__main__":
    unittest.main()
