import unittest
import sqlite3
import tempfile
import json
from ptrio_lab_core import TARGETS, grupo, groups_of, chance, is_hit, hit_count, poisson_binomial_sf
from ptrio_lab_read import LabRead

class TargetSemanticsTests(unittest.TestCase):
    def test_targets_are_five_positions_plus_aggregate(self):
        self.assertEqual(TARGETS, ("G1","G2","G3","G4","G5","TODOS"))

    def test_each_position_is_independent(self):
        draw = ("2026-12-22", "09:00", ("0001","0005","0009","0013","0017"))
        self.assertEqual(groups_of(draw,"G1"), [1])
        self.assertEqual(groups_of(draw,"G2"), [2])
        self.assertEqual(groups_of(draw,"G3"), [3])
        self.assertEqual(groups_of(draw,"G4"), [4])
        self.assertEqual(groups_of(draw,"G5"), [5])
        self.assertEqual(groups_of(draw,"TODOS"), [1,2,3,4,5])

    def test_0000_is_missing_not_group_25(self):
        self.assertIsNone(grupo("0000"))
        draw = ("2026-12-22","09:00",("0000","0005","0009","0013","0017"))
        self.assertEqual(groups_of(draw,"G1"), [])
        self.assertEqual(groups_of(draw,"TODOS"), [2,3,4,5])

    def test_chance_base(self):
        self.assertAlmostEqual(chance("G1",3), .12)
        self.assertAlmostEqual(chance("G5",3), .12)
        self.assertAlmostEqual(chance("TODOS",3), 1 - (1 - 3/25) ** 5)
        self.assertLess(chance("TODOS",3), .5)

    def test_todos_chance_tracks_valid_position_exposure(self):
        self.assertAlmostEqual(chance("TODOS", 3, positions=1), .12)
        self.assertAlmostEqual(chance("TODOS", 3, positions=2), 1 - .88 ** 2)
        self.assertAlmostEqual(chance("TODOS", 3, positions=5), 1 - .88 ** 5)
        self.assertAlmostEqual(chance("G5", 3, positions=1), .12)

    def test_todos_double_requires_both_groups_and_marks_partial(self):
        draw = ("2026-12-22", "09:00", ("0001", "0005", "0009", "0013", "0017"))
        self.assertEqual(is_hit(draw, "TODOS", [1, 2]), 1)
        self.assertEqual(is_hit(draw, "TODOS", [1, 6]), 0)
        self.assertEqual(hit_count(draw, "TODOS", [1, 6]), 1)
        self.assertEqual(is_hit(draw, "TODOS", [6, 7]), 0)
        # Compatibilidade: registros antigos de TODOS com k=3 mantêm regra antiga.
        self.assertEqual(is_hit(draw, "TODOS", [1, 6, 7]), 1)

    def test_todos_double_chance_is_probability_both_groups_appear(self):
        expected = 1 - 2 * (24/25) ** 5 + (23/25) ** 5
        self.assertAlmostEqual(chance("TODOS", 2, positions=5), expected)
        self.assertLess(chance("TODOS", 2), chance("TODOS", 3))

    def test_read_layer_hides_superseded_todos_triple(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = tmp + "/lab.db"
            con = sqlite3.connect(db)
            con.executescript("""
                CREATE TABLE preds(
                    id INTEGER PRIMARY KEY, mode TEXT, predictor TEXT, target TEXT,
                    k INTEGER, draw_date TEXT, draw_slot TEXT, picks TEXT
                );
                CREATE TABLE outcomes(pred_id INTEGER, hit INTEGER, actual TEXT);
            """)
            actual = json.dumps([1, 2, 3, 4, 5])
            con.execute("INSERT INTO preds VALUES(1,'LIVE','freq_all_v1','TODOS',3,'2026-12-23','21:00','[1,2,3]')")
            con.execute("INSERT INTO outcomes VALUES(1,1,?)", (actual,))
            con.execute("INSERT INTO preds VALUES(2,'LIVE','freq_all_v1','TODOS',2,'2026-12-23','21:00','[1,6]')")
            con.execute("INSERT INTO outcomes VALUES(2,0,?)", (actual,))
            con.execute("INSERT INTO preds VALUES(3,'LIVE','freq_all_v1','TODOS',3,'2026-12-22','21:00','[1,2,3]')")
            con.execute("INSERT INTO outcomes VALUES(3,1,?)", (actual,))
            con.commit()
            con.close()
            reader = LabRead()
            reader.db = db
            rows = reader.summary()
            todos = [r for r in rows if r["target"] == "TODOS"]
            self.assertEqual(len(todos), 1)
            self.assertEqual(todos[0]["k"], 2)
            self.assertEqual(todos[0]["hits"], 0)
            self.assertEqual(reader.series("LIVE")[("TODOS", "freq_all_v1")], [0])
            live = reader.live_rows()
            self.assertEqual(len(live), 1)
            self.assertEqual(live[0]["k"], 2)

    def test_poisson_binomial_tail_handles_mixed_exposure(self):
        probs = [.12, 1 - .88 ** 2, 1 - .88 ** 5]
        expected = 1 - (1 - probs[0]) * (1 - probs[1]) * (1 - probs[2])
        self.assertAlmostEqual(poisson_binomial_sf(1, probs), expected, places=12)
        self.assertAlmostEqual(poisson_binomial_sf(1, [.12] * 3), 1 - .88 ** 3, places=12)

    def test_lab_summary_uses_each_todos_exposure(self):
        import os, sqlite3, tempfile
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "lab.db")
            con = sqlite3.connect(path)
            con.executescript("""
              CREATE TABLE preds(id INTEGER,mode TEXT,predictor TEXT,target TEXT,k INTEGER,
                draw_date TEXT,draw_slot TEXT);
              CREATE TABLE outcomes(pred_id INTEGER,hit INTEGER,actual TEXT);
              INSERT INTO preds VALUES
                (1,'BACKTEST','freq','TODOS',2,'2026-12-20','09:00'),
                (2,'BACKTEST','freq','TODOS',2,'2026-12-21','09:00');
              INSERT INTO outcomes VALUES
                (1,1,'[1]'),
                (2,1,'[1,2,3,4,5]');
            """)
            con.commit()
            con.close()
            lab = LabRead()
            lab.db = path
            row = next(x for x in lab.summary() if x["target"] == "TODOS")
            p1 = 0.0
            p5 = 1 - 2 * (24/25) ** 5 + (23/25) ** 5
            self.assertAlmostEqual(row["chance"], (p1 + p5) / 2)
            self.assertAlmostEqual(row["p"], p1 * p5)

    def test_legacy_migration_preserves_and_relabels_old_aggregate(self):
        import os, sqlite3, tempfile
        from ptrio_lab_migrate import migrate
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "lab.db")
            con = sqlite3.connect(path)
            con.executescript("""
              CREATE TABLE runs(id INTEGER PRIMARY KEY,kind TEXT NOT NULL,params TEXT NOT NULL,started_at INTEGER NOT NULL);
              INSERT INTO runs VALUES(1,'BACKTEST','{}',1);
              CREATE TABLE preds(id INTEGER PRIMARY KEY,run_id INTEGER NOT NULL REFERENCES runs(id),
                mode TEXT NOT NULL CHECK(mode IN('BACKTEST','LIVE')),predictor TEXT NOT NULL,
                target TEXT NOT NULL CHECK(target IN('G1','G5')),k INTEGER NOT NULL CHECK(k BETWEEN 1 AND 24),
                draw_date TEXT NOT NULL,draw_slot TEXT NOT NULL,picks TEXT NOT NULL,n_hist INTEGER NOT NULL,
                cutoff TEXT NOT NULL,input_hash TEXT NOT NULL,stale_days INTEGER NOT NULL,created_at INTEGER NOT NULL,
                UNIQUE(mode,predictor,target,k,draw_date,draw_slot));
              CREATE TABLE outcomes(pred_id INTEGER PRIMARY KEY REFERENCES preds(id),run_id INTEGER NOT NULL REFERENCES runs(id),
                actual TEXT NOT NULL,hit INTEGER NOT NULL,scored_at INTEGER NOT NULL);
              CREATE TRIGGER outcome_after_pred BEFORE INSERT ON outcomes WHEN NEW.scored_at <
                (SELECT created_at FROM preds WHERE id=NEW.pred_id)
                BEGIN SELECT RAISE(ABORT,'outcome before prediction'); END;
              INSERT INTO preds VALUES(1,1,'BACKTEST','freq','G5',3,'2026-12-20','09:00','[1,2,3]',12,'2026-12-19','abc',0,2);
              INSERT INTO outcomes VALUES(1,1,'[1,2]',1,3);
            """)
            con.commit()
            digest_before = LabRead._digest(con, 1)
            con.close()
            result = migrate(path)
            con = sqlite3.connect(path)
            digest_after = LabRead._digest(con, 1)
            target = con.execute("SELECT target FROM preds WHERE id=1").fetchone()[0]
            count = con.execute("SELECT COUNT(*) FROM outcomes").fetchone()[0]
            legacy_target = con.execute("SELECT target FROM preds_legacy WHERE id=1").fetchone()[0]
            con.close()
            self.assertEqual(result["status"], "migrado")
            self.assertEqual(target, "TODOS")
            self.assertEqual(count, 1)
            self.assertEqual(digest_before, digest_after)
            self.assertEqual(legacy_target, "G5")
            self.assertTrue(os.path.isfile(path + ".pre_targets.bak"))


if __name__ == "__main__":
    unittest.main()
