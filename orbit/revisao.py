"""Revisao humana do ORBIT (somente leitura): auditoria das fontes e painel de critica.
Uso: revisao.py RAIZ auditoria | revisao.py RAIZ critica"""
import html as H, math, os, sqlite3, sys, time
sys.dont_write_bytecode = True
def ro(p): return sqlite3.connect(f"file:{p}?mode=ro", uri=True)

def divergencias_ativas(st):
    """Conta pares ainda nao isolados por completo na quarentena append-only."""
    return st.execute(
        "SELECT COUNT(*) FROM divergences d "
        "WHERE NOT EXISTS (SELECT 1 FROM quarantine q WHERE q.observation_id=d.obs_a) "
        "OR NOT EXISTS (SELECT 1 FROM quarantine q WHERE q.observation_id=d.obs_b)"
    ).fetchone()[0]
def sf(x, n, p):
    return 1.0 if x <= 0 or n == 0 else min(1.0, sum(math.comb(n, i) * p**i * (1 - p)**(n - i) for i in range(x, n + 1)))
def pf(x): return f"{100 * x:.1f}".replace(".", ",") + "%"
def pn(x): return f"{x:.3f}".replace(".", ",")
def acaso(tg, k): return k / 25 if tg == "G1" else 1 - (1 - k / 25) ** 5
def mde(n): return 100 * (1.645 + 0.842) * math.sqrt(0.12 * 0.88 / max(n, 1))

def fontes(raiz):
    st = ro(raiz + "/data/store/data.db")
    R = {"fontes": {}, "alias": [], "unica": {}, "div": 0, "quar": 0, "rej": [], "comp": 0}
    for n, d, o, a, b in st.execute(
        "SELECT r.source_name, COUNT(DISTINCT r.id), COUNT(o.id), MIN(o.draw_date), MAX(o.draw_date) "
        "FROM raw_sources r LEFT JOIN observations o ON o.raw_id=r.id GROUP BY 1 ORDER BY 1"):
        R["fontes"][n] = (d, o, a, b)
    S = {}
    for dt, tm, ps, m, f in st.execute(
        "SELECT o.draw_date, o.draw_time, o.position, o.milhar, r.source_name "
        "FROM observations o JOIN raw_sources r ON r.id=o.raw_id"):
        S.setdefault((dt, tm), {}).setdefault(f, {})[ps] = m
    ch = {}
    for (dt, tm), fs in S.items():
        cobre = [f for f, pm in fs.items() if len(pm) == 5]
        if len(cobre) == 1:
            R["unica"][cobre[0]] = R["unica"].get(cobre[0], 0) + 1
        for f in cobre:
            ch.setdefault((dt, tuple(fs[f][i] for i in range(1, 6))), set()).add((tm, f))
    for (dt, k), v in sorted(ch.items()):
        sl = sorted({tm for tm, f in v})
        if len(sl) > 1:
            R["alias"].append((dt, k[0], sl, sorted({f for tm, f in v})))
    # Pares totalmente isolados em quarentena sao historico, nao alertas atuais.
    # Uma divergencia so segue ativa se ao menos um dos lados ainda estiver limpo.
    try:
        R["div"] = divergencias_ativas(st)
    except sqlite3.OperationalError:
        R["div"] = 0
    try:
        R["quar"] = st.execute("SELECT COUNT(*) FROM quarantine").fetchone()[0]
    except sqlite3.OperationalError:
        R["quar"] = 0
    try:
        R["rej"] = st.execute(
            "SELECT p.parser_name, x.reason, COUNT(*) FROM rejected_rows x "
            "JOIN parse_runs p ON p.id=x.run_id GROUP BY 1,2 ORDER BY 3 DESC LIMIT 5").fetchall()
    except sqlite3.OperationalError:
        R["rej"] = []
    d = {}
    for dt, tm, ps in st.execute("SELECT draw_date, draw_time, position FROM v_clean_results"):
        d.setdefault((dt, tm), set()).add(ps)
    R["comp"] = sum(1 for v in d.values() if v == {1, 2, 3, 4, 5})
    return R

