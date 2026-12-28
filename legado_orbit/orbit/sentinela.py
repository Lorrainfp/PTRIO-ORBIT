"""Avisa se os mesmos 5 premios aparecem em sorteios diferentes (ontem ou hoje). So leitura."""
import sqlite3, sys
from datetime import date, timedelta
con = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
hoje = date.fromisoformat(sys.argv[2])
corte = (hoje - timedelta(days=1)).isoformat()
by = {}
for d, t, p, m in con.execute("SELECT draw_date,draw_time,position,milhar FROM v_clean_results"):
    by.setdefault((d, t), {})[p] = m
seq = {}
for k, v in by.items():
    if sorted(v) == [1, 2, 3, 4, 5]:
        seq.setdefault(tuple(v[i] for i in range(1, 6)), []).append(k)
for s, ks in seq.items():
    if len(ks) > 1 and max(ks)[0] >= corte:
        print("PT-RIO ALERTA: resultado repetido " + " ".join(s) + " em " +
              ", ".join(f"{d} {t}" for d, t in sorted(ks)))
