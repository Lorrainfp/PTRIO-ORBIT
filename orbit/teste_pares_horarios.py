#!/usr/bin/env python3
"""Regressoes locais para comparacao pareada e horario PTN de sabado."""
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
sys.path.insert(0, str(ROOT / "runtime"))
from ptrio_parsers import parse_ojogodobicho

def html(caption):
    return f"""<table><caption>{caption}</caption>
    <tr><th>Posicao</th><th>PPT</th><th>PTM</th><th>PT</th><th>PTV</th><th>PTN</th></tr>
    <tr><td>1º</td><td>1111-1</td><td>2222-2</td><td>3333-3</td><td>4444-4</td><td>5555-5</td></tr>
    </table>"""

sab = parse_ojogodobicho(html("Sabado, 19 de Dezembro de 2026"))["rows"]
dom = parse_ojogodobicho(html("Domingo, 20 de Dezembro de 2026"))["rows"]
assert any(r["hora"] == "19:00" and r["milhar"] == "5555" for r in sab), "PTN sabado nao virou 19:00"
assert any(r["hora"] == "18:00" and r["milhar"] == "5555" for r in dom), "PTN domingo deixou de ser 18:00"

with tempfile.TemporaryDirectory() as tmp:
    p = pathlib.Path(tmp) / "PIXNOBICHO" / "2026-12-19"
    p.mkdir(parents=True)
    (p / "sample.html").write_text("Deu no poste das 18 h PT Rio 19/12/2026", encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "runtime" / "ptrio_horarios.py"),
                        str(pathlib.Path(tmp) / "PIXNOBICHO"), "2026-12-19"],
                       capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "19:00", "extrator PixNoBicho nao normalizou sabado"
    p2 = pathlib.Path(tmp) / "PIXNOBICHO" / "2026-12-20"
    p2.mkdir(parents=True)
    (p2 / "sample.html").write_text("Deu no poste das 18 h PT Rio 20/12/2026", encoding="utf-8")
    r2 = subprocess.run([sys.executable, str(ROOT / "runtime" / "ptrio_horarios.py"),
                         str(pathlib.Path(tmp) / "PIXNOBICHO"), "2026-12-20"],
                        capture_output=True, text=True)
    assert r2.returncode == 0 and r2.stdout.strip() == "18:00", "domingo foi alterado indevidamente"

panel = (ROOT / "orbit" / "painel_inst.py").read_text(encoding="utf-8")
assert "mp-g3" not in panel, "seletor de terceiro grupo ainda existe"
assert "Acompanhar três grupos" not in panel, "rotulo de tres grupos ainda existe"
assert "third_to_second" not in panel, "transicao de terceiro grupo ainda existe"
assert '[1,2].map(n=>' in panel and '[1,2].forEach((n,i)=>' in panel, "painel nao limita graficos a dois grupos"
print("regressoes 0049: OK (pares, PTN sabado 19:00, domingo 18:00)")
