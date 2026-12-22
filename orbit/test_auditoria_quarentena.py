import pathlib,sqlite3,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"orbit"))
import auditoria_quarentena as aq
class AuditoriaQuarentenaTests(unittest.TestCase):
 def make_db(self,p):
  c=sqlite3.connect(p)
  c.executescript("""
  CREATE TABLE raw_sources(id INTEGER PRIMARY KEY,source_name TEXT,stored_rel TEXT,sha256 TEXT);
  CREATE TABLE observations(id INTEGER PRIMARY KEY,raw_id INTEGER,banca TEXT,draw_date TEXT,draw_time TEXT,position INTEGER,milhar TEXT,grupo INTEGER);
  CREATE TABLE divergences(id INTEGER PRIMARY KEY,obs_a INTEGER,obs_b INTEGER,banca TEXT,draw_date TEXT,draw_time TEXT,position INTEGER);
  CREATE TABLE quarantine(observation_id INTEGER PRIMARY KEY,divergence_id INTEGER);
  CREATE TABLE rejected_rows(id INTEGER PRIMARY KEY,row_json TEXT);
  CREATE VIEW v_clean_results AS SELECT * FROM observations WHERE id NOT IN (SELECT observation_id FROM quarantine);
  """)
  c.executemany("INSERT INTO raw_sources VALUES(?,?,?,?)",[(1,"A","missing/a.html","a"),(2,"A","missing/b.html","b"),(3,"B","missing/c.html","c")])
  c.executemany("INSERT INTO observations VALUES(?,?,?,?,?,?,?,?)",[
   (1,1,"PT-RIO","2026-12-20","09:00",1,"1234",9),
   (2,2,"PT-RIO","2026-12-20","09:00",1,"1234",9),
   (3,3,"PT-RIO","2026-12-20","09:00",1,"9999",25),
   (4,1,"PT-RIO","2026-12-20","09:00",2,"0000",25)])
  c.executemany("INSERT INTO divergences VALUES(?,?,?,?,?,?,?)",[(1,1,3,"PT-RIO","2026-12-20","09:00",1),(2,1,2,"PT-RIO","2026-12-20","09:00",1)])
  c.executemany("INSERT INTO quarantine VALUES(?,?)",[(1,1),(3,1)])
  c.execute("INSERT INTO rejected_rows VALUES(1,'placeholder 0000')")
  c.commit();c.close()
 def test_read_only_audit_detects_quarantine_duplicates_conflicts_and_zero(self):
  with tempfile.TemporaryDirectory() as t:
   db=pathlib.Path(t)/"x.db";self.make_db(db);before=aq.sha256(db)
   r=aq.audit(db,t)
   self.assertEqual(r["integrity_check"],"ok")
   self.assertEqual(r["quarantine"]["total"],2)
   self.assertEqual(r["quarantine"]["fully_isolated_pairs"],1)
   self.assertEqual(r["quarantine"]["active_pairs"],1)
   self.assertEqual(len(r["duplicates_same_source"]),1)
   self.assertEqual(len(r["conflicts_by_event_position"]),1)
   self.assertEqual(r["milhar_0000_by_source"][0]["rows_0000"],1)
   self.assertTrue(r["database_unchanged_during_audit"])
   self.assertEqual(before,aq.sha256(db))
 def test_no_source_label_column_is_reported_as_missing(self):
  with tempfile.TemporaryDirectory() as t:
   db=pathlib.Path(t)/"x.db";self.make_db(db)
   self.assertFalse(aq.audit(db,t)["source_label_time_persisted"])
if __name__=="__main__":unittest.main(verbosity=2)