def auditoria(raiz):
    R = fontes(raiz); L = ["AUDITORIA DAS FONTES (somente leitura)"]
    for n, (d, o, a, b) in R["fontes"].items():
        L.append(f"- {n}: {d} paginas, {o} linhas, de {a} a {b}")
    L.append(f"- sorteios completos: {R['comp']} | divergencias ativas: {R['div']} | isoladas em quarentena (historico): {R['quar']}")
    L.append("- sorteios cobertos por UMA fonte so: " + (", ".join(f"{k} {v}" for k, v in R["unica"].items()) or "nenhum"))
    if R["alias"]:
        L.append(f"ATENCAO: {len(R['alias'])} sorteio(s) com o MESMO resultado em horarios diferentes:")
        for dt, m1, sl, fs in R["alias"][-6:]:
            L.append(f"  {dt} 1o={m1} em {' e '.join(sl)} ({', '.join(fs)})")
    else:
        L.append("- horarios: nenhum alias detectado entre fontes")
    for p, why, n in R["rej"]:
        L.append(f"- linhas rejeitadas por {p}: {why} x{n}")
    return R, L

def critica(raiz, saida=None):
    lab = ro(raiz + "/data/lab/lab.db")
    rows = lab.execute(
        "SELECT p.mode, p.predictor, p.target, p.k, COUNT(o.pred_id), COALESCE(SUM(o.hit),0) "
        "FROM preds p JOIN outcomes o ON o.pred_id=p.id GROUP BY 1,2,3,4 ORDER BY 1,2,3").fetchall()
    t1 = lab.execute("SELECT event_time FROM lab_log WHERE event='HIPOTESE' ORDER BY id LIMIT 1").fetchone()
    n = h = 0
    if t1:
        n, h = lab.execute(
            "SELECT COUNT(*), COALESCE(SUM(o.hit),0) FROM preds p JOIN outcomes o ON o.pred_id=p.id "
            "WHERE p.mode='LIVE' AND p.predictor='gap_v1' AND p.target='G1' AND p.k=3 AND p.created_at>?",
            (t1[0],)).fetchone()
    pend = lab.execute(
        "SELECT COUNT(*) FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id "
        "WHERE p.mode='LIVE' AND o.pred_id IS NULL").fetchone()[0]
    R, _ = auditoria(raiz)
    live = [r for r in rows if r[0] == "LIVE"]
    bt = {(r[1], r[2]): r for r in rows if r[0] == "BACKTEST"}
    m = max(len(live), 1); tab = []; crit = []
    for _, pr, tg, k, nn, hh in live:
        p0 = acaso(tg, k); pv = sf(hh, nn, p0); pa = min(1.0, pv * m)
        leit = "amostra pequena" if nn < 30 else (
            "acima do acaso (apos correcao)" if pa < 0.05 else "indistinguivel do acaso")
        b = bt.get((pr, tg))
        bx = pf(b[5] / b[4]) if b and b[4] else "-"
        tab.append((pr, tg, nn, hh, pf(hh / nn) if nn else "-", bx, pf(p0), pn(pv), pn(pa), leit))
        if pv < 0.05 <= pa:
            crit.append(f"{pr}/{tg}: p={pn(pv)} sem correcao, mas {pn(pa)} apos corrigir {m} comparacoes: "
                        "sinal exploratorio, nao descoberta.")
        if b and nn >= 20 and b[5] / b[4] - hh / nn > 0.05:
            crit.append(f"{pr}/{tg}: backtest {pf(b[5] / b[4])} contra {pf(hh / nn)} ao vivo: "
                        "o historico nao se repetiu.")
    crit.insert(0, f"Amostra da H1: n={n} de 250. Com n={n} so se detectaria vantagem de ~{mde(n):.0f} "
                   f"pontos sobre o acaso; com n=250, ~{mde(250):.0f}. Decidir antes disso e ruido.")
    crit.insert(1, f"Foram comparadas {m} combinacoes estrategia x alvo ao vivo: alguma parecera boa por sorte.")
    if len(R["fontes"]) < 2 or R["unica"]:
        crit.append("Fonte de dados: " + (", ".join(f"{v} sorteios so em {k}" for k, v in R["unica"].items())
                                           or "uma fonte so") + ". Sem conferencia cruzada nesses sorteios.")
    if R["alias"]:
        crit.append(f"ALIAS DE HORARIO em {len(R['alias'])} sorteio(s). Corrigir a fonte.")
    if R["div"]:
        crit.append(f"{R['div']} divergencias ainda ativas (ha observacoes fora da quarentena): revisar.")
    if pend > 12:
        crit.append(f"{pend} palpites ao vivo sem resultado.")
    crit.append("Nada aqui e previsao nem garantia.")
    perg = ["A hipotese, o alvo e o limiar foram fixados antes de ver os dados?",
            "Algum horario ou banca esta mapeado errado?",
            "Existe sorteio faltando ou duplicado nas fontes?",
            "O ganho ao vivo e maior que o erro esperado para esse n?",
            "Alguem esta tomando decisao de dinheiro com base nisto?"]
    e = H.escape
    tr = "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for r in tab) \
         or "<tr><td>sem palpites pontuados ainda</td></tr>"
    fr = "".join(f"<li>{e(nm)}: {d} paginas, {o} linhas ({a} a {b})</li>"
                 for nm, (d, o, a, b) in R["fontes"].items())
    css = ("body{margin:0;background:#f6f7f9;color:#14181f;font:15px/1.5 system-ui,sans-serif}"
           "@media(prefers-color-scheme:dark){body{background:#0e1116;color:#e8ebf0}"
           ".c{background:#171b22!important;border-color:#2a313c!important}.m,th{color:#98a2b3!important}}"
           "main{max-width:720px;margin:0 auto;padding:16px}h1{font-size:20px;margin:0 0 4px}"
           "h2{font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:#667085;margin:0 0 8px}"
           ".c{background:#fff;border:1px solid #e4e7ec;border-radius:14px;padding:14px;margin:12px 0;overflow-x:auto}"
           ".m{color:#667085;font-size:13px}table{border-collapse:collapse;width:100%;font-size:13px}"
           "td,th{padding:5px 6px;border-top:1px solid #e4e7ec;text-align:left;white-space:nowrap}"
           "th{font-size:12px;color:#667085}li{margin:5px 0}")
    page = (f"<!doctype html><html lang=pt-BR><head><meta charset=utf-8>"
            f"<meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>PT-RIO critica</title><style>{css}</style></head><body><main>"
            f"<h1>PT-RIO - painel de critica</h1><p class=m>Gerado {time.strftime('%d/%m %H:%M')} | "
            "para leitura humana e revisao, nao para decidir aposta.</p>"
            f"<div class=c><h2>Criticas automaticas</h2><ol>{''.join(f'<li>{e(c)}</li>' for c in crit)}</ol></div>"
            f"<div class=c><h2>H1 (gap_v1, G1, 3 grupos)</h2><p>{n} palpites pontuados, {h} acertos "
            f"({pf(h / n) if n else '-'}) contra {pf(0.12)} ao acaso; p={pn(sf(h, n, 0.12))}. Decisao so em n=250.</p></div>"
            f"<div class=c><h2>Estrategias ao vivo (com correcao de comparacoes multiplas)</h2>"
            "<table><tr><th>estrategia</th><th>alvo</th><th>n</th><th>acertos</th><th>taxa</th>"
            "<th>backtest</th><th>acaso</th><th>p</th><th>p ajust.</th><th>leitura</th></tr>"
            f"{tr}</table></div>"
            f"<div class=c><h2>Dados</h2><ul>{fr}</ul><p class=m>sorteios completos: {R['comp']} | "
            f"divergencias: {R['div']} | quarentena: {R['quar']}</p></div>"
            f"<div class=c><h2>Perguntas para o revisor humano</h2>"
            f"<ol>{''.join(f'<li>{e(q)}</li>' for q in perg)}</ol></div></main></body></html>")
    pasta = saida or os.environ.get("PTRIO_SITE") or raiz + "/site"
    os.makedirs(pasta, exist_ok=True); arq = pasta + "/critica.html"
    open(arq, "w", encoding="utf-8").write(page)
    return arq, crit

if __name__ == "__main__":
    raiz, cmd = (sys.argv[1] if len(sys.argv) > 1 else "."), (sys.argv[2] if len(sys.argv) > 2 else "")
    if cmd == "auditoria": print("\n".join(auditoria(raiz)[1]))
    elif cmd == "critica":
        a, c = critica(raiz); print("critica:", a); print("\n".join("- " + x for x in c[:5]))
    else: sys.exit(2)
