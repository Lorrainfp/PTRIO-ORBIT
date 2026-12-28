#!/usr/bin/env python3
"""Auditoria as-of do livro-razao (item 7 do PENDENCIAS.md).
Uso: orbit/asof_audit.py [RAIZ] [--cutoff YYYY-MM-DD] [--json] [--all]

Verifica:
1. Predicoes LIVE de gap_v1 G1 k=3 registradas DEPOIS do horario do sorteio (backfill)
2. Reconstroi o H1 em um corte (padrao: hoje)
3. Compara H1 com e sem backfill

Detalhe: created_at e epoch (ptrio_painel usa time.localtime);
draw_slot e "HH:00" em Sao Paulo; considera backfill o que foi criado > slot+20min
(o sorteio real costuma ser :20)."""
import argparse
import json
import math
import os
import re
import sqlite3
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.dont_write_bytecode = True
SP = ZoneInfo("America/Sao_Paulo")
MARGIN = 20  # minutos apos o slot (draw real costuma ser :20)


def parse_dt(s):
    if s is None:
        return None
    if isinstance(s, (int, float)):
        try:
            return datetime.fromtimestamp(s, tz=SP).replace(tzinfo=None)
        except (ValueError, OSError):
            return None
    s = str(s).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
                "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except (ValueError, TypeError):
            continue
    m = re.match(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})", s)
    if m:
        return datetime.strptime(f"{m.group(1)} {m.group(2)}", "%Y-%m-%d %H:%M")
    return None


def sf(x, n, p):
    if x <= 0:
        return 1.0
    if x > n:
        return 0.0
    t = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
         + i * math.log(p) + (n - i) * math.log1p(-p) for i in range(x, n + 1)]
    m = max(t)
    return min(1.0, math.exp(m) * sum(math.exp(v - m) for v in t))


def main():
    ap = argparse.ArgumentParser(description="Auditoria as-of do livro-razao")
    ap.add_argument("raiz", nargs="?", default=".")
    ap.add_argument("--cutoff", help="corte: YYYY-MM-DD (padrao: hoje)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--all", action="store_true", help="listar todas as validas")
    args = ap.parse_args()

    lab_db = os.path.join(args.raiz, "data", "lab", "lab.db")
    if not os.path.exists(lab_db):
        print(f"ERRO: {lab_db} nao existe", file=sys.stderr)
        return 1

    cutoff = args.cutoff or datetime.now().strftime("%Y-%m-%d")

    con = sqlite3.connect(f"file:{lab_db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row

    try:
        h1_row = con.execute(
            "SELECT event_time FROM lab_log WHERE event='HIPOTESE' ORDER BY id LIMIT 1"
        ).fetchone()
    except sqlite3.OperationalError:
        h1_row = None
    h1_time = h1_row["event_time"] if h1_row else None

    try:
        rows = con.execute("""
            SELECT p.id, p.draw_date, p.draw_slot, p.created_at, o.hit
            FROM preds p LEFT JOIN outcomes o ON o.pred_id = p.id
            WHERE p.mode='LIVE' AND p.predictor='gap_v1' AND p.target='G1' AND p.k=3
            ORDER BY p.id
        """).fetchall()
    except sqlite3.OperationalError as e:
        print(f"ERRO: schema inesperado: {e}", file=sys.stderr)
        return 2
    con.close()

    total = len(rows)
    hits_total = sum(1 for r in rows if r["hit"] == 1)

    valid, backfill, undated = [], [], []
    for r in rows:
        cdt = parse_dt(r["created_at"])
        ddt = parse_dt(f"{r['draw_date']} {r['draw_slot']}")
        if cdt is None or ddt is None:
            undated.append((r, cdt, ddt))
            continue
        cutoff_dt = ddt + timedelta(minutes=MARGIN)
        if cdt > cutoff_dt:
            backfill.append((r, cdt, ddt))
        else:
            valid.append((r, cdt, ddt))

    n_valid = len(valid)
    h_valid = sum(1 for r, _, _ in valid if r["hit"] == 1)
    n_back = len(backfill)
    h_back = sum(1 for r, _, _ in backfill if r["hit"] == 1)
    n_und = len(undated)

    p_valid = sf(h_valid, n_valid, 0.12) if n_valid else 1.0
    p_all = sf(hits_total, total, 0.12) if total else 1.0

    result = {
        "cutoff": cutoff,
        "h1_started_at": h1_time,
        "margin_min": MARGIN,
        "total": total, "total_hits": hits_total, "p_all": round(p_all, 4),
        "valid": n_valid, "valid_hits": h_valid, "p_valid": round(p_valid, 4),
        "backfill": n_back, "backfill_hits": h_back,
        "undated": n_und,
        "backfill_details": [
            {"id": r["id"], "draw_date": r["draw_date"], "draw_slot": r["draw_slot"],
             "created_at": r["created_at"], "hit": r["hit"],
             "delta_min": round((cdt - ddt).total_seconds() / 60, 1)}
            for r, cdt, ddt in backfill
        ],
    }

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"Auditoria as-of | cutoff={cutoff}")
        print(f"H1 registrada em: {h1_time or '(sem registro)'}")
        print(f"Total gap_v1 G1 k=3 LIVE: n={total} hits={hits_total} "
              f"({100*hits_total/total if total else 0:.1f}%) p={p_all:.4f}")
        print(f"  validas (created_at <= draw_time+{MARGIN}min): n={n_valid} hits={h_valid} p={p_valid:.4f}")
        print(f"  backfill (created_at >  draw_time+{MARGIN}min): n={n_back} hits={h_back}")
        print(f"  sem data: n={n_und}")
        if backfill:
            print()
            print(f"BACKFILL DETECTADO em {n_back} predicoes:")
            for r, cdt, ddt in backfill:
                delta = (cdt - ddt).total_seconds() / 60
                print(f"  id={r['id']} draw={r['draw_date']} {r['draw_slot']} "
                      f"created_at={r['created_at']} hit={r['hit']} delta={delta:.0f}min")
        if args.all and valid:
            print()
            print("Todas as validas:")
            for r, cdt, ddt in valid:
                print(f"  id={r['id']} draw={r['draw_date']} {r['draw_slot']} "
                      f"created_at={r['created_at']} hit={r['hit']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
