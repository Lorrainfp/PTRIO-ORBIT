"""Gera relatorio final automatico e alerta no Telegram quando H1 alcancar n=250."""
import math, os, sqlite3, subprocess, sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.dont_write_bytecode = True
raiz = sys.argv[1] if len(sys.argv) > 1 else "."
lab_path = os.path.join(raiz, "data", "lab", "lab.db")
flag_path = os.path.join(raiz, "orbit", ".h1_n250_emitido")
rel_path = os.path.join(raiz, "RELATORIO_H1_N250.md")

def sf(x, n, p):
    """Cauda binomial exata, numericamente estavel."""
    if x <= 0:
        return 1.0
    if n <= 0 or x > n or p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    termos = [
        math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
        + i * math.log(p) + (n - i) * math.log1p(-p)
        for i in range(x, n + 1)
    ]
    maior = max(termos)
    return min(1.0, math.exp(maior) * sum(math.exp(v - maior) for v in termos))

if not os.path.exists(lab_path):
    sys.exit(0)

con = sqlite3.connect(f"file:{lab_path}?mode=ro", uri=True)
t1 = con.execute("SELECT event_time FROM lab_log WHERE event='HIPOTESE' ORDER BY id LIMIT 1").fetchone()
if not t1:
    con.close()
    sys.exit(0)

n, hits = con.execute("""
    SELECT COUNT(*), COALESCE(SUM(o.hit), 0)
    FROM preds p
    JOIN outcomes o ON o.pred_id = p.id
    WHERE p.mode='LIVE' AND p.predictor='gap_v1' AND p.target='G1' AND p.k=3 AND p.created_at > ?
""", (t1[0],)).fetchone()
con.close()

if int(n) < 250 or os.path.exists(rel_path):
    sys.exit(0)

n = int(n)
hits = int(hits)
taxa = hits / n
p_val = sf(hits, n, 0.12)
decisao = "SINAL ACIMA DO ACASO (p < 0,05)" if p_val < 0.05 else "SEM EVIDENCIA ACIMA DO ACASO (p >= 0,05)"
agora_str = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%d/%m/%Y %H:%M")

md = (
    f"# RELATORIO FINAL H1 (n=250)\n\n"
    f"- Gerado em: {agora_str} (Sao Paulo)\n"
    f"- Estrategia/alvo: `gap_v1`, `G1`, `k=3` (modo `LIVE`)\n"
    f"- Amostra pontuada: `n={n}` | Acertos: `{hits}` (`{taxa*100:.1f}%` vs. `12,0%` ao acaso)\n"
    f"- Valor-p (binomial, p0=0,12): `{p_val:.4f}`\n"
    f"- Decisao: **{decisao}**\n"
)
with open(rel_path, "w", encoding="utf-8") as fh:
    fh.write(md)

with open(flag_path, "w", encoding="utf-8") as fh:
    fh.write(f"emitido em {agora_str}: n={n} acertos={hits} p={p_val:.4f}\n")

tg_script = os.path.join(raiz, "orbit", "tg.py")
if os.path.exists(tg_script):
    resumo = f"PT-RIO H1 CONCLUIDA (n={n}): acertos={hits} ({taxa*100:.1f}%), p={p_val:.4f} -> {decisao}"
    subprocess.run(["python3", tg_script, "msg", resumo], check=False)

print("Relatorio H1 n=250 gerado:", rel_path)
