import pathlib,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"orbit"))
import mapa_engenharia as m
class MapaEngenhariaTests(unittest.TestCase):
 def test_ids_and_edges(self):
  ids={x["id"] for x in m.COMPONENTS}
  self.assertEqual(len(ids),len(m.COMPONENTS))
  self.assertTrue(all(e[0] in ids and e[1] in ids for e in m.EDGES))
 def test_database_failure_blocks_consumers(self):
  d={x["id"]:x["impact"] for x in m.simulate_fault("database")}
  self.assertEqual(d["motor"],"bloqueado"); self.assertEqual(d["calendario"],"bloqueado"); self.assertEqual(d["painel"],"bloqueado")
 def test_replay_failure_is_degradation_not_total_block(self):
  d={x["id"]:x["impact"] for x in m.simulate_fault("replay")}
  self.assertEqual(d["painel"],"degradado"); self.assertEqual(d["documentos"],"degradado")
 def test_publication_failure_does_not_backpropagate(self):
  d={x["id"]:x["impact"] for x in m.simulate_fault("publicacao")}
  self.assertNotIn("database",d); self.assertNotIn("motor",d)
 def test_unknown_component_fails(self):
  with self.assertRaises(ValueError): m.simulate_fault("x")
 def test_audit_does_not_create_or_touch_database(self):
  with tempfile.TemporaryDirectory() as t:
   root=pathlib.Path(t); (root/".github/workflows").mkdir(parents=True)
   d={x["id"]:x for x in m.audit(root)["nodes"]}
   self.assertEqual(d["publicacao"]["state"],"nao_configurado_no_codigo")
   self.assertFalse((root/"data").exists())
 def test_panel_contains_simulator(self):
  s=m.render(ROOT); self.assertIn('id="engenharia-rastreabilidade"',s); self.assertIn('id="eng-fault"',s); self.assertIn("Simular propagação",s)
if __name__=="__main__": unittest.main(verbosity=2)
