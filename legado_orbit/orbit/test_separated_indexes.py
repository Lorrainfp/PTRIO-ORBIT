import json, tempfile, unittest
from pathlib import Path
from orbit.painel_inst import secao_dataset_federal, secao_dataset_desconhecida

class SeparatedIndexesTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        store=self.root/"data"/"store"
        store.mkdir(parents=True)
        official={"modalidade":"LOTERIA_FEDERAL_OFICIAL","fonte_primaria":"CAIXA_PORTAL_LOTERIAS",
                  "concurso":6109,"data":"2026-10-14","posicao":1,"bilhete":"087637",
                  "milhar":"7637","grupo_derivado":10,"raw_sha256":"a"*64}
        unknown={"data":"19/12/2026","posicao":1,"milhar":"8019","grupo":5,
                 "source_name":"OJOGODOBICHO"}
        (store/"federal_caixa_dataset.jsonl").write_text(json.dumps(official)+"\n",encoding="utf-8")
        (store/"desconhecida_dataset.jsonl").write_text(json.dumps(unknown)+"\n",encoding="utf-8")
    def tearDown(self): self.tmp.cleanup()
    def test_official_panel_only_reads_caixa_index(self):
        html=secao_dataset_federal(str(self.root))
        self.assertIn("087637",html)
        self.assertIn("6109",html)
        self.assertNotIn("8019",html)
        self.assertIn("CAIXA",html)
    def test_unknown_panel_keeps_third_party_results_separate(self):
        html=secao_dataset_desconhecida(str(self.root))
        self.assertIn("8019",html)
        self.assertIn("OJOGODOBICHO",html)
        self.assertNotIn("087637",html)
        self.assertIn("NÃO OFICIAL",html)
    def test_legacy_federal_sidecar_is_not_promoted(self):
        store=self.root/"data"/"store"
        old={"data":"20/12/2026","posicao":2,"milhar":"3506","grupo":2,"source":"OJOGODOBICHO"}
        (store/"federal_dataset.jsonl").write_text(json.dumps(old)+"\n",encoding="utf-8")
        official=secao_dataset_federal(str(self.root))
        unknown=secao_dataset_desconhecida(str(self.root))
        self.assertNotIn("3506",official)
        self.assertIn("3506",unknown)

if __name__=="__main__": unittest.main()
