#!/usr/bin/env python3
"""
orbit/dashboard.py - Painel visual completo do PT-RIO ORBIT.

Somente leitura. Autocontido (SVG inline, zero CDN).
Gera site/index.html com KPIs, graficos de 1 e 2 eixos, heatmap e tabelas.

Uso:
    python3 orbit/dashboard.py <raiz> [pasta_saida]
"""
import os
import sys
import math
import json
import sqlite3
import time
import subprocess
import html as H
from datetime import datetime, timezone, timedelta

try:
    from zoneinfo import ZoneInfo
    SP = ZoneInfo("America/Sao_Paulo")
except Exception:
    SP = timezone(timedelta(hours=-3))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import revisao as REV
except Exception:
    REV = None

try:
    import forense as FORENSE
except Exception:
    FORENSE = None


# ---------------- utilitarios ----------------
def esc(s):
    return H.escape(str(s))


def pf(x):
    if x is None:
        return "-"
    return f"{x * 100:.1f}%"


def pn(x):
    if x is None:
        return "-"
    if x == 0:
        return "0"
    if x < 0.001:
        return f"{x:.1e}"
    return f"{x:.3g}"


def sf(h, n, p):
    """Cauda binomial exata, calculada em log para evitar overflow/underflow."""
    if h <= 0:
        return 1.0
    if n <= 0 or h > n or p <= 0:
        return 0.0
    if p >= 1:
        return 1.0
    termos = []
    lp, lq = math.log(p), math.log1p(-p)
    for k in range(h, n + 1):
        termos.append(
            math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
            + k * lp + (n - k) * lq
        )
    maior = max(termos)
    return min(1.0, math.exp(maior) * sum(math.exp(x - maior) for x in termos))


def p_acaso(target, k=3, positions=5):
    if not 1 <= int(k) <= 24:
        raise ValueError("k deve estar entre 1 e 24")
    p = int(k) / 25
    if target in ("G1", "G2", "G3", "G4", "G5"):
        return p
    if target == "TODOS":
        positions = int(positions)
        if not 0 <= positions <= 5:
            raise ValueError("positions deve estar entre 0 e 5")
        return 1 - (1 - p) ** positions
    raise ValueError("alvo invalido")


def poisson_binomial_sf(h, probabilities):
    """P(X >= h) para observações com chances-base diferentes."""
    probs = [float(p) for p in probabilities]
    n = len(probs)
    if h <= 0:
        return 1.0
    if h > n:
        return 0.0
    if any(p < 0 or p > 1 for p in probs):
        raise ValueError("probabilidades devem estar entre 0 e 1")
    d = [0.0] * h
    d[0] = 1.0
    tail = 0.0
    for p in probs:
        tail += d[h - 1] * p
        for j in range(h - 1, 0, -1):
            d[j] = d[j] * (1 - p) + d[j - 1] * p
        d[0] *= 1 - p
    return min(1.0, max(0.0, tail))


def ro(path):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


# ---------------- SVG ----------------
def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" '
            f'class="chart" preserveAspectRatio="xMidYMid meet">{body}</svg>')


