import json, sqlite3, tempfile, unittest
from pathlib import Path
from nova_orbit.core import connect
from nova_orbit.universes import classify_records, import_federal_caixa_jsonl, universe_summary, reclassify_record

class UniverseIsolationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.con=connect(self.root/"nova.db")

    def tearDown(self):
        self.con.close()
        self.tmp.cleanup()

    def add_source(self):
        n=self.con.execute("SELECT COUNT(*) FROM sources").fetchone()[0]+1
        cur=self.con.execute("INSERT INTO sources(kind,label,source_path,sha256,imported_at,status,row_count,details_json) VALUES(?,?,?,?,?,?,?,?)",
            ("fixture",f"fixture-{n}",f"fixture-{n}",f"hash-{n}","now","OK",0,"{}"))
        return cur.lastrowid

    def add_record(self,domain,payload):
        sid=self.add_source()
        cur=self.con.execute("INSERT INTO records(source_id,domain,record_key,event_at,payload_json) VALUES(?,?,?,?,?)",
            (sid,domain,str(self.con.execute("SELECT COUNT(*) FROM records").fetchone()[0]),None,json.dumps(payload)))
        self.con.commit()
        return cur.lastrowid

    def test_three_universes_never_collapse_into_one(self):
        regular=self.add_record("v_clean_results",{"banca":"PT-RIO","data":"23/12/2026","hora":"14:00","posicao":1,"milhar":"8826","grupo":7})
        unknown=self.add_record("unknown_extraction",{"source_name":"OJOGODOBICHO","milhar":"8019","posicao":1})
        other=self.add_record("unrelated",{"value":"x"})
        result=classify_records(self.con)
        self.assertEqual(result["new_assignments"],2)
        got={int(r["record_id"]):r["universe_id"] for r in self.con.execute("SELECT record_id,universe_id FROM universe_assignments")}
        self.assertEqual(got[regular],"PT_RIO_REGULAR")
        self.assertEqual(got[unknown],"DESCONHECIDA")
        self.assertNotIn(other,got)
        self.assertEqual(self.con.execute("SELECT classification_status FROM universe_assignments WHERE record_id=?",(unknown,)).fetchone()[0],"QUARENTENA")

    def test_federal_requires_caixa_marker_and_five_unique_positions(self):
        p=self.root/"federal.jsonl"
        rows=[]
        for pos,ticket in enumerate(["087637","075621","078748","055165","075592"],1):
            dezena=int(ticket[-2:]); group=25 if dezena==0 else (dezena-1)//4+1
            rows.append({"modalidade":"LOTERIA_FEDERAL_OFICIAL","fonte_primaria":"CAIXA_PORTAL_LOTERIAS",
              "concurso":6109,"data":"2026-10-14","posicao":pos,"bilhete":ticket,"grupo_derivado":group,
              "raw_sha256":"a"*64})
        p.write_text("\n".join(json.dumps(x) for x in rows)+"\n",encoding="utf-8")
        result=import_federal_caixa_jsonl(self.con,p)
        self.assertEqual(result["valid_rows"],5)
        self.assertEqual(result["inserted"],5)
        again=import_federal_caixa_jsonl(self.con,p)
        self.assertEqual(again["inserted"],0)
        changed_capture=[dict(x,raw_sha256="c"*64) for x in rows]
        p.write_text("\\n".join(json.dumps(x) for x in changed_capture)+"\\n",encoding="utf-8")
        reingest=import_federal_caixa_jsonl(self.con,p)
        self.assertEqual(reingest["inserted"],0)
        self.assertEqual(self.con.execute("SELECT COUNT(*) FROM records WHERE domain='federal_caixa'").fetchone()[0],5)
        classify_records(self.con)
        row=self.con.execute("SELECT universe_id,classification_status FROM universe_assignments LIMIT 1").fetchone()
        self.assertEqual(row["universe_id"],"FEDERAL_OFICIAL")
        self.assertEqual(row["classification_status"],"PROVISORIA")

    def test_federal_third_party_rows_are_not_accepted_as_official(self):
        p=self.root/"not-caixa.jsonl"
        p.write_text(json.dumps({"concurso":1,"posicao":1,"bilhete":"12345","modalidade":"FEDERAL","fonte_primaria":"OJOGODOBICHO"})+"\n",encoding="utf-8")
        result=import_federal_caixa_jsonl(self.con,p)
        self.assertEqual(result["valid_rows"],0)
        self.assertEqual(result["inserted"],0)

    def test_partial_federal_contest_is_rejected(self):
        p=self.root/"partial.jsonl"
        row={"modalidade":"LOTERIA_FEDERAL_OFICIAL","fonte_primaria":"CAIXA_PORTAL_LOTERIAS",
          "concurso":1,"data":"2026-10-14","posicao":1,"bilhete":"12345","grupo_derivado":12,"raw_sha256":"b"*64}
        p.write_text(json.dumps(row)+"\n",encoding="utf-8")
        result=import_federal_caixa_jsonl(self.con,p)
        self.assertEqual(result["valid_rows"],0)
        self.assertEqual(result["inserted"],0)

    def test_assignments_are_append_only_and_reclassification_is_versioned(self):
        rid=self.add_record("v_clean_results",{"banca":"PT-RIO"})
        classify_records(self.con)
        first=self.con.execute("SELECT * FROM universe_assignments WHERE record_id=?",(rid,)).fetchone()
        second_id=reclassify_record(self.con,rid,"DESCONHECIDA","QUARENTENA","revisão com evidência",{"ticket":"12345"})
        second=self.con.execute("SELECT * FROM universe_assignments WHERE id=?",(second_id,)).fetchone()
        self.assertEqual(first["assignment_version"],1)
        self.assertEqual(second["assignment_version"],2)
        self.assertEqual(second["supersedes_id"],first["id"])
        self.assertEqual(first["universe_id"],"NAO_CLASSIFICADA")
        self.assertEqual(second["universe_id"],"DESCONHECIDA")
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("UPDATE universe_assignments SET universe_id='FEDERAL_OFICIAL' WHERE id=?",(first["id"],))
        self.assertEqual(universe_summary(self.con)[2]["quarantined"],1)

    def test_summary_keeps_provisional_and_quarantine_visible(self):
        self.add_record("v_clean_results",{"banca":"PT-RIO"})
        self.add_record("unknown_extraction",{})
        classify_records(self.con)
        summary={x["id"]:x for x in universe_summary(self.con)}
        self.assertEqual(summary["PT_RIO_REGULAR"]["provisional"],1)
        self.assertEqual(summary["DESCONHECIDA"]["quarantined"],1)

if __name__=="__main__": unittest.main()
