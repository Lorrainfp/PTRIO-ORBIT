#!/usr/bin/env python3
"""PT-RIO ORBIT - painel v2 e resumo de palpites. SOMENTE LEITURA.
Uso: painel2.py LAB_DB STORE_DB SAIDA_HTML PREFIXO_TEXTO
Gera SAIDA_HTML e PREFIXO_TEXTO_01.txt, _02.txt... (blocos de ate ~3400 caracteres)."""
import html, json, math, os, sqlite3, sys
from datetime import datetime

sys.dont_write_bytecode = True
E = html.escape
BICHOS = ("Avestruz Águia Burro Borboleta Cachorro Cabra Carneiro Camelo Cobra Coelho Cavalo "
          "Elefante Galo Gato Jacaré Leão Macaco Porco Pavão Peru Touro Tigre Urso Veado Vaca").split()
NOMES = {"random_v1": "Aleatório (controle)", "freq_all_v1": "Frequência geral",
         "freq_recent20_v1": "Frequência recente", "gap_v1": "Mais atrasados",
         "repeat_prev_v1": "Repete o anterior"}
ALVO = {"G1": "1º prêmio", "G5": "Qualquer dos 5 prêmios"}
DIAS = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]


def bicho(g):
    return f"{int(g):02d}-{BICHOS[int(g) - 1]}"


def chance(alvo, k):
    p = k / 25
    return p if alvo == "G1" else 1 - (1 - p) ** 5


def jl(x):
    try:
        return json.loads(x)
    except (TypeError, ValueError):
        return []


def grupos(x):
    """Lista de grupos (1 a 25) a partir de um JSON; ignora lixo."""
    out = []
    for g in jl(x) if isinstance(jl(x), list) else []:
        try:
            g = int(g)
        except (TypeError, ValueError):
            continue
        if 1 <= g <= 25:
            out.append(g)
    return out


def nome(p):
    return NOMES.get(p, p)


def vir(t):
    return str(t).replace(".", ",")


def preds_de(d):
    achados = {x[1] for x in d["perf"]} | {x[0] for x in d["pend"]} | {x[2] for x in d["conf"]}
    return [p for p in NOMES if p in achados] + sorted(p for p in achados if p not in NOMES)


def _termo(k, n, p0):
    return math.exp(math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
                    + k * math.log(p0) + (n - k) * math.log(1 - p0))


def cauda(h, n, p0, acima=True):
    """P(X >= h) se acima, senao P(X <= h), para X binomial(n, p0)."""
    if n <= 0:
        return 1.0
    ks = range(h, n + 1) if acima else range(0, h + 1)
    return min(1.0, sum(_termo(k, n, p0) for k in ks))


def veredito(h, n, p0):
    if n < 30:
        return "amostra pequena", "mid"
    if cauda(h, n, p0, True) < 0.005:
        return "acima do acaso (a confirmar)", "good"
    if cauda(h, n, p0, False) < 0.005:
        return "abaixo do acaso", "bad"
    return "dentro do acaso", "mid"


def dia_curto(d):
    try:
        x = datetime.strptime(d, "%Y-%m-%d")
        return f"{DIAS[x.weekday()]} {x:%d/%m}"
    except ValueError:
        return d


def conectar(caminho):
    return sqlite3.connect(f"file:{caminho}?mode=ro", uri=True)


