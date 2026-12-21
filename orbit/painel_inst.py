"""Painel institucional. Recebe os dados de dashboard.collect e le os bancos em modo ro."""
import hashlib, html, json, math, os, sqlite3
from datetime import date
E = html.escape
B = ("Avestruz Aguia Burro Borboleta Cachorro Cabra Carneiro Camelo Cobra Coelho Cavalo Elefante Galo "
     "Gato Jacare Leao Macaco Porco Pavao Peru Touro Tigre Urso Veado Vaca").split()
CSS = """:root{color-scheme:light}body{margin:0;background:#f2f4f7;color:#101828;font:14px/1.45 system-ui,sans-serif}
main{max-width:1040px;margin:auto;padding:14px}header{background:#0b1f3a;color:#fff;border-radius:10px;padding:16px}
h1{font-size:20px;margin:0}h2{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#475467;margin:0 0 10px}
section{background:#fff;border:1px solid #e4e7ec;border-radius:10px;padding:14px;margin-top:12px;overflow-x:auto}
.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin-top:12px}
.k{background:#fff;border:1px solid #e4e7ec;border-radius:10px;padding:12px}.k b{display:block;font-size:24px}
.k span,.n{color:#667085;font-size:12px}table{border-collapse:collapse;width:100%;white-space:nowrap}
th{text-align:left;font-size:11px;text-transform:uppercase;color:#667085}td,th{padding:5px 8px;border-bottom:1px solid #eef0f3}
summary{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#475467;padding:4px 0}
*{-webkit-print-color-adjust:exact;print-color-adjust:exact}
@media print{table{white-space:normal;font-size:9px}th{font-size:8px}td,th{padding:3px}}
.ok{color:#067647;font-weight:600}.no{color:#b42318}.tag{border-radius:4px;padding:2px 7px;background:#fff;color:#0b1f3a;font-size:12px}
svg{max-width:100%;height:auto}.m{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px}"""

def tab(cab, linhas):
    corpo = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in linhas)
    return ("<table><tr>" + "".join(f"<th>{c}</th>" for c in cab) + "</tr>" +
            (corpo or f"<tr><td colspan={len(cab)}>Sem registros</td></tr>") + "</table>")

def sec(titulo, corpo, nota=""):
    return f"<section><h2>{titulo}</h2>{corpo}" + (f"<p class=n>{nota}</p>" if nota else "") + "</section>"

def dobra(titulo, corpo, nota=""):
    return sec(titulo, corpo, nota).replace(f"<section><h2>{titulo}</h2>", f"<section><details open><summary>{titulo}</summary>", 1).replace("</section>", "</details></section>")

def wilson(h, n, z=1.96):
    p, d = h / n, 1 + z * z / n
    c, a = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - a) / d, (c + a) / d

def nomes(gs):
    return ", ".join(f"{g:02d} {B[g - 1]}" for g in gs)

def calor(sorteios):
    dias = sorted({d for d, _ in sorteios})[-14:]
    horas = sorted({t for d, t in sorteios if d in dias})
    cel = lambda n: f"<span class=ok>{n}</span>" if n == 5 else (f"<span class=no>{n}</span>" if n else "-")
    return tab(["Dia"] + horas, [[f"{d[8:]}/{d[5:7]}"] + [cel(len(sorteios.get((d, t), {}))) for t in horas] for d in dias])

def integridade(raiz):
    try:
        rt = os.path.join(raiz, "runtime")
        for linha in open(os.path.join(rt, "SHA256SUMS")):
            h, nome = linha.split()
            if hashlib.sha256(open(os.path.join(rt, nome.lstrip("*")), "rb").read()).hexdigest() != h:
                return False
        return True
    except Exception:
        return False

