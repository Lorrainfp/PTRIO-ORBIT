"""Regressao: OJOGODOBICHO na pagina real preservada."""
import glob, sys
sys.path.insert(0, "runtime")
from ptrio_parsers import parse_ojogodobicho as parse
f = glob.glob("data/store/raw/88654bc4*.html")
if not f:
    print("teste_parser: pagina de referencia ausente, pulado"); sys.exit(0)
r = parse(open(f[0], encoding="utf-8", errors="replace").read())["rows"]
g1 = {x["hora"]: x["milhar"] for x in r if x["posicao"] == 1}
ok = len(r) == 20 and {x["data"] for x in r} == {"20/12/2026"} and g1 == {"09:00": "8374", "11:00": "1308", "14:00": "6303", "16:00": "7075"}
print("teste_parser:", "OK" if ok else "REPROVADO"); sys.exit(0 if ok else 1)