def carregar(lab_db, store_db):
    L = conectar(lab_db)
    S = conectar(store_db)
    d = {}
    d["perf"] = L.execute("SELECT p.mode,p.predictor,p.target,MAX(p.k),COUNT(*),SUM(o.hit) FROM preds p "
                          "JOIN outcomes o ON o.pred_id=p.id GROUP BY 1,2,3").fetchall()
    d["pend"] = L.execute("SELECT p.predictor,p.target,p.draw_date,p.draw_slot,p.picks FROM preds p "
                          "LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' AND o.pred_id IS NULL "
                          "ORDER BY p.draw_date,p.draw_slot").fetchall()
    d["conf"] = L.execute("SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.picks,o.actual,o.hit "
                          "FROM preds p JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' "
                          "ORDER BY p.draw_date DESC,p.draw_slot DESC").fetchall()
    d["livro"] = L.execute("SELECT COUNT(*) FROM lab_log").fetchone()[0]
    d["npreds"] = L.execute("SELECT COUNT(*) FROM preds").fetchone()[0]
    obs = S.execute("SELECT draw_date,draw_time,position,milhar,grupo FROM observations "
                    "GROUP BY draw_date,draw_time,position ORDER BY draw_date DESC,draw_time DESC,position").fetchall()
    sorteios = {}
    for dt, hr, pos, mil, gr in obs:
        sorteios.setdefault((dt, hr), {})[int(pos)] = (str(mil), int(gr))
    d["sorteios"] = [(k, v) for k, v in sorteios.items() if 1 in v]  # mais recentes primeiro
    L.close()
    S.close()
    return d


def votos(pend, alvo, dia, slot):
    """Quantas estrategias (sem o controle aleatorio) escolheram cada grupo."""
    c = {}
    for pred, tg, dt, sl, picks in pend:
        if tg == alvo and dt == dia and sl == slot and pred != "random_v1":
            for g in grupos(picks):
                c[g] = c.get(g, 0) + 1
    return sorted(c.items(), key=lambda x: (-x[1], x[0]))


def proximos(d, agora):
    hoje, hora = agora.strftime("%Y-%m-%d"), agora.strftime("%H:%M")
    slots = sorted({(x[2], x[3]) for x in d["pend"] if (x[2], x[3]) > (hoje, hora)})
    return slots[:8]


def por_slot_conferido(d):
    r = {}
    for dt, sl, pred, tg, picks, actual, hit in d["conf"]:
        if tg not in ("G1", "G5"):
            continue
        s = r.setdefault((dt, sl), {"G1": [], "G5": [], "act": {}})
        s[tg].append((pred, hit or 0))
        s["act"][tg] = grupos(actual)
    return r


def evolucao(d, alvo):
    por = {}
    for dt, sl, pred, tg, picks, actual, hit in d["conf"]:
        if tg == alvo and pred != "random_v1":
            a = por.setdefault(dt, [0, 0])
            a[0] += hit or 0
            a[1] += 1
    h = n = 0
    pts = []
    for dt in sorted(por):
        h += por[dt][0]
        n += por[dt][1]
        pts.append((dt, 100 * h / n))
    return pts


def svg_linha(pts, ref, cor):
    if len(pts) < 2:
        return "<p class='nota'>Ainda poucos dias de dados ao vivo para traçar a evolução.</p>"
    W, H, m = 560, 150, 28
    ys = [p[1] for p in pts] + [ref]
    lo, hi = max(0, min(ys) - 5), min(100, max(ys) + 5)
    def X(i): return m + i * (W - 2 * m) / (len(pts) - 1)
    def Y(v): return H - m - (v - lo) / ((hi - lo) or 1) * (H - 2 * m)
    linha = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(pts))
    return (f"<svg viewBox='0 0 {W} {H}' role='img' aria-label='evolução da taxa de acerto'>"
            f"<line x1='{m}' x2='{W-m}' y1='{Y(ref):.1f}' y2='{Y(ref):.1f}' class='ref'/>"
            f"<text x='{W-m}' y='{Y(ref)-5:.1f}' text-anchor='end' class='lbl'>acaso {ref:.0f}%</text>"
            f"<polyline points='{linha}' fill='none' stroke='{cor}' stroke-width='2.5' stroke-linejoin='round'/>"
            f"<text x='{m}' y='{H-6}' class='lbl'>{E(dia_curto(pts[0][0]))}</text>"
            f"<text x='{W-m}' y='{H-6}' text-anchor='end' class='lbl'>{E(dia_curto(pts[-1][0]))}</text>"
            f"<text x='{W-m}' y='{Y(pts[-1][1])-8:.1f}' text-anchor='end' class='lbl'><tspan font-weight='700'>{pts[-1][1]:.0f}%</tspan></text></svg>")


