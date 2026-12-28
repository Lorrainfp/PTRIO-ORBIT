"""PT-RIO laboratorio V1 - metas e relatorio HTML. TESTE / NAO HOMOLOGADO."""
from __future__ import annotations

import html as _h
import json
import time
from datetime import date

from ptrio_lab_core import (DEFAULT_K, MIN_HIST, MAX_STALE_DAYS, NTESTS, PREDICTORS, chance, fmt_picks, load_draws, mde, groups_of)


def goals(rows, n_draws, last_date, today):
    g = []
    if last_date:
        lag = (today - date.fromisoformat(last_date)).days
        if lag > MAX_STALE_DAYS:
            g.append(f"Atualizar dados: ultimo sorteio {last_date} (defasagem de {lag} dias). Sem isso nao ha palpite valido.")
    g.append(f"Aumentar a amostra: hoje {n_draws} apurações com dados válidos; meta operacional 1000 (com 1000 apurações o laboratorio "
             f"detecta vantagem de ~{100 * mde(1000, chance('G1', DEFAULT_K)):.1f} pontos percentuais no alvo G1).")
    live = [r for r in rows if r["mode"] == "LIVE"]
    nmin = min((r["n"] for r in live), default=0)
    g.append(f"Acumular previsoes ao vivo pontuadas: meta 300 por estrategia/alvo (hoje o minimo e {nmin}).")
    cand = [r for r in rows if r["mode"] == "BACKTEST" and r["p"] < 0.05]
    for r in sorted(cand, key=lambda r: r["p"])[:3]:
        g.append(f"Verificar candidato {r['predictor']}/{r['target']}: backtest {100*r['rate']:.1f}% contra acaso "
                 f"{100*r['chance']:.1f}% (p={r['p']:.3f}, sem correcao). Confirmar com >=100 previsoes ao vivo.")
    if not any(r["verdict"].startswith("ACIMA") for r in rows):
        g.append("Manter a estrategia aleatoria como controle: so vale confiar em um metodo que a supere ao vivo, "
                 f"com p < {0.05 / NTESTS:.4f}.")
    return g


def _svg(series, target, baseline=None):
    colors = ["#888", "#1f77b4", "#2ca02c", "#d62728", "#9467bd"]
    names = list(PREDICTORS)
    W, H, pad = 330, 130, 24
    cur = {}
    for pname in names:
        s = series.get((target, pname), [])
        run, c = 0, []
        for i, x in enumerate(s, 1):
            run += x
            c.append(run / i)
        cur[pname] = c
    nmax = max((len(c) for c in cur.values()), default=0)
    if nmax < 2:
        return "<p>Poucos dados para o grafico.</p>"
    p0 = chance(target, DEFAULT_K) if baseline is None else baseline
    ymax = min(1.0, max(p0 * 1.8, max((max(c) for c in cur.values() if c), default=0) * 1.05))
    X = lambda i: pad + (W - pad - 4) * i / (nmax - 1)
    Y = lambda v: H - pad - (H - 2 * pad) * v / ymax
    base_label = "chance-base média" if target == "TODOS" else "acaso"
    parts = [f'<line x1="{pad}" y1="{Y(p0):.1f}" x2="{W-4}" y2="{Y(p0):.1f}" stroke="#000" stroke-dasharray="4 3"/>',
             f'<text x="{pad+2}" y="{Y(p0)-3:.1f}" font-size="9">{base_label} {100*p0:.1f}%</text>']
    leg = []
    for j, pname in enumerate(names):
        c = cur[pname]
        if len(c) < 2:
            continue
        pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(c))
        parts.append(f'<polyline fill="none" stroke="{colors[j]}" stroke-width="1.5" points="{pts}"/>')
        leg.append(f'<span style="color:{colors[j]}">&#9632; {_h.escape(pname)}</span>')
    return (f'<svg viewBox="0 0 {W} {H}" width="100%" style="max-width:420px;background:#fff;border:1px solid #ccc">'
            + "".join(parts) + "</svg><div style='font-size:11px'>" + " &middot; ".join(leg) + "</div>")


