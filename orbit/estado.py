"""Gera ESTADO.md: resumo verificavel do sistema. Uso: estado.py RAIZ MODO CODIGO"""
import math, os, sqlite3, subprocess, sys
from datetime import datetime
raiz, modo, rc = sys.argv[1:4]
ro = lambda p: sqlite3.connect(f"file:{p}?mode=ro", uri=True)
def sf(x, n, p):
    if x <= 0 or n == 0:
        return 1.0
    if x > n or p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    termos = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
              + i * math.log(p) + (n - i) * math.log1p(-p) for i in range(x, n + 1)]
    maior = max(termos)
    return min(1.0, math.exp(maior) * sum(math.exp(v - maior) for v in termos))
L = ["# ESTADO DO SISTEMA PT-RIO ORBIT",
     f"Gerado: {datetime.now():%d/%m/%Y %H:%M} (Sao Paulo) | modo: {modo} | rotina: " + ("OK" if rc == "0" else f"ERRO (codigo {rc})"), ""]
try:
    lab, st = ro(raiz + "/data/lab/lab.db"), ro(raiz + "/data/store/data.db")
    ic = (lab.execute("PRAGMA integrity_check").fetchone()[0], st.execute("PRAGMA integrity_check").fetchone()[0])
    modos = dict(lab.execute("SELECT mode, COUNT(*) FROM preds GROUP BY mode").fetchall())
    t1 = lab.execute("SELECT event_time FROM lab_log WHERE event='HIPOTESE' ORDER BY id LIMIT 1").fetchone()
    q = "FROM preds p {j} outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' AND p.predictor='gap_v1' AND p.target='G1' AND p.k=3 AND p.created_at>?"
    n = h = pend = 0
    if t1:
        n, h = lab.execute("SELECT COUNT(*), COALESCE(SUM(o.hit),0) " + q.format(j="JOIN"), (t1[0],)).fetchone()
        pend = lab.execute("SELECT COUNT(*) " + q.format(j="LEFT JOIN") + " AND o.pred_id IS NULL", (t1[0],)).fetchone()[0]
    d = {}
    for dt, tm, pos in st.execute("SELECT draw_date, draw_time, position FROM v_clean_results"):
        d.setdefault((dt, tm), set()).add(pos)
    comp = sorted(k for k, v in d.items() if v == {1, 2, 3, 4, 5})
    pv = f"{sf(h, n, 0.12):.3f}".replace(".", ",")
    L += ["## Resumo",
          (f"- Dados ate: {comp[-1][0]} {comp[-1][1]} ({len(comp)} sorteios completos)" if comp else "- Dados: nenhum sorteio completo"),
          f"- H1 (gap_v1, G1, 3 grupos): n={n}/250 | acertos={h} | acaso=12,0% | p={pv} | {pend} aguardando | EM ANDAMENTO (decidir so com n=250)"]
    r = subprocess.run("sha256sum -c SHA256SUMS --quiet", shell=True, cwd=raiz + "/runtime", capture_output=True)
    L += ["", "## Verificacao", f"- Codigo (runtime/SHA256SUMS): {'OK' if r.returncode == 0 else 'DIFERENTE'}",
          f"- lab.db: integridade {ic[0]} | previsoes por modo {modos}", f"- data.db: integridade {ic[1]} | {len(comp)} sorteios completos"]
except Exception as e:
    L += ["## Verificacao", f"- ERRO ao ler os bancos: {type(e).__name__}"]
L += ["", "## Operacao",
      "- Agenda (Sao Paulo): a cada 20 min das 07:10 as 22:50, mais 23:30 e 00:10-01:10. A variavel ORBIT_ATIVO liga/desliga.",
      "- Dono do livro-razao: a nuvem (o celular fica somente leitura enquanto ela estiver ativa).",
      "- Segredos: TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID (nunca no codigo).", "",
      "## Para quem continuar", "- Leia PROTOCOLO.md, CHANGELOG.md e PENDENCIAS.md antes de evoluir.", ""]
open(os.path.join(raiz, "ESTADO.md"), "w").write("\n".join(L) + "\n")
print("ESTADO.md atualizado")