def chip(g, extra=""):
    return f"<span class='chip'><b>{int(g):02d}</b>{E(BICHOS[int(g)-1])}{extra}</span>"


def secao_proximos(d, agora):
    sl = proximos(d, agora)
    if not sl:
        return "<p class='nota'>Nenhum palpite aberto no momento. Eles são registrados a cada rodada da rotina.</p>"
    out = []
    for i, (dt, hr) in enumerate(sl):
        cart = [f"<article class='card{' dest' if i == 0 else ''}'><header><h3>{E(dia_curto(dt))} · {E(hr)}"
                f"{'<em>próximo</em>' if i == 0 else ''}</h3></header>"]
        for alvo in ("G1", "G5"):
            v = votos(d["pend"], alvo, dt, hr)
            top = v[:3]
            chips = "".join(chip(g, f"<i>{n}</i>") for g, n in top) or "<span class='nota'>sem dados</span>"
            cart.append(f"<div class='linha'><span class='rot'>{E(ALVO[alvo])}</span><div class='chips'>{chips}</div></div>")
        det = []
        for pred in preds_de(d):
            cols = []
            for alvo in ("G1", "G5"):
                for p, tg, d2, s2, picks in d["pend"]:
                    if p == pred and tg == alvo and d2 == dt and s2 == hr:
                        cols.append(f"{alvo}: " + " ".join(f"{g:02d}" for g in grupos(picks)))
            if cols:
                det.append(f"<tr><td>{E(nome(pred))}</td><td>{E(' · '.join(cols))}</td></tr>")
        cart.append("<details><summary>Ver por estratégia</summary><table class='mini'>" + "".join(det) + "</table></details></article>")
        out.append("".join(cart))
    return "<div class='grade'>" + "".join(out) + "</div>"


def secao_placar(d):
    linhas = []
    base = {(m, p, t): (k, n, h or 0) for m, p, t, k, n, h in d["perf"]}
    for alvo in ("G1", "G5"):
        for pred in preds_de(d):
            cel = []
            for modo in ("BACKTEST", "LIVE"):
                k, n, h = base.get((modo, pred, alvo), (3, 0, 0))
                p0 = chance(alvo, k)
                txt = f"{vir(f'{100*h/n:.1f}')}% <small>({h}/{n})</small>" if n else "<small>sem dados</small>"
                cel.append((txt, k, n, h, p0))
            k, n, h, p0 = cel[1][1], cel[1][2], cel[1][3], cel[1][4]
            ver, cls = veredito(h, n, p0) if n else ("aguardando sorteios", "mid")
            barra = ""
            if n:
                barra = (f"<div class='barra'><i style='width:{min(100,100*h/n):.0f}%'></i>"
                         f"<u style='left:{100*p0:.0f}%'></u></div>")
            linhas.append(f"<tr><td>{E(ALVO[alvo])}</td><td>{E(nome(pred))}</td><td>{cel[0][0]}</td>"
                          f"<td>{cel[1][0]}{barra}</td><td>{vir(f'{100*p0:.1f}')}%</td><td class='{cls}'>{E(ver)}</td></tr>")
    return ("<div class='rolar'><table><thead><tr><th>Alvo</th><th>Estratégia</th><th>Teste histórico</th>"
            "<th>Ao vivo</th><th>Acaso</th><th>Leitura</th></tr></thead><tbody>" + "".join(linhas) +
            "</tbody></table></div><p class='nota'>A linha vertical na barra marca o que o acaso daria sozinho. "
            "Só consideramos sinal real quando a diferença passa de p&lt;0,005 com pelo menos 30 conferências.</p>")


