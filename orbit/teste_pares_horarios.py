#!/usr/bin/env python3
"""Regressoes locais para comparacao pareada e horario PTN de sabado."""
import pathlib
import sqlite3
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
sys.path.insert(0, str(ROOT / "runtime"))
from ptrio_parsers import parse_ojogodobicho
sys.path.insert(0, str(ROOT / 'orbit'))
from revisao import divergencias_ativas

def html(caption):
    if "Domingo" in caption:
        # A página preservada de domingo contém somente PT e PTV; PPT/PTM
        # aparecem como 0000 (não apurados) e PTN não integra a grade.
        return f"""<table><caption>{caption}</caption>
        <tr><th>Posicao</th><th>PPT</th><th>PTM</th><th>PT</th><th>PTV</th></tr>
        <tr><td>1º</td><td>0000-0</td><td>0000-0</td><td>3333-3</td><td>4444-4</td></tr>
        </table>"""
    return f"""<table><caption>{caption}</caption>
    <tr><th>Posicao</th><th>PPT</th><th>PTM</th><th>PT</th><th>PTV</th><th>PTN</th></tr>
    <tr><td>1º</td><td>1111-1</td><td>2222-2</td><td>3333-3</td><td>4444-4</td><td>5555-5</td></tr>
    </table>"""

sab = parse_ojogodobicho(html("Sabado, 19 de Dezembro de 2026"))["rows"]
dom = parse_ojogodobicho(html("Domingo, 20 de Dezembro de 2026"))["rows"]
assert any(r["hora"] == "19:00" and r["milhar"] == "5555" for r in sab), "PTN sabado nao virou 19:00"
assert {r["hora"] for r in dom} == {"14:00", "16:00"}, "domingo deve conter somente PT e PTV"
assert not any(r["hora"] in ("09:00", "11:00", "18:00", "21:00") for r in dom), "slot sem apuração entrou no domingo"

sys.path.insert(0, str(ROOT / "orbit"))
import calendario
# Matriz semanal baseada na página preservada e na normalização HH:00.
for slot, expected in {
    ("2026-12-20", "09:00"): False, ("2026-12-20", "11:00"): False,
    ("2026-12-20", "14:00"): True, ("2026-12-20", "16:00"): True,
    ("2026-12-20", "18:00"): False, ("2026-12-20", "21:00"): False,
    ("2026-12-23", "18:00"): False, ("2026-12-23", "14:00"): True,
    ("2026-12-19", "18:00"): False, ("2026-12-19", "19:00"): True,
    ("2026-12-19", "21:00"): True, ("2026-12-21", "09:00"): True,
    ("2026-12-21", "19:00"): False, ("2026-12-25", "14:00"): False,
    ("2026-12-24", "21:00"): False, ("2026-12-26", "21:00"): False,
}.items():
    assert calendario.existe(*slot) is expected, f"calendario divergente: {slot}"
assert not calendario.existe("data-invalida", "14:00"), "data inválida foi aceita"
assert not calendario.existe("2026-12-21", "20:00"), "horário fora da grade foi aceito"

with tempfile.TemporaryDirectory() as tmp:
    p = pathlib.Path(tmp) / "PIXNOBICHO" / "2026-12-19"
    p.mkdir(parents=True)
    (p / "sample.html").write_text("Deu no poste das 18 h PT Rio 19/12/2026", encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "runtime" / "ptrio_horarios.py"),
                        str(pathlib.Path(tmp)), "2026-12-19"],
                       capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "19:00", "extrator PixNoBicho nao normalizou sabado"
    p2 = pathlib.Path(tmp) / "PIXNOBICHO" / "2026-12-20"
    p2.mkdir(parents=True)
    (p2 / "sample.html").write_text("Deu no poste das 18 h PT Rio 20/12/2026", encoding="utf-8")
    r2 = subprocess.run([sys.executable, str(ROOT / "runtime" / "ptrio_horarios.py"),
                         str(pathlib.Path(tmp)), "2026-12-20"],
                        capture_output=True, text=True)
    assert r2.returncode == 0 and r2.stdout.strip() == "18:00", "extrator deve preservar o rótulo bruto para auditoria"\n    assert not calendario.existe("2026-12-20", r2.stdout.strip()), "slot dominical inválido passou pelo calendário"

panel = (ROOT / "orbit" / "painel_inst.py").read_text(encoding="utf-8")
assert "mp-g3" not in panel, "seletor de terceiro grupo ainda existe"
assert "Acompanhar três grupos" not in panel, "rotulo de tres grupos ainda existe"
assert "third_to_second" not in panel, "transicao de terceiro grupo ainda existe"
assert "Comparar dois grupos" not in panel and "mp-g1" not in panel and "mp-g2" not in panel, "comparacao/seletores de grupos ainda aparecem no mapa"
assert "Teste da hipótese de propagação" in panel and "second_to_first" in panel, "teste de hipotese foi removido"
# Divergencia antiga com os dois lados em quarentena nao pode continuar como alerta ativo.
con = sqlite3.connect(":memory:")
con.executescript("""
CREATE TABLE divergences(id INTEGER, obs_a INTEGER, obs_b INTEGER);
CREATE TABLE quarantine(observation_id INTEGER);
INSERT INTO divergences VALUES(1, 10, 11), (2, 20, 21);
INSERT INTO quarantine VALUES(10), (11), (20);
""")
assert divergencias_ativas(con) == 1, "contador nao separa par resolvido de divergencia ativa"
con.execute("INSERT INTO quarantine VALUES(21)")
assert divergencias_ativas(con) == 0, "par totalmente isolado continua como divergencia ativa"
con.close()
print("regressoes: OK (pares, divergencias, grade semanal, PTN sabado, domingo somente PT/PTV)")