def report_html(lab, store_db, today=None):
    today = today or date.today()
    draws, skipped = load_draws(store_db)
    rows, ver = lab.summary(), lab.verify()
    E = _h.escape
    last = draws[-1][0] if draws else None
    first = draws[0][0] if draws else "-"

    def table(head, body):
        return ("<div class='sc'><table><tr>" + "".join(f"<th>{E(h)}</th>" for h in head) + "</tr>"
                + "".join("<tr>" + "".join(f"<td>{E(str(c))}</td>" for c in r) + "</tr>" for r in body) + "</table></div>")

    def ev(mode):
        body = []
        for r in rows:
            if r["mode"] != mode:
                continue
            cls = "g" if r["verdict"].startswith("ACIMA") else ("y" if r["verdict"].startswith(("cand", "sinal")) else "")
            body.append(f"<tr class='{cls}'><td>{E(r['target'])}</td><td>{E(r['predictor'])}</td><td>{r['n']}</td>"
                        f"<td>{r['hits']}</td><td>{100*r['rate']:.1f}%</td><td>{100*r['chance']:.1f}%</td>"
                        f"<td>{100*r['lo']:.1f}-{100*r['hi']:.1f}%</td><td>{r['p']:.3f}</td><td>{E(r['verdict'])}</td></tr>")
        if not body:
            return "<p>Ainda sem dados.</p>"
        return ("<div class='sc'><table><tr><th>alvo</th><th>estrategia</th><th>n</th><th>acertos</th><th>taxa</th>"
                "<th>acaso</th><th>IC95%</th><th>p</th><th>veredito</th></tr>" + "".join(body) + "</table></div>")

    live = [[r["draw_date"] + " " + r["draw_slot"], r["target"], r["predictor"], fmt_picks(json.loads(r["picks"])),
             "aguardando" if r["hit"] is None else ("ACERTOU" if r["hit"] else "errou")] for r in lab.live_rows()]
    mde_txt = ""
    g1_eval_n = sum(1 for draw in draws[MIN_HIST:] if groups_of(draw, "G1"))
    if g1_eval_n:
        mde_txt = (f"Com {g1_eval_n} resultados G1 válidos avaliados após o período mínimo de histórico, "
                   f"so seria possivel detectar vantagem de pelo menos "
                   f"~{100 * mde(g1_eval_n, chance('G1', DEFAULT_K)):.0f} pontos percentuais no alvo G1.")
    baseline = {r["target"]: r["chance"] for r in rows
                if r["mode"] == "BACKTEST" and r["k"] == DEFAULT_K}
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>PT-RIO laboratorio</title><style>
body{{font:14px/1.4 sans-serif;margin:0;padding:12px;background:#fafafa;color:#222}}h1{{font-size:18px;margin:0 0 4px}}
h2{{font-size:15px;margin:18px 0 6px}}.ban{{background:#fff3cd;border:1px solid #e0c36a;padding:8px;border-radius:6px;margin:8px 0}}
.sc{{overflow-x:auto}}table{{border-collapse:collapse;min-width:100%}}th,td{{border:1px solid #ccc;padding:4px 6px;
text-align:center;white-space:nowrap;font-size:12px}}th{{background:#eee}}tr.g td{{background:#c8f0c8}}tr.y td{{background:#fff3b0}}
</style></head><body><h1>PT-RIO &mdash; laborat&oacute;rio de previs&otilde;es (V1)</h1>
<div class="ban"><b>TESTE &middot; N&Atilde;O HOMOLOGADO.</b> O laborat&oacute;rio mede se alguma estrat&eacute;gia supera o
<b>acaso</b>; n&atilde;o garante acerto. Sorteios aleat&oacute;rios n&atilde;o ficam mais previs&iacute;veis com o tempo: a taxa
tende ao acaso, a menos que exista sinal real &mdash; e este painel existe para mostrar isso com n&uacute;meros.
Gerado em {E(time.strftime('%Y-%m-%d %H:%M:%S'))}.</div>
<h2>Dados</h2><p>{len(draws)} apurações com ao menos uma posição válida ({E(first)} a {E(str(last))}); {skipped} apurações parciais ou sem posição válida. Posições válidas de apurações parciais continuam no cálculo.
{E(mde_txt)}</p>
<h2>Evid&ecirc;ncia ao vivo (previs&otilde;es registradas antes do sorteio)</h2>{ev('LIVE')}
<h2>Evid&ecirc;ncia em backtest (hist&oacute;rico, sem olhar o futuro)</h2>{ev('BACKTEST')}
<h2>Taxa acumulada &mdash; backtest, alvo G1</h2>{_svg(lab.series(), 'G1', baseline.get('G1'))}
<h2>Taxa acumulada &mdash; backtest, alvo TODOS</h2>{_svg(lab.series(), 'TODOS', baseline.get('TODOS'))}
<h2>Previs&otilde;es ao vivo recentes</h2>{table(['alvo do sorteio', 'tipo', 'estrategia', 'grupos', 'resultado'], live) if live else '<p>Nenhuma ainda.</p>'}
<h2>Metas atuais</h2><ul>{''.join(f'<li>{E(x)}</li>' for x in goals(rows, len(draws), last, today))}</ul>
<h2>Di&aacute;rio do laborat&oacute;rio</h2>{table(['quando', 'o que', 'resumo'], lab.journal()) if lab.journal() else '<p>Vazio.</p>'}
<h2>Integridade do livro-raz&atilde;o</h2><p>{'OK' if ver['ok'] else E('; '.join(ver['problems']))}</p>
</body></html>"""