def h1_dados(d):
    for m, p, t, k, n, h in d["perf"]:
        if m == "LIVE" and p == "gap_v1" and t == "G1":
            return n, h or 0, k
    return 0, 0, 3


def secao_h1(d):
    n, h, k = h1_dados(d)
    p0 = chance("G1", k)
    pct = min(100, 100 * n / 250)
    taxa = f"{100*h/n:.1f}%" if n else "-"
    return (f"<p><b>Estratégia:</b> {E(nome('gap_v1'))} · <b>alvo:</b> {E(ALVO['G1'])} · <b>{k} grupos por palpite</b></p>"
            f"<div class='prog'><i style='width:{pct:.0f}%'></i></div>"
            f"<p><b>{n} de 250</b> conferências ({pct:.0f}%) · acertos: <b>{h}</b> ({vir(taxa)}) · acaso: {vir(f'{100*p0:.1f}')}% · "
            f"p (acima do acaso) = {vir(f'{cauda(h, n, p0, True):.3f}')}</p>"
            "<p class='nota'>A decisão só é tomada quando chegar a 250 conferências. Antes disso, qualquer taxa é ruído.</p>")


def secao_historico(d):
    s = por_slot_conferido(d)
    if not s:
        return "<p class='nota'>Ainda não há palpites ao vivo conferidos.</p>"
    lin = []
    for (dt, hr) in sorted(s, reverse=True)[:25]:
        x = s[(dt, hr)]
        g1 = x["act"].get("G1", [])
        saiu = " ".join(bicho(g) for g in g1) or "-"
        a1 = sum(h for _, h in x["G1"])
        a5 = sum(h for _, h in x["G5"])
        lin.append(f"<tr><td>{E(dia_curto(dt))} {E(hr)}</td><td>{E(saiu)}</td>"
                   f"<td class='{'good' if a1 else 'mid'}'>{a1}/{len(x['G1'])}</td>"
                   f"<td class='{'good' if a5 else 'mid'}'>{a5}/{len(x['G5'])}</td></tr>")
    return ("<div class='rolar'><table><thead><tr><th>Sorteio</th><th>Deu no 1º prêmio</th><th>Acertos G1</th>"
            "<th>Acertos G5</th></tr></thead><tbody>" + "".join(lin) + "</tbody></table></div>")


def secao_sorteios(d):
    if not d["sorteios"]:
        return "<p class='nota'>Sem sorteios na base.</p>"
    lin = []
    for (dt, hr), v in d["sorteios"][:12]:
        m1, g1 = v[1]
        outros = " ".join(v[p][0] for p in (2, 3, 4, 5) if p in v)
        lin.append(f"<tr><td>{E(dia_curto(dt))} {E(hr)}</td><td><b>{E(m1)}</b></td><td>{E(bicho(g1))}</td>"
                   f"<td class='peq'>{E(outros)}</td></tr>")
    return ("<div class='rolar'><table><thead><tr><th>Sorteio</th><th>1º prêmio</th><th>Bicho</th>"
            "<th>2º ao 5º</th></tr></thead><tbody>" + "".join(lin) + "</tbody></table></div>")


def secao_frequencia(d):
    ult = [v[1][1] for _, v in d["sorteios"][:90]]
    if len(ult) < 10:
        return "<p class='nota'>Poucos sorteios na base para estimar frequências.</p>"
    cont = [0] * 26
    atraso = {}
    for i, g in enumerate(ult):  # i = 0 e o mais recente
        cont[g] += 1
        atraso.setdefault(g, i)
    mx = max(cont[1:]) or 1
    esp = len(ult) / 25
    barras = []
    for g in range(1, 26):
        h = 100 * cont[g] / mx
        barras.append(f"<div class='col' title='{E(bicho(g))}: {cont[g]}'><i style='height:{h:.0f}%'></i>"
                      f"<span>{g:02d}</span></div>")
    quentes = sorted(range(1, 26), key=lambda g: (-cont[g], g))[:3]
    frios = sorted(range(1, 26), key=lambda g: (-atraso.get(g, len(ult) + 1), g))[:3]
    return (f"<p class='nota'>Grupo do 1º prêmio nos últimos {len(ult)} sorteios. "
            f"Esperado pelo acaso: cerca de {esp:.1f} por grupo.</p><div class='freq'>{''.join(barras)}</div>"
            f"<div class='duas'><div><h4>Mais frequentes</h4><div class='chips'>"
            + "".join(chip(g, f"<i>{cont[g]}x</i>") for g in quentes) +
            "</div></div><div><h4>Mais atrasados</h4><div class='chips'>"
            + "".join(chip(g, f"<i>{atraso.get(g, len(ult))} sort.</i>") for g in frios) + "</div></div></div>")


