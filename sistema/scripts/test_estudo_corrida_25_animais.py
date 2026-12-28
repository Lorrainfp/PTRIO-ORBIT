import csv,tempfile,unittest
from pathlib import Path
from estudo_corrida_25_animais import read_events,calculate,write_outputs
class Tests(unittest.TestCase):
 def make(self,root,n=116,universe="PTI_REGULAR",omit=None):
  p=Path(root)/"d.csv"
  with p.open("w",encoding="utf-8",newline="") as f:
   w=csv.writer(f);w.writerow(["draw_date","draw_slot","position","animal_group","universe"])
   from datetime import date,timedelta
   start=date(2026,1,1)
   for d in range(n):
    for pos in range(1,6):
     if omit==(d,pos):continue
     w.writerow([(start+timedelta(days=d)).isoformat(),"09:00",pos,((d+pos-2)%25)+1,universe])
  return p
 def test_all_25_and_selection_rule(self):
  with tempfile.TemporaryDirectory() as td:
   ev=read_events(self.make(td));_,rows,meta=calculate(ev)
   for t in ("G1","G2","G3","G4","G5","TODOS"):
    rr=[x for x in rows if x["target"]==t];self.assertEqual(len(rr),25);self.assertEqual(len(meta[t]["selected_groups"]),8);self.assertEqual(len(meta[t]["not_highlighted_groups"]),17)
    ordered=sorted(rr,key=lambda x:(-x["final_count"],x["animal_group"]));self.assertEqual(meta[t]["selected_groups"],[x["animal_group"] for x in ordered[:8]])
 def test_incomplete_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   with self.assertRaisesRegex(ValueError,"incompleto"):read_events(self.make(td,omit=(0,5)))
 def test_federal_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   with self.assertRaisesRegex(ValueError,"não é PT-RIO regular"):read_events(self.make(td,universe="FEDERAL"))
 def test_exact_sample_size(self):
  with tempfile.TemporaryDirectory() as td:
   with self.assertRaisesRegex(ValueError,"esperados 116"):write_outputs(read_events(self.make(td,n=115)),Path(td)/"out",116)
if __name__=="__main__":unittest.main()