def line(x1, y1, x2, y2, color="#e2e8f0", width=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{color}" stroke-width="{width}"{d}/>')


def txt(x, y, s, size=10, anchor="start", color="#64748b"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" '
            f'text-anchor="{anchor}" fill="{color}">{esc(s)}</text>')


# ---------------- graficos ----------------
def chart_h1(points, goal=250, p0=0.12):
    """Grafico de 2 eixos: taxa acumulada (esq) + -log10(p) (dir)."""
    if not points:
        return '<div class="empty">Sem dados de H1 ainda. Aguarde os primeiros palpites LIVE.</div>'

    W, H_ = 720, 280
    pt, pb, pl, pr = 40, 50, 56, 60
    pw, ph = W - pl - pr, H_ - pt - pb

    cum = []
    for n, hits in points:
        rate = hits / n if n else 0
        pv = sf(hits, n, p0)
        nlg = -math.log10(max(pv, 1e-6))
        cum.append((n, hits, rate, pv, nlg))

    max_n = max(goal, points[-1][0], 10)
    max_rate = max([r for _, _, r, _, _ in cum] + [p0 * 1.5, 0.25])
    max_nl = max([nl for _, _, _, _, nl in cum] + [3.5])

    def x_of(n):
        return pl + (n / max_n) * pw

    def y1_of(r):
        return pt + ph - (r / max_rate) * ph

    def y2_of(nl):
        return pt + ph - (nl / max_nl) * ph

    b = []
    for i in range(5):
        y = pt + i * ph / 4
        b.append(line(pl, y, pl + pw, y, "#e2e8f0"))

    # linha de significancia p=0.05 (eixo direito)
    nl_thr = -math.log10(0.05)
    if nl_thr <= max_nl:
        y = y2_of(nl_thr)
        b.append(line(pl, y, pl + pw, y, "#dc2626", 1, "2,3"))
        b.append(txt(pl + pw - 4, y - 4, "p=0.05", 9, "end", "#dc2626"))

    # linha de meta n=250
    if goal <= max_n:
        xg = x_of(goal)
        b.append(line(xg, pt, xg, pt + ph, "#f59e0b", 1, "4,3"))
        b.append(txt(xg - 3, pt + 10, f"meta n={goal}", 9, "end", "#b45309"))

    # eixos
    b.append(line(pl, pt + ph, pl + pw, pt + ph, "#94a3b8"))
    b.append(line(pl, pt, pl, pt + ph, "#94a3b8"))
    b.append(line(pl + pw, pt, pl + pw, pt + ph, "#94a3b8"))

    # ticks X
    step = max(1, max_n // 5)
    for n in range(0, max_n + 1, step):
        x = x_of(n)
        b.append(line(x, pt + ph, x, pt + ph + 4, "#94a3b8"))
        b.append(txt(x, pt + ph + 17, str(n), 9, "middle"))

    # ticks Y1 (taxa, esq)
    for i in range(5):
        v = max_rate * i / 4
        y = y1_of(v)
        b.append(txt(pl - 6, y + 3, f"{v * 100:.0f}%", 9, "end"))

    # ticks Y2 (-log10 p, dir)
    for i in range(int(math.ceil(max_nl)) + 1):
        y = y2_of(i)
        b.append(txt(pl + pw + 6, y + 3, str(i), 9, "start"))

    # labels dos eixos
    b.append(txt(pl - 42, pt + ph / 2, "taxa", 10, "middle", "#475569"))
    b.append(txt(pl + pw + 46, pt + ph / 2, "-log10(p)", 10, "middle", "#475569"))
    b.append(txt(pl + pw / 2, pt + ph + 32, "n (amostra)", 10, "middle", "#475569"))

    # linha de acaso
    b.append(line(pl, y1_of(p0), pl + pw, y1_of(p0), "#94a3b8", 1, "4,3"))
    b.append(txt(pl + 6, y1_of(p0) - 4, f"acaso {pf(p0)}", 9, "start", "#64748b"))

    # series
    if len(cum) > 1:
        p1 = " ".join(f"{x_of(n):.1f},{y1_of(r):.1f}" for n, _, r, _, _ in cum)
        p2 = " ".join(f"{x_of(n):.1f},{y2_of(nl):.1f}" for n, _, _, _, nl in cum)
        b.append(f'<polyline points="{p1}" fill="none" stroke="#2563eb" stroke-width="2"/>')
        b.append(f'<polyline points="{p2}" fill="none" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="3,2"/>')

    for n, _, r, _, _ in cum:
        b.append(f'<circle cx="{x_of(n):.1f}" cy="{y1_of(r):.1f}" r="2.5" fill="#2563eb"/>')

    # legenda
    b.append(f'<rect x="{pl}" y="8" width="10" height="3" fill="#2563eb"/>')
    b.append(txt(pl + 14, 11, "taxa acumulada (esq)", 9, "#334155"))
    b.append(f'<rect x="{pl + 180}" y="8" width="10" height="3" fill="#dc2626"/>')
    b.append(txt(pl + 194, 11, "-log10(p) (dir)", 9, "#334155"))

    return svg(W, H_, "".join(b))


def chart_draws_per_day(series):
    """Barras simples: uma serie, um eixo."""
    if not series:
        return '<div class="empty">Sem dados de sorteios por dia.</div>'
    series = series[-30:]
    W, H_ = 720, 180
    pt, pb, pl, pr = 16, 40, 36, 12
    pw, ph = W - pl - pr, H_ - pt - pb
    n = len(series)
    mx = max(v for _, v in series) or 1
    step = pw / max(n - 1, 1)

    b = []
    for i in range(4):
        y = pt + i * ph / 3
        b.append(line(pl, y, pl + pw, y, "#e2e8f0"))

    bw = max(3, min(step * 0.7, 30))
    for i, (_, v) in enumerate(series):
        x = pl + i * step
        bh = (v / mx) * ph
        b.append(f'<rect x="{x - bw / 2:.1f}" y="{pt + ph - bh:.1f}" '
                 f'width="{bw:.1f}" height="{bh:.1f}" fill="#2563eb" opacity="0.85"/>')

    b.append(line(pl, pt + ph, pl + pw, pt + ph, "#94a3b8"))
    b.append(line(pl, pt, pl, pt + ph, "#94a3b8"))

    for i in range(0, n, max(1, n // 6)):
        date, _ = series[i]
        x = pl + i * step
        lbl = date[5:] if len(date) > 5 else date
        b.append(txt(x, pt + ph + 16, lbl, 9, "middle"))

    for i in range(4):
        v = mx * (3 - i) / 3
        y = pt + i * ph / 3
        b.append(txt(pl - 4, y + 3, f"{v:.0f}", 9, "end"))

    b.append(txt(pl + pw / 2, pt + ph + 28, "data", 10, "middle", "#475569"))
    return svg(W, H_, "".join(b))


def chart_heatmap(hourly):
    """Heatmap hora x dia via CSS grid."""
    if not hourly:
        return '<div class="empty">Sem dados de cobertura por hora.</div>'
    dates = sorted(set(d for d, _ in hourly))[-14:]
    hours = sorted(set(h for _, h in hourly))
    if not dates or not hours:
        return '<div class="empty">Sem dados de cobertura.</div>'

    col_tpl = "58px repeat({}, minmax(20px, 1fr))".format(len(hours))
    out = ['<div class="hm">']

    out.append(f'<div class="hm-row" style="grid-template-columns:{col_tpl}">')
    out.append('<div></div>')
    for h in hours:
        out.append(f'<div class="hm-lbl">{esc(h)}</div>')
    out.append('</div>')

    for d in dates:
        out.append(f'<div class="hm-row" style="grid-template-columns:{col_tpl}">')
        out.append(f'<div class="hm-lbl">{esc(d[5:] if len(d) > 5 else d)}</div>')
        for h in hours:
            v = hourly.get((d, h), 0)
            if v == 5:
                bg, fg = "var(--accent)", "#ffffff"
            elif v >= 3:
                bg, fg = "rgba(37,99,235,0.55)", "#ffffff"
            elif v >= 1:
                bg, fg = "rgba(37,99,235,0.20)", "#0f172a"
            else:
                bg, fg = "rgba(148,163,184,0.10)", "transparent"
            out.append(
                f'<div class="hm-cell" style="background:{bg};color:{fg}" '
                f'title="{esc(d)} {esc(h)}: {v} posicoes">{v if v else ""}</div>'
            )
        out.append('</div>')

    out.append('</div>')
    return "".join(out)


# ---------------- coleta ----------------
def collect(raiz):
    D = {
        "generated": datetime.now(SP),
        "h1": {"n": 0, "hits": 0, "goal": 250, "p0": 0.12, "series": []},
        "strategies": [],
        "sources": {},
        "audit": {"comp": 0, "div": 0, "quar": 0, "unica": {}, "alias": [], "rej": []},
        "draws_per_day": [],
        "hourly": {},
        "last_complete": None,
        "last_complete_age_min": None,
        "alerts": [],
        "questions": [],
        "pending": 0,
        "today_predictions": [],
    }

    lab = os.path.join(raiz, "data/lab/lab.db")
    if os.path.exists(lab):
        try:
            con = ro(lab)
            prereg = con.execute(
                "SELECT event_time FROM lab_log WHERE event='HIPOTESE' ORDER BY id LIMIT 1"
            ).fetchone()
            n = hits = 0
            series = []
            if prereg:
                rows = con.execute(
                    "SELECT p.created_at, o.hit FROM preds p JOIN outcomes o ON o.pred_id=p.id "
                    "WHERE p.mode='LIVE' AND p.predictor='gap_v1' AND p.target='G1' AND p.k=3 "
                    "AND p.created_at>? ORDER BY p.created_at, p.id",
                    (prereg[0],)
                ).fetchall()
                for _, hit in rows:
                    n += 1
                    hits += int(hit or 0)
                    series.append((n, hits))
            else:
                D["alerts"].append("H1 sem evento HIPOTESE no livro-razao; amostra confirmatoria nao calculada.")
            D["h1"] = {"n": n, "hits": hits, "goal": 250, "p0": 0.12, "series": series}

            strat = con.execute(
                "SELECT p.mode,p.predictor,p.target,p.k,o.hit,o.actual "
                "FROM preds p JOIN outcomes o ON o.pred_id=p.id "
                "ORDER BY p.mode,p.predictor,p.target,p.k,p.draw_date,p.draw_slot,p.id"
            ).fetchall()
            grouped = {}
            for row in strat:
                mode, pred, target, k, hit, actual_json = row
                actual = json.loads(actual_json)
                if not isinstance(actual, list):
                    raise ValueError(f"resultado inválido em {target}/{pred}")
                exposure = len(actual) if target == "TODOS" else 5
                if target == "TODOS" and not 1 <= exposure <= 5:
                    raise ValueError(f"exposição inválida em TODOS: {exposure}")
                p0 = p_acaso(target, k, exposure)
                grouped.setdefault((mode, pred, target, k), []).append((int(hit), p0, exposure))
            live = {key[1:]: values for key, values in grouped.items() if key[0] == "LIVE"}
            bt = {key[1:]: values for key, values in grouped.items() if key[0] == "BACKTEST"}
            # Família fixa: 5 métodos x 6 alvos por k, incluindo alvos só com backtest.
            ks = {key[3] for key in grouped}
            m = max(len(live), 30 * max(len(ks), 1))

            for pred, target, k in sorted(set(live) | set(bt)):
                observations = live.get((pred, target, k), [])
                bt_observations = bt.get((pred, target, k), [])
                nn = len(observations)
                hh = sum(x[0] for x in observations)
                reference = observations or bt_observations
                probabilities = [x[1] for x in reference]
                p0 = sum(probabilities) / len(probabilities) if probabilities else p_acaso(target, k)
                pv = poisson_binomial_sf(hh, probabilities) if observations else 1.0
                pa = min(1.0, pv * m) if observations else 1.0
                bt_rate = (sum(x[0] for x in bt_observations) / len(bt_observations)
                           if bt_observations else None)
                if nn == 0:
                    reading, tag = "sem previsões LIVE", "muted"
                elif nn < 30:
                    reading, tag = "amostra LIVE pequena", "muted"
                elif pa < 0.05:
                    reading, tag = "acima do acaso (aj.)", "ok"
                else:
                    reading, tag = "indistinguível do acaso", "muted"
                exposures = [x[2] for x in reference]
                if target == "TODOS" and exposures:
                    exposure_label = (f"{min(exposures)} posições" if min(exposures) == max(exposures)
                                      else f"{min(exposures)}–{max(exposures)} posições")
                else:
                    exposure_label = "1 posição"
                D["strategies"].append({
                    "predictor": pred, "target": target, "k": k,
                    "n": nn, "hits": hh, "rate": (hh / nn) if nn else 0,
                    "bt_rate": bt_rate, "p0": p0, "pv": pv, "pa": pa,
                    "exposure": exposure_label,
                    "reading": reading, "tag": tag,
                })

            hoje = D["generated"].strftime("%Y-%m-%d")
            today_rows = con.execute(
                "SELECT p.draw_date, p.draw_slot, p.predictor, p.target, p.k, p.picks, p.created_at, o.hit "
                "FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id "
                "WHERE p.mode='LIVE' AND p.draw_date=? "
                "ORDER BY p.draw_slot, p.predictor, CASE p.target WHEN 'G1' THEN 1 WHEN 'G2' THEN 2 WHEN 'G3' THEN 3 WHEN 'G4' THEN 4 WHEN 'G5' THEN 5 ELSE 6 END",
                (hoje,)
            ).fetchall()
            bichos = ("Avestruz", "Aguia", "Burro", "Borboleta", "Cachorro", "Cabra", "Carneiro",
                      "Camelo", "Cobra", "Coelho", "Cavalo", "Elefante", "Galo", "Gato", "Jacare",
                      "Leao", "Macaco", "Porco", "Pavao", "Peru", "Touro", "Tigre", "Urso", "Veado", "Vaca")
            nomes = {
                "freq_all_v1": "Frequentes no historico completo",
                "freq_recent20_v1": "Frequentes nos ultimos 20 sorteios",
                "gap_v1": "Maior intervalo sem sair",
                "random_v1": "Aleatorio de controle",
                "repeat_prev_v1": "Repete grupos do sorteio anterior + frequentes",
            }
            D["today_predictions"] = [{
                "slot": r["draw_slot"], "predictor": r["predictor"],
                "strategy": nomes.get(r["predictor"], r["predictor"]),
                "target": r["target"], "k": r["k"],
                "picks": ", ".join(f"{int(g):02d} {bichos[int(g)-1]}" for g in __import__("json").loads(r["picks"])),
                "created": r["created_at"],
                "status": (
                    "RESULTADO CONFIRMADO" if r["hit"] is not None else
                    "FUTURO · NÃO SORTEADO" if datetime.strptime(r["draw_date"] + " " + r["draw_slot"], "%Y-%m-%d %H:%M").replace(tzinfo=SP) > D["generated"] else
                    "AGUARDANDO RESULTADO"
                ),
            } for r in today_rows]
            D["pending"] = con.execute(
                "SELECT COUNT(*) FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id "
                "WHERE p.mode='LIVE' AND o.pred_id IS NULL"
            ).fetchone()[0]
            con.close()
        except Exception as e:
            D["alerts"].append(f"lab.db: {type(e).__name__}: {e}")

    store = os.path.join(raiz, "data/store/data.db")
    if os.path.exists(store):
        try:
            con = ro(store)
            # Conta apenas posicoes sem ambiguidade; sorteio diario = 5 posicoes unicas.
            for row in con.execute(
                "SELECT draw_date, COUNT(*) FROM ("
                " SELECT draw_date, draw_time FROM v_clean_results GROUP BY draw_date, draw_time "
                " HAVING COUNT(DISTINCT position)=5 "
                " AND COUNT(DISTINCT CASE WHEN position=1 THEN milhar END)=1 "
                " AND COUNT(DISTINCT CASE WHEN position=2 THEN milhar END)=1 "
                " AND COUNT(DISTINCT CASE WHEN position=3 THEN milhar END)=1 "
                " AND COUNT(DISTINCT CASE WHEN position=4 THEN milhar END)=1 "
                " AND COUNT(DISTINCT CASE WHEN position=5 THEN milhar END)=1"
                ") GROUP BY draw_date ORDER BY draw_date"
            ):
                D["draws_per_day"].append((row[0], row[1]))
            for row in con.execute(
                "SELECT draw_date, draw_time, COUNT(*) FROM ("
                " SELECT draw_date, draw_time, position FROM v_clean_results "
                " GROUP BY draw_date, draw_time, position HAVING COUNT(DISTINCT milhar)=1"
                ") GROUP BY draw_date, draw_time"
            ):
                D["hourly"][(row[0], row[1])] = row[2]
            completos = [(dia, hora) for (dia, hora), npos in D["hourly"].items() if npos == 5]
            if completos:
                D["last_complete"] = max(completos)
                try:
                    ultimo_dt = datetime.strptime(
                        D["last_complete"][0] + " " + D["last_complete"][1], "%Y-%m-%d %H:%M"
                    ).replace(tzinfo=SP)
                    D["last_complete_age_min"] = max(
                        0, int((D["generated"] - ultimo_dt).total_seconds() // 60)
                    )
                except (TypeError, ValueError):
                    pass
            con.close()
        except Exception as e:
            D["alerts"].append(f"data.db: {type(e).__name__}: {e}")

    if REV is not None:
        try:
            R, _ = REV.auditoria(raiz)
            D["sources"] = R.get("fontes", {})
            D["audit"] = {
                "comp": R.get("comp", 0),
                "div": R.get("div", 0),
                "quar": R.get("quar", 0),
                "unica": R.get("unica", {}) or {},
                "alias": R.get("alias", []) or [],
                "rej": R.get("rej", []) or [],
            }
        except Exception as e:
            D["alerts"].append(f"revisao: {type(e).__name__}: {e}")

    # alertas derivados
    if D["audit"]["div"]:
        D["alerts"].append(f"{D['audit']['div']} divergencias abertas - revisar a mao.")
    if D["audit"]["alias"]:
        D["alerts"].append(f"ALIAS DE HORARIO em {len(D['audit']['alias'])} sorteio(s).")
    if D["pending"] > 12:
        D["alerts"].append(f"{D['pending']} palpites ao vivo sem resultado.")
    if D["h1"]["n"] < D["h1"]["goal"]:
        D["alerts"].append(
            f"H1 em n={D['h1']['n']}/{D['h1']['goal']} - decisao prematura e ruido."
        )
    unica_total = sum(D["audit"]["unica"].values())
    if unica_total > 20:
        top = sorted(D["audit"]["unica"].items(), key=lambda x: -x[1])[:2]
        det = ", ".join(f"{k}={v}" for k, v in top)
        D["alerts"].append(
            f"{unica_total} sorteios cobertos por UMA fonte so (sem conferencia cruzada): {det}."
        )
    for p, why, cnt in D["audit"]["rej"]:
        if cnt >= 10:
            D["alerts"].append(f"Parser {p} rejeitou {cnt} linhas: {why}")

    D["questions"] = [
        "A hipotese, o alvo e o limiar foram fixados antes de ver os dados?",
        "Algum horario ou banca esta mapeado errado?",
        "Existe sorteio faltando ou duplicado nas fontes?",
        "O ganho ao vivo e maior que o erro esperado para esse n?",
        "Alguem esta tomando decisao de dinheiro com base nisto?",
    ]
    return D


# ---------------- render ----------------
CSS = """
:root{--bg:#f8fafc;--fg:#0f172a;--muted:#64748b;--card:#fff;--border:#e2e8f0;
--accent:#2563eb;--warn:#f59e0b;--danger:#dc2626;--ok:#16a34a;
--mono:ui-monospace,"SF Mono",Menlo,Consolas,monospace;
--sans:-apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif}
@media(prefers-color-scheme:dark){:root{--bg:#0a0e14;--fg:#e6edf3;--muted:#8b949e;
--card:#161b22;--border:#30363d;--accent:#58a6ff;--warn:#d29922;--danger:#f85149;--ok:#3fb950}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font-family:var(--sans);font-size:14px;line-height:1.5}
main{max-width:900px;margin:0 auto;padding:16px}
h1{font-size:22px;margin:0;letter-spacing:-0.02em}
h2{font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:var(--muted);
margin:0 0 12px;font-weight:600}
.sub{color:var(--muted);margin:4px 0 16px;font-size:13px}
.pill{display:inline-block;padding:2px 8px;border-radius:999px;background:var(--warn);
color:#000;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:0.04em}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-bottom:14px}
.kpi{background:var(--card);border:1px solid var(--border);border-radius:10px;padding:12px;
display:flex;flex-direction:column}
.kpi-label{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:0.06em;
font-weight:600}
.kpi-value{font-size:24px;font-weight:700;margin-top:4px;font-variant-numeric:tabular-nums;
letter-spacing:-0.02em}
.kpi-goal{font-size:13px;color:var(--muted);font-weight:400}
.kpi-delta{font-size:11px;color:var(--muted);margin-top:2px}
.kpi-delta.ok{color:var(--ok)}.kpi-delta.warn{color:var(--warn)}.kpi-delta.danger{color:var(--danger)}
.progress{height:4px;background:var(--border);border-radius:2px;margin-top:8px;overflow:hidden}
.progress>div{height:100%;background:var(--accent);transition:width 0.4s ease}
.card{background:var(--card);border:1px solid var(--border);border-radius:12px;padding:16px;
margin-bottom:12px;overflow-x:auto}
.chart{width:100%;height:auto;display:block}
table{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}
th{text-align:left;padding:6px 8px;border-bottom:1px solid var(--border);
font-size:10px;text-transform:uppercase;letter-spacing:0.05em;color:var(--muted);font-weight:600}
td{padding:6px 8px;border-bottom:1px solid var(--border)}
td.num{text-align:right;font-family:var(--mono)}
tr:hover td{background:rgba(37,99,235,0.05)}
.tag{display:inline-block;padding:1px 6px;border-radius:4px;font-size:10px;
font-weight:600;text-transform:uppercase;letter-spacing:0.02em}
.tag.ok{background:rgba(22,163,74,0.15);color:var(--ok)}
.tag.warn{background:rgba(245,158,11,0.15);color:var(--warn)}
.tag.danger{background:rgba(220,38,38,0.15);color:var(--danger)}
.tag.muted{background:rgba(100,116,139,0.15);color:var(--muted)}
.bar{display:inline-block;height:8px;background:var(--accent);border-radius:2px;
vertical-align:middle;min-width:2px}
.empty{color:var(--muted);font-style:italic;padding:20px;text-align:center;font-size:13px}
ol,ul{padding-left:20px;margin:0}
li{margin:6px 0;font-size:13px}
.note{font-size:11px;color:var(--muted);margin-top:10px;font-style:italic;line-height:1.4}
.hm{display:flex;flex-direction:column;gap:2px}
.hm-row{display:grid;gap:2px}
.hm-lbl{font-size:10px;color:var(--muted);text-align:center;align-self:center}
.hm-cell{aspect-ratio:1;border-radius:3px;display:flex;align-items:center;
justify-content:center;font-size:10px;font-weight:600;border:1px solid transparent}
footer{text-align:center;color:var(--muted);font-size:11px;margin:24px 0 12px;
padding-top:12px;border-top:1px solid var(--border)}
@media(max-width:600px){
  main{padding:10px}
  h1{font-size:18px}
  .kpi-value{font-size:18px}
  .card{padding:12px}
  table{font-size:11px}
  th,td{padding:4px 5px}
  .card{padding:10px}
}
"""


def bar_w(rate, max_rate=0.5, max_px=80):
    if not rate:
        return 0
    w = int(min(max_px, max(2, (rate / max_rate) * max_px)))
    return w


def render(D):
    h1 = D["h1"]
    pct = min(100.0, (h1["n"] / h1["goal"]) * 100) if h1["goal"] else 0

    # palpites gerados para hoje — separados de resultados/acertos ja pontuados
    today_rows = []
    for p in D["today_predictions"]:
        today_rows.append(
            "<tr>"
            f'<td>{esc(p["slot"])}</td><td><strong>{esc(p["strategy"])}</strong></td>'
            f'<td>{esc(p["target"])}</td><td>{p["k"]}</td><td>{esc(p["picks"])}</td>'
            f'<td><span class="tag {"ok" if p["status"] == "RESULTADO CONFIRMADO" else "warn" if p["status"].startswith("FUTURO") else "muted"}">{esc(p["status"])}</span></td>'
            "</tr>"
        )
    today_table = (
        "<table><thead><tr><th>Horario-alvo</th><th>Metodo</th><th>Alvo</th><th>Qtd.</th><th>Palpite</th><th>Situação</th></tr></thead><tbody>"
        + ("".join(today_rows) or '<tr><td colspan="6" class="empty">Nenhum palpite LIVE registrado para hoje.</td></tr>')
        + "</tbody></table>"
    )

    # estrategias
    strategy_names = {
        "freq_all_v1": "Frequentes — historico completo",
        "freq_recent20_v1": "Frequentes — ultimos 20",
        "gap_v1": "Maior intervalo sem sair",
        "random_v1": "Aleatorio (controle)",
        "repeat_prev_v1": "Repete anterior + frequentes",
    }
    sr = []
    for s in D["strategies"]:
        bw = bar_w(s["rate"])
        bt_cell = f'{s["bt_rate"] * 100:.1f}%' if s["bt_rate"] is not None else "-"
        sr.append(
            "<tr>"
            f'<td><strong>{esc(strategy_names.get(s["predictor"], s["predictor"]))}</strong></td>'
            f'<td>{esc(s["target"])}</td>'
            f'<td>{esc(s["exposure"])}</td>'
            f'<td class="num">{s["n"]}</td>'
            f'<td class="num">{s["hits"]}</td>'
            f'<td class="num">{s["rate"] * 100:.1f}%</td>'
            f'<td style="width:88px"><span class="bar" style="width:{bw}px"></span></td>'
            f'<td class="num">{bt_cell}</td>'
            f'<td class="num">{s["p0"] * 100:.0f}%</td>'
            f'<td class="num">{pn(s["pv"])}</td>'
            f'<td class="num">{pn(s["pa"])}</td>'
            f'<td><span class="tag {s["tag"]}">{esc(s["reading"])}</span></td>'
            "</tr>"
        )
    strat_table = (
        "<table><thead><tr>"
        "<th>Estrategia</th><th>Alvo</th><th>Exposição</th><th>n</th><th>Acertos</th>"
        "<th>Taxa</th><th>Visual</th><th>Backtest</th><th>Chance-base média</th>"
        "<th>p</th><th>p aj.</th><th>Leitura</th>"
        "</tr></thead><tbody>"
        + ("".join(sr) or '<tr><td colspan="12" class="empty">Sem estrategias ao vivo</td></tr>')
        + "</tbody></table>"
    )

    # fontes
    fr = []
    for name, tup in D["sources"].items():
        pages, obs, dmin, dmax = tup
        single = D["audit"]["unica"].get(name, 0)
        tag = f'<span class="tag warn">{single}</span>' if single else '<span class="tag muted">-</span>'
        fr.append(
            "<tr>"
            f'<td><strong>{esc(name)}</strong></td>'
            f'<td class="num">{pages}</td>'
            f'<td class="num">{obs}</td>'
            f'<td>{esc(dmin)}</td>'
            f'<td>{esc(dmax)}</td>'
            f'<td>{tag}</td>'
            "</tr>"
        )
    src_table = (
        "<table><thead><tr>"
        "<th>Fonte</th><th>Paginas</th><th>Linhas</th>"
        "<th>De</th><th>Ate</th><th>Sozinha</th>"
        "</tr></thead><tbody>"
        + ("".join(fr) or '<tr><td colspan="6" class="empty">Sem fontes</td></tr>')
        + "</tbody></table>"
    )

    alerts = "".join(f"<li>{esc(a)}</li>" for a in D["alerts"]) or "<li>Nenhum alerta.</li>"
    questions = "".join(f"<li>{esc(q)}</li>" for q in D["questions"])
    h1_chart = chart_h1(h1["series"], h1["goal"], h1["p0"])
    draws_chart = chart_draws_per_day(D["draws_per_day"])
    heatmap = chart_heatmap(D["hourly"])

    page = f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PT-RIO ORBIT - Painel</title>
<style>{CSS}</style>
</head>
<body>
<main>
  <header>
    <h1>PT-RIO ORBIT · LIVE</h1>
    <p class="sub">Painel gerado {D["generated"].strftime("%d/%m/%Y %H:%M")} (Brasilia)
      <span class="pill">TESTE / NAO HOMOLOGADO</span></p>
    <p class="sub"><strong>Ultimo resultado completo:</strong>
      {esc((D["last_complete"][0] + " " + D["last_complete"][1]) if D["last_complete"] else "nenhum")}
      · <strong>idade:</strong>
      {((str(D["last_complete_age_min"] // 60) + "h " + str(D["last_complete_age_min"] % 60) + "min") if D["last_complete_age_min"] is not None else "indisponivel")}
      · <span class="tag {"danger" if D["last_complete_age_min"] is None or D["last_complete_age_min"] > 240 else "ok"}">
      {"DADOS ATRASADOS" if D["last_complete_age_min"] is None or D["last_complete_age_min"] > 240 else "DADOS RECENTES"}</span>
    </p>
  </header>

  <section class="kpis">
    <div class="kpi">
      <span class="kpi-label">Amostra H1</span>
      <span class="kpi-value">{h1["n"]}<span class="kpi-goal"> / {h1["goal"]}</span></span>
      <div class="progress"><div style="width:{pct:.0f}%"></div></div>
    </div>
    <div class="kpi">
      <span class="kpi-label">Acertos H1</span>
      <span class="kpi-value">{h1["hits"]}</span>
      <span class="kpi-delta">{pf(h1["hits"] / h1["n"]) if h1["n"] else "-"} taxa</span>
    </div>
    <div class="kpi">
      <span class="kpi-label">Sorteios completos</span>
      <span class="kpi-value">{D["audit"]["comp"]}</span>
      <span class="kpi-delta">{len(D["sources"])} fontes</span>
    </div>
    <div class="kpi">
      <span class="kpi-label">Divergencias</span>
      <span class="kpi-value">{D["audit"]["div"]}</span>
      <span class="kpi-delta {"danger" if D["audit"]["div"] > 10 else "warn" if D["audit"]["div"] else "ok"}">{D["audit"]["quar"]} isoladas (historico)</span>
    </div>
    <div class="kpi">
      <span class="kpi-label">Pendentes</span>
      <span class="kpi-value">{D["pending"]}</span>
      <span class="kpi-delta">palpites sem resultado</span>
    </div>
  </section>

  <section class="card">
    <h2>Palpites gerados para hoje — {D["generated"].strftime("%d/%m/%Y")}</h2>
    {today_table}
    <p class="note">A tabela inclui todos os horarios futuros do dia ja gerados, além dos palpites anteriores e resultados confirmados. FUTURO = horario ainda não sorteado; AGUARDANDO = horario passado sem resultado vinculado; RESULTADO CONFIRMADO = outcome consolidado. G1–G5 = posições individuais; TODOS = agregado do 1º ao 5º prêmio.</p>
  </section>

  <section class="card">
    <h2>H1 - progresso rumo a n={h1["goal"]}</h2>
    {h1_chart}
    <p class="note">Azul (esq): taxa acumulada. Vermelho tracejado (dir): -log10(p-valor). 
       Linha cinza tracejada = acaso ({pf(h1["p0"])}). Linha amarela = meta n={h1["goal"]}. 
       Linha vermelha fina = significancia p=0.05. Decisao formal so em n={h1["goal"]}.</p>
  </section>

  <section class="card">
    <h2>Desempenho dos palpites ao vivo (ja pontuados)</h2>
    {strat_table}
    <p class="note">p ajustado por Bonferroni (m={len(D["strategies"])} comparacoes). Estrategias com n &lt; 30 sao amostra pequena. 
       Freq. historico completo = conta os grupos em todo o historico; freq. ultimos 20 = conta apenas os 20 sorteios anteriores. Gap = maior intervalo sem aparecer; Aleatorio = controle; Repete = grupos do sorteio anterior completados pelos mais frequentes. As cinco linhas sao metodos diferentes, nao uma lista unica de palpites.</p>
  </section>

  <section class="card">
    <h2>Sorteios por dia (ultimos 30 dias)</h2>
    {draws_chart}
  </section>

  <section class="card">
    <h2>Cobertura por hora (ultimos 14 dias)</h2>
    {heatmap}
    <p class="note">Cada celula = numero de posicoes (1-5) coletadas. 
       Azul escuro = completo (5 posicoes), claro = incompleto.</p>
  </section>

  <section class="card">
    <h2>Fontes</h2>
    {src_table}
    <p class="note">"Sozinha" = sorteios que so essa fonte cobre. Sem conferencia cruzada.</p>
  </section>

  <section class="card">
    <h2>Alertas automaticos</h2>
    <ol>{alerts}</ol>
  </section>

  <section class="card">
    <h2>Perguntas para o revisor</h2>
    <ol>{questions}</ol>
  </section>

  <footer>PT-RIO ORBIT | leitura humana e revisao | nao e recomendacao de aposta</footer>
</main>
</body>
</html>"""
    return page


def integrated_navigation():
    """Hub institucional: liga os modulos gerados pela mesma execucao."""
    groups = [
        ("Painel e revisão", [
            ("Painel institucional", "Visão consolidada e indicadores do sistema.", "#"),
            ("Crítica técnica", "Revisão dos dados, hipóteses e alertas.", "critica.html"),
            ("Auditoria forense", "Originais, hashes, divergências e consistência.", "forense.html"),
            ("Resumo forense", "Resumo textual da auditoria.", "forense_resumo.txt"),
        ]),
        ("Relatórios e evidências", [
            ("PDF do sistema", "Documento consolidado com painel, crítica e forense.", "ptrio_sistema.pdf"),
            ("Relatório estatístico", "Relatório estatístico em PDF.", "relatorio.pdf"),
            ("Pacote integral", "ZIP com HTML, PDF, PNG, JSON e governança.", "ptrio_documentos.zip"),
            ("Manifesto e hashes", "Inventário de artefatos, fontes e SHA-256.", "manifesto_artefatos.json"),
        ]),
        ("Gráficos", [
            ("H1", "Evolução da hipótese principal.", "plots/h1.png"),
            ("Estratégias", "Desempenho comparado das estratégias.", "plots/strategies.png"),
            ("Cobertura", "Mapa de calor por horário.", "plots/heatmap.png"),
            ("Sorteios", "Volume de sorteios por dia.", "plots/draws.png"),
        ]),
    ]
    sections = []
    for title, items in groups:
        cards = "".join(
            f'<a class="orbit-module" href="{href}"><b>{label}</b><span>{description}</span></a>'
            for label, description, href in items
        )
        sections.append(f'<section class="orbit-module-group"><h3>{title}</h3><div class="orbit-module-grid">{cards}</div></section>')
    return (
        '<style>.orbit-hub{margin:28px 0 18px;padding:20px;border:1px solid var(--line);border-radius:16px;background:var(--surface);color:var(--fg)}.orbit-hub-head{display:flex;justify-content:space-between;gap:16px;align-items:flex-start;flex-wrap:wrap}.orbit-hub h2{margin:4px 0 6px;font-size:22px}.orbit-hub p{margin:0;color:var(--muted)}.orbit-kicker{font-size:11px;font-weight:800;letter-spacing:.12em;color:#175cd3}.orbit-hub-status{border:1px solid var(--line);border-radius:999px;padding:6px 10px;color:var(--accent);font-size:10px;font-weight:800}.orbit-module-group{margin-top:20px}.orbit-module-group h3{font-size:14px;margin:0 0 10px}.orbit-module-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}.orbit-module,.orbit-ops>div{display:flex;flex-direction:column;gap:6px;padding:13px;border:1px solid var(--line);border-radius:12px;text-decoration:none;color:var(--fg);background:var(--surface-2)}.orbit-module:hover{border-color:var(--accent);background:var(--surface)}.orbit-module span,.orbit-ops span{font-size:12px;color:var(--muted)}.orbit-ops{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px}.orbit-code{font:11px ui-monospace,monospace;color:#344054!important;overflow-wrap:anywhere}.orbit-module b,.orbit-ops b{font-size:13px}</style>'
        + '<section id="modulos-integrados" class="orbit-hub" aria-label="Módulos integrados">'
        '<div class="orbit-hub-head"><div><span class="orbit-kicker">CENTRAL INSTITUCIONAL</span>'
        '<h2>PT-RIO ORBIT · módulos integrados</h2>'
        '<p>Uma entrada oficial; cada módulo mantém sua função, seus dados e sua evidência.</p></div>'
        '<span class="orbit-hub-status">MESMA EXECUÇÃO / MESMO COMMIT</span></div>'
        + "".join(sections) +
        '<section class="orbit-module-group"><h3>Acesso e operação</h3>'
        '<div class="orbit-ops"><div><b>Termux</b><span>Menu local para abrir este painel, consultar o estado e executar tarefas autorizadas no GitHub Actions.</span></div>'
        '<div><b>Painel institucional</b><span>Esta é a interface web oficial; as telas de terminal são ferramentas auxiliares, não painéis concorrentes.</span>'
        '<span class="orbit-code">python3 orbit/tela.py</span></div>'
        '<div><b>Coleta, dados e laboratório</b><span>Camada operacional e bases SQLite consumidas em modo somente leitura pelo painel.</span>'
        '<span class="orbit-code">runtime/ · data/store/ · data/lab/</span></div></div></section>'
        '</section>'
    )


def main(raiz, saida=None):
    D = collect(raiz)
    pasta = saida or os.environ.get("PTRIO_SITE") or os.path.join(raiz, "site")
    if FORENSE is not None:
        try:
            FORENSE.gerar(raiz, pasta)
        except Exception as e:
            print(f"AVISO: auditoria forense nao gerada ({type(e).__name__}: {e})")
    # O painel institucional e a unica apresentacao web oficial.
    # Falha fechada: nunca publicar silenciosamente o renderer legado.
    import painel_inst
    page = painel_inst.render(
        D, raiz,
        chart_h1(D['h1']['series'], D['h1']['goal'], D['h1']['p0']),
        chart_draws_per_day(D['draws_per_day']),
        chart_heatmap(D['hourly']),
    )
    if not isinstance(page, str) or "<html" not in page.lower():
        raise RuntimeError("painel_inst.render nao retornou um documento HTML valido")
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"], cwd=raiz,
        text=True, capture_output=True,
    ).stdout.strip() or "sem-git"
    page = page.replace(
        "</head>",
        f'<meta name="ptrio-panel-engine" content="painel_inst">'
        f'<meta name="ptrio-source-commit" content="{esc(commit)}"></head>',
        1,
    )
    os.makedirs(pasta, exist_ok=True)
    link_forense = '<section class="card"><h2>Auditoria forense</h2><p>Verificacao dos HTMLs originais, hashes SHA-256, divergencias por posicao e consistencia dos grupos.</p><p><a href="forense.html">Abrir auditoria forense</a></p></section>' if FORENSE is not None else ""
    hub = integrated_navigation()
    if "</main>" not in page:
        raise RuntimeError("painel institucional sem ponto de montagem para a central integrada")
    page = page.replace("</main>", hub + "</main>", 1)
    page = page.replace("</body>", link_forense + "</body>")
    arq = os.path.join(pasta, "index.html")
    with open(arq, "w", encoding="utf-8") as f:
        f.write(page)
    return arq, D


if __name__ == "__main__":
    raiz = sys.argv[1] if len(sys.argv) > 1 else "."
    saida = sys.argv[2] if len(sys.argv) > 2 else None
    try:
        arq, D = main(raiz, saida)
        print(f"dashboard: {arq}")
        print(f"  H1: n={D['h1']['n']}/{D['h1']['goal']} hits={D['h1']['hits']}")
        print(f"  estrategias={len(D['strategies'])} fontes={len(D['sources'])}")
        print(f"  alertas={len(D['alerts'])}")
    except Exception as e:
        print(f"ERRO: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)