CSS = """
:root{--bg:#f4f5f8;--card:#fff;--tx:#161a23;--mu:#5d6678;--ln:#e3e6ee;--ac:#4f46e5;--ac2:#0ea5a4;--ok:#0f9d58;--ruim:#d93025;--chip:#eef0ff}
@media(prefers-color-scheme:dark){:root{--bg:#0e1117;--card:#171b24;--tx:#e8ebf3;--mu:#9aa3b5;--ln:#262c3a;--ac:#8b86ff;--ac2:#3ad1cf;--ok:#3ddc84;--ruim:#ff6b5e;--chip:#222744}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.5 system-ui,-apple-system,'Segoe UI',Roboto,sans-serif}
.topo{background:linear-gradient(135deg,var(--ac),var(--ac2));color:#fff;padding:28px 18px 56px}
.topo .w,main{max-width:900px;margin:0 auto}.topo h1{margin:0;font-size:1.7rem;letter-spacing:-.02em}
.topo p{margin:.3rem 0 0;opacity:.92}.sel{display:inline-block;margin-top:12px;padding:3px 10px;border-radius:99px;background:rgba(255,255,255,.2);font-size:.8rem}
main{padding:0 14px 40px;margin-top:-34px}nav{display:flex;gap:8px;overflow-x:auto;padding:4px 0 14px}
nav a{white-space:nowrap;background:var(--card);color:var(--tx);text-decoration:none;border:1px solid var(--ln);padding:6px 14px;border-radius:99px;font-size:.88rem}
section{background:var(--card);border:1px solid var(--ln);border-radius:16px;padding:18px;margin:0 0 16px;box-shadow:0 1px 2px rgba(0,0,0,.04)}
h2{margin:0 0 12px;font-size:1.15rem}h3{margin:0;font-size:1rem}h4{margin:.6rem 0 .4rem;font-size:.85rem;color:var(--mu);font-weight:600}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:10px}.kpi{background:var(--bg);border-radius:12px;padding:12px}
.kpi b{display:block;font-size:1.4rem}.kpi span{color:var(--mu);font-size:.8rem}
.grade{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px}
.card{border:1px solid var(--ln);border-radius:14px;padding:14px}.card header{margin-bottom:8px}.card.dest{border-color:var(--ac);box-shadow:0 0 0 3px var(--chip)}
.card em{font-style:normal;font-size:.7rem;background:var(--ac);color:#fff;border-radius:99px;padding:1px 8px;margin-left:8px;vertical-align:middle}
.prog{height:12px;background:var(--ln);border-radius:99px;overflow:hidden;margin:8px 0}.prog i{display:block;height:100%;background:linear-gradient(90deg,var(--ac),var(--ac2))}
.linha{margin:8px 0}.rot{display:block;color:var(--mu);font-size:.78rem;margin-bottom:4px}
.chips{display:flex;flex-wrap:wrap;gap:6px}.chip{display:inline-flex;align-items:center;gap:6px;background:var(--chip);border-radius:99px;padding:3px 10px 3px 4px;font-size:.88rem}
.chip b{background:var(--ac);color:#fff;border-radius:99px;min-width:26px;text-align:center;font-size:.8rem;padding:1px 5px}
.chip i{font-style:normal;color:var(--mu);font-size:.75rem}
details{margin-top:8px;font-size:.88rem}summary{cursor:pointer;color:var(--ac)}
.rolar{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.88rem}
th{text-align:left;color:var(--mu);font-weight:600;font-size:.76rem;padding:6px 8px;border-bottom:1px solid var(--ln)}
td{padding:8px;border-bottom:1px solid var(--ln);vertical-align:top}.mini td{padding:4px 6px}.peq{font-size:.78rem;color:var(--mu)}
small{color:var(--mu)}.good{color:var(--ok);font-weight:600}.bad{color:var(--ruim);font-weight:600}.mid{color:var(--mu)}
.barra{position:relative;height:6px;background:var(--ln);border-radius:9px;margin-top:5px;min-width:90px}
.barra i{position:absolute;left:0;top:0;bottom:0;background:var(--ac);border-radius:9px}.barra u{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--ruim)}
.nota{color:var(--mu);font-size:.84rem;margin:8px 0 0}svg{width:100%;height:auto}.ref{stroke:var(--ruim);stroke-dasharray:4 4}.lbl{fill:var(--mu);font-size:11px}
.freq{display:grid;grid-template-columns:repeat(25,1fr);gap:3px;height:120px;align-items:end;margin:10px 0}
.col{height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center}.col i{width:100%;background:var(--ac);border-radius:3px 3px 0 0;min-height:2px}
.col span{font-size:.6rem;color:var(--mu);margin-top:2px}.duas{display:grid;grid-template-columns:1fr 1fr;gap:12px}
footer{color:var(--mu);font-size:.78rem;text-align:center;padding:6px 14px 30px;max-width:900px;margin:0 auto}
@media(max-width:560px){.duas{grid-template-columns:1fr}.topo h1{font-size:1.4rem}}
"""


