import json, tempfile, unittest
from pathlib import Path
from ptrio_federal_caixa import normalize, _append_jsonl, _first_missing_contest

class CaixaFederalTests(unittest.TestCase):
    def payload(self):
        return {"numero":6109,"dataApuracao":"14/10/2026","tipoJogo":"FEDERAL",
                "listaDezenas":["087637","075621","078748","055165","075592"]}
    def test_preserves_six_digit_ticket_and_derives_group(self):
        rows=normalize(self.payload(),"a"*64)
        self.assertEqual(len(rows),5)
        self.assertEqual(rows[0]["bilhete"],"087637")
        self.assertEqual(rows[0]["milhar"],"7637")
        self.assertEqual(rows[0]["dezena"],"37")
        self.assertEqual(rows[0]["grupo_derivado"],10)
        self.assertEqual(rows[0]["fonte_primaria"],"CAIXA_PORTAL_LOTERIAS")
    def test_rejects_non_five_prizes(self):
        p=self.payload(); p["listaDezenas"]=["12345"]
        with self.assertRaises(ValueError): normalize(p,"b"*64)
    def test_rejects_invalid_ticket(self):
        p=self.payload(); p["listaDezenas"][0]="ABC637"
        with self.assertRaises(ValueError): normalize(p,"c"*64)
    def test_resume_finds_first_missing_contest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"fed.jsonl"
            rows=[{"concurso":n,"posicao":pos} for n in (1,3) for pos in range(1,6)]
            p.write_text("\n".join(json.dumps(row) for row in rows)+"\n",encoding="utf-8")
            self.assertEqual(_first_missing_contest(p,5),2)
    def test_append_is_idempotent_and_conflicts_fail(self):
        rows=normalize(self.payload(),"d"*64)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"fed.jsonl"
            self.assertEqual(_append_jsonl(p,rows),5)
            self.assertEqual(_append_jsonl(p,rows),0)
            changed=normalize({**self.payload(),"listaDezenas":["999999",*self.payload()["listaDezenas"][1:]]},"e"*64)
            with self.assertRaises(ValueError): _append_jsonl(p,changed)

if __name__=="__main__": unittest.main()