def render(D, raiz, g_h1, g_dias, g_horas):
    hoje = D["generated"].strftime("%Y-%m-%d")
    lab = sqlite3.connect(f"file:{raiz}/data/lab/lab.db?mode=ro", uri=True)
    st = sqlite3.connect(f"file:{raiz}/data/store/data.db?mode=ro", uri=True)
    sorteios = {}
    for d, t, p, m in st.execute("SELECT draw_date,draw_time,position,milhar FROM v_clean_results"):
        sorteios.setdefault((d, t), {})[p] = m
    comp = sorted(k for k, v in sorteios.items() if sorted(v) == [1, 2, 3, 4, 5])
    ultimo = f"{comp[-1][0][8:]}/{comp[-1][0][5:7]} {comp[-1][1]}" if comp else "sem dados"
    series, acertos, dia = {}, [], []
    for d, s, pr, tg, picks, actual, hit in lab.execute("""SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.picks,o.actual,o.hit
        FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' ORDER BY p.draw_date,p.draw_slot,p.predictor,p.target"""):
        esc = json.loads(picks)
        if d == hoje:
            estado = "aguardando" if hit is None else ("<span class=ok>acertou</span>" if hit else "<span class=no>errou</span>")
            dia.append((s, E(pr), tg, nomes(esc), estado))
        if hit is None:
            continue
        series.setdefault((pr, tg), []).append(hit)
        if hit:
            a = json.loads(actual)
            acertos.append((f"{d[8:]}/{d[5:7]} {s}", E(pr), tg, nomes(sorted(set(esc) & set(a[:1] if tg == "G1" else a)))))
    linhas, floresta, curvas, acima = [], [], [], 0
    for i, s in enumerate(D["strategies"]):
        n, h, p0 = s["n"], s["hits"], s["p0"]
        if not n:
            continue
        lo, hi = wilson(h, n)
        sinal = n >= 30 and s["pa"] < 0.05
        acima += sinal
        nome = E(f"{s['predictor']} {s['target']}")
        linhas.append((nome, n, h, f"{p0 * n:.1f}", f"{100 * h / n:.1f}%", f"{100 * lo:.0f} a {100 * hi:.0f}%", f"{100 * p0:.1f}%",
                       f"{100 * (h / n - p0):+.1f}", "-" if s["bt_rate"] is None else f"{100 * s['bt_rate']:.1f}%",
                       f"{s['pv']:.3f}", f"{s['pa']:.3f}", E(s["reading"])))
        y = 14 + 20 * len(floresta)
        x = lambda v: 190 + 400 * v
        floresta.append(f"<text x=0 y={y + 4} font-size=11>{nome}</text><line x1={x(lo):.0f} x2={x(hi):.0f} y1={y} y2={y} stroke='#1d4ed8' stroke-width=3 />"
                        f"<circle cx={x(h / n):.0f} cy={y} r=4 fill='#0b1f3a' /><line x1={x(p0):.0f} x2={x(p0):.0f} y1={y - 8} y2={y + 8} stroke='#b42318' stroke-width=2 />")
        serie = series.get((s["predictor"], s["target"]), [])
        soma, pts = 0, []
        for j, v in enumerate(serie):
            soma += v
            pts.append(f"{300 * j / max(len(serie) - 1, 1):.1f},{100 - 100 * soma / (j + 1):.1f}")
        curvas.append(f"<div><b>{nome}</b> {100 * h / n:.1f}%<svg viewBox='0 -2 300 104'><line x1=0 x2=300 y1={100 - 100 * p0:.1f} y2={100 - 100 * p0:.1f} "
                      f"stroke='#b42318' stroke-dasharray=4 /><polyline fill=none stroke='#1d4ed8' stroke-width=2 points='{' '.join(pts)}' /></svg></div>")
    pend = lab.execute("""SELECT p.draw_date,p.draw_slot,COUNT(*) FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id
        WHERE p.mode='LIVE' AND o.pred_id IS NULL GROUP BY 1,2 ORDER BY 1,2""").fetchall()
    res = [(f"{d[8:]}/{d[5:7]} {t}", *[sorteios[(d, t)][i] for i in range(1, 6)]) for d, t in comp[-12:][::-1]]
    h1, au = D["h1"], D["audit"]
    limite = date.fromordinal(D["generated"].date().toordinal() - 1).isoformat()
    antigos = sum(q for d, _, q in pend if d < limite)
    ok = integridade(raiz)
    mde = f"{100 * 2.487 * math.sqrt(.12 * .88 / h1['n']):.1f} p.p." if h1["n"] else "-"
    veredito = (f"{acima} combinacao(oes) acima do acaso apos correcao: confirmar antes de concluir." if acima
                else "Nenhuma estrategia demonstrou superar o acaso ate agora.")
    kpis = [("Amostra H1", f"{h1['n']} / {h1['goal']}", f"{100 * h1['n'] / h1['goal']:.0f}% da meta"),
            ("Taxa H1", f"{100 * h1['hits'] / h1['n']:.1f}%" if h1["n"] else "-", f"{h1['hits']} acertos; acaso 12%"),
            ("Efeito detectavel", mde, "com a amostra atual"), ("Ultimo sorteio", ultimo, f"{len(comp)} completos"),
            ("Divergencias", au["div"], f"{au['quar']} em quarentena"), ("Aguardando", D["pending"] - antigos, f"+ {antigos} antigos sem resultado")]
    partes = [f"<header><h1>PT-RIO ORBIT | Painel de monitoramento</h1><p>Posicao em {D['generated'].strftime('%d/%m/%Y %H:%M')} "
              f"&nbsp;<span class=tag>TESTE / NAO HOMOLOGADO</span> <span class=tag>Codigo {'integro' if ok else 'DIVERGENTE'}</span></p>"
              f"<p><b>{veredito}</b></p></header>",
        "<div class=g>" + "".join(f"<div class=k><span>{a}</span><b>{b}</b><span>{c}</span></div>" for a, b, c in kpis) + "</div>",
        sec("Palpites de hoje", tab(["Hora", "Estrategia", "Alvo", "Grupos", "Situacao"], dia)),
        sec("Hipotese H1 (gap_v1, G1, 3 grupos)", g_h1, "Decisao formal somente em n=250."),
        sec("Desempenho ao vivo", tab(["Combinacao", "n", "Acertos", "Esperado", "Taxa", "IC 95%", "Acaso", "Dif. p.p.", "Backtest", "p", "p aj.", "Leitura"], linhas),
            "p ajustado por Bonferroni. n menor que 30 e amostra pequena."),
        sec("Intervalo de confianca x acaso", f"<svg viewBox='0 0 600 {20 * len(floresta) + 10}'>{''.join(floresta)}</svg>",
            "Barra azul: IC 95%. Ponto: taxa observada. Marca vermelha: acaso."),
        sec("Taxa acumulada por combinacao", f"<div class=m>{''.join(curvas)}</div>", "Sobe no acerto, desce no erro. Linha vermelha: acaso."),
        sec("Acertos ao vivo recentes", tab(["Sorteio", "Estrategia", "Alvo", "Bicho"], acertos[-20:][::-1])),
        dobra("Ultimos resultados", tab(["Sorteio", "1o", "2o", "3o", "4o", "5o"], res)),
        dobra("Sorteios por dia", g_dias), sec("Cobertura por hora", calor(sorteios), "Posicoes coletadas por sorteio; 5 = completo."),
        dobra("Fontes", tab(["Fonte", "Paginas", "Linhas", "De", "Ate", "Sozinha"],
            [(E(k), *[E(str(v)) for v in t], au["unica"].get(k, 0)) for k, t in D["sources"].items()])),
        dobra("Palpites sem resultado", tab(["Data", "Hora", "Quantidade"], pend)),
        sec("Alertas", "<ol>" + "".join(f"<li>{E(a)}</li>" for a in D["alerts"]) + "</ol>"),
        dobra("Perguntas para o revisor", "<ol>" + "".join(f"<li>{E(q)}</li>" for q in D["questions"]) + "</ol>"),
        "<p class=n>Uso em pesquisa. Nao e recomendacao de aposta.</p>"]
    return ("<!doctype html><html lang=pt-BR><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>PT-RIO ORBIT - Painel</title><style>{CSS}</style></head><body><main>{''.join(partes)}</main></body></html>")