def montar_html(d, agora):
    perf_live = [x for x in d["perf"] if x[0] == "LIVE"]
    n_live = sum(x[4] for x in perf_live if x[2] == "G1")
    ult = d["sorteios"][0] if d["sorteios"] else None
    frescor = f"Último sorteio na base: {dia_curto(ult[0][0])} {ult[0][1]}" if ult else "Sem sorteios na base"
    hoje = agora.strftime("%Y-%m-%d")
    hoje_conf = len({k for k in por_slot_conferido(d) if k[0] == hoje})
    kpis = (f"<div class='kpis'><div class='kpi'><b>{len(proximos(d, agora))}</b><span>sorteios com palpite aberto</span></div>"
            f"<div class='kpi'><b>{n_live}</b><span>palpites ao vivo conferidos (G1)</span></div>"
            f"<div class='kpi'><b>{hoje_conf}</b><span>sorteios conferidos hoje</span></div>"
            f"<div class='kpi'><b>{d['npreds']}</b><span>palpites no livro-razão</span></div>"
            f"<div class='kpi'><b>{d['livro']}</b><span>registros encadeados</span></div></div>")
    ev = ""
    for alvo, cor in (("G1", "#4f46e5"), ("G5", "#0ea5a4")):
        ev += f"<h4>{E(ALVO[alvo])}: taxa de acerto acumulada (estratégias reais)</h4>" + svg_linha(evolucao(d, alvo), 100 * chance(alvo, 3), cor)
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>PT-RIO ORBIT · Painel</title><style>{CSS}</style></head><body>
<div class="topo"><div class="w"><h1>PT-RIO ORBIT</h1><p>Painel do laboratório · atualizado {agora:%d/%m/%Y %H:%M}</p>
<span class="sel">TESTE · NÃO HOMOLOGADO</span> <span class="sel">{E(frescor)}</span></div></div>
<main><nav><a href="#prox">Próximos palpites</a><a href="#h1">Teste H1</a><a href="#placar">Placar</a><a href="#evol">Evolução</a><a href="#hist">Histórico</a><a href="#sort">Sorteios</a><a href="#freq">Frequência</a></nav>
<section>{kpis}</section>
<section id="prox"><h2>Próximos palpites</h2>{secao_proximos(d, agora)}
<p class="nota">Os números ao lado de cada bicho mostram em quantas das 4 estratégias reais ele apareceu. Concordância entre estratégias não é garantia de acerto.</p></section>
<section id="h1"><h2>Teste principal (H1)</h2>{secao_h1(d)}</section>
<section id="placar"><h2>Placar: estratégias contra o acaso</h2>{secao_placar(d)}</section>
<section id="evol"><h2>Evolução ao longo do tempo</h2>{ev}</section>
<section id="hist"><h2>Palpites já conferidos</h2>{secao_historico(d)}</section>
<section id="sort"><h2>Últimos sorteios</h2>{secao_sorteios(d)}</section>
<section id="freq"><h2>Frequência dos grupos</h2>{secao_frequencia(d)}</section></main>
<footer>Sorteios são independentes entre si. Este laboratório mede, com registro imutável, se alguma estratégia supera o acaso. Todo palpite é gravado antes do sorteio.</footer></body></html>"""


def blocos_texto(d, agora):
    """Resumo Telegram em blocos curtos, hierarquia visual e leitura mobile."""
    hoje = agora.strftime("%Y-%m-%d")
    n1, h1, k1 = h1_dados(d)
    p0 = chance("G1", k1)
    pct = min(100, 100 * n1 / 250)
    ph1 = cauda(h1, n1, p0)
    pendentes = len(d["pend"])
    slots = proximos(d, agora)

    cab = (
        "🛰️ PT-RIO ORBIT\n"
        "PAINEL EXECUTIVO · LABORATÓRIO\n"
        f"📅 {dia_curto(hoje)} · atualização {agora:%H:%M}\n"
        "⚠️ AMBIENTE DE TESTE · NÃO HOMOLOGADO"
    )
    bl = [cab]

    # 1. Estado geral e hipótese pré-registrada
    estado = [
        "📊 INDICADORES PRINCIPAIS",
        f"• Palpites LIVE aguardando resultado: {pendentes}",
        f"• Próximos sorteios com palpite: {len(slots)}",
        f"• Livro-razão: {d['npreds']} palpites registrados",
        f"• Registros encadeados: {d['livro']}",
        "",
        "🧪 HIPÓTESE H1 · gap_v1 / G1 / k=3",
        f"• Amostra pontuada: {n1}/250 ({pct:.1f}%)",
        f"• Acertos: {h1} · taxa observada: {100*h1/n1:.1f}%" if n1 else "• Acertos: 0 · taxa observada: ainda sem amostra",
        f"• Referência aleatória: {100*p0:.1f}%",
        f"• p-valor unilateral: {vir(f'{ph1:.3f}')}",
        f"• Faltam {max(0,250-n1)} conferências para a análise planejada.",
        "⛔ Sem conclusão antes de n=250."
    ]
    bl.append("\n".join(estado))

    # 2. Palpites futuros por sorteio, com consenso separado das estratégias
    for dt, hr in slots:
        linhas = [f"🎯 PRÓXIMO SORTEIO · {dia_curto(dt)} às {hr}"]
        for alvo in ("G1", "G5"):
            v = votos(d["pend"], alvo, dt, hr)[:3]
            linhas.append(f"Consenso {alvo}: " + (" · ".join(f"{bicho(g)} ×{n}" for g,n in v) if v else "sem votos"))
        linhas.append("PALPITES POR ESTRATÉGIA")
        for pred in preds_de(d):
            cols = []
            for p, tg, d2, s2, picks in d["pend"]:
                if p == pred and d2 == dt and s2 == hr:
                    gs = "-".join(f"{g:02d}" for g in grupos(picks))
                    cols.append(f"{tg}: {gs}")
            if cols:
                linhas.append(f"• {nome(pred)} — " + " | ".join(cols))
        linhas.append("ℹ️ Consenso mede concordância interna; não representa probabilidade maior de acerto.")
        bl.append("\n".join(linhas))

    # 3. Conferidos no dia
    conf = por_slot_conferido(d)
    do_dia = sorted(k for k in conf if k[0] == hoje)
    if do_dia:
        linhas = ["✅ RESULTADOS CONFERIDOS HOJE"]
        for dt, hr in do_dia:
            x = conf[(dt, hr)]
            saiu = " · ".join(bicho(g) for g in x["act"].get("G1", [])) or "resultado indisponível"
            linhas.append(
                f"• {hr} — 1º: {saiu}\n"
                f"  G1: {sum(h for _,h in x['G1'])}/{len(x['G1'])} · "
                f"G5: {sum(h for _,h in x['G5'])}/{len(x['G5'])}"
            )
        bl.append("\n".join(linhas))

    # 4. Desempenho sem declarar vencedor prematuramente
    live = {(p,t):(n,h or 0,k) for m,p,t,k,n,h in d["perf"] if m == "LIVE"}
    linhas = ["📈 DESEMPENHO LIVE · contra a referência aleatória"]
    if live:
        for alvo in ("G1", "G5"):
            vals = [(nome(p),v) for (p,t),v in live.items() if t == alvo and p != "random_v1" and v[0]]
            if vals:
                linhas.append(f"{alvo} · acaso {100*chance(alvo, vals[0][1][2]):.1f}%")
                for nm,(n,h,k) in sorted(vals,key=lambda x:(-x[1][0],x[0])):
                    linhas.append(f"• {nm}: {100*h/n:.1f}% ({h}/{n}) · n={n}")
    else:
        linhas.append("Ainda não há palpites LIVE conferidos.")
    bl.append("\n".join(linhas))

    # 5. Saúde operacional e avisos
    alertas = []
    if d["pending"]:
        alertas.append(f"{d['pending']} palpites LIVE sem resultado")
    if d.get("alerts"):
        alertas.extend(d["alerts"][:8])
    saude = ["🛠️ OPERAÇÃO E QUALIDADE DOS DADOS"]
    saude.append(f"• Sorteios completos registrados: {len(d['sorteios'])}")
    saude.append(f"• Palpites pendentes: {d['pending']}")
    if alertas:
        saude.extend(["", "⚠️ PONTOS DE ATENÇÃO"] + [f"• {a}" for a in alertas])
    else:
        saude.append("• Nenhum alerta retornado pelas verificações disponíveis.")
    saude.append("ℹ️ Indicadores operacionais não comprovam desempenho estatístico.")
    bl.append("\n".join(saude))
    return bl

def empacotar(blocos, limite=3400):
    msgs, atual = [], ""
    for b in blocos:
        if atual and len(atual) + len(b) + 2 > limite:
            msgs.append(atual)
            atual = ""
        atual = (atual + "\n\n" + b) if atual else b
    if atual:
        msgs.append(atual)
    return msgs


def main():
    if len(sys.argv) != 5:
        print(__doc__)
        return 2
    lab, store, saida, pref = sys.argv[1:5]
    agora = datetime.now()
    d = carregar(lab, store)
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    with open(saida, "w", encoding="utf-8") as f:
        f.write(montar_html(d, agora))
    os.makedirs(os.path.dirname(os.path.abspath(pref)), exist_ok=True)
    msgs = empacotar(blocos_texto(d, agora))
    for i, m in enumerate(msgs, 1):
        with open(f"{pref}_{i:02d}.txt", "w", encoding="utf-8") as f:
            f.write(m)
    print(f"painel2: html {os.path.getsize(saida)} bytes, {len(msgs)} mensagem(ns) de texto")
    return 0


if __name__ == "__main__":
    sys.exit(main())
