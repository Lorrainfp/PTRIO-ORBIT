"""Painel institucional. Recebe os dados de dashboard.collect e le os bancos em modo ro."""
import hashlib, html, json, math, os, sqlite3
from datetime import date
E = html.escape
B = ("Avestruz Aguia Burro Borboleta Cachorro Cabra Carneiro Camelo Cobra Coelho Cavalo Elefante Galo "
     "Gato Jacare Leao Macaco Porco Pavao Peru Touro Tigre Urso Veado Vaca").split()
CSS = """:root{color-scheme:light dark;--bg:#f4f6fa;--surface:#fff;--surface-2:#f8fafc;--fg:#172033;--muted:#667085;--line:#e6eaf0;--accent:#4263eb;--ok:#16845b;--warn:#b7791f;--danger:#c0392b;--shadow:0 8px 24px rgba(16,24,40,.045)}
@media(prefers-color-scheme:dark){:root{--bg:#0b1220;--surface:#121c2b;--surface-2:#172335;--fg:#e7edf7;--muted:#9aa9bd;--line:#26364b;--accent:#8aa5ff;--ok:#55c99a;--warn:#f0bd62;--danger:#ff8585;--shadow:0 8px 24px rgba(0,0,0,.16)}}
*{box-sizing:border-box}.today-grid{grid-template-columns:1fr!important}.insight-panel{margin-top:14px;padding:14px;border:1px solid var(--line);border-radius:14px;background:var(--surface-2)}.insight-panel h3{margin:0 0 10px;font-size:14px}.insight-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px}.insight{display:flex;flex-direction:column;gap:4px;padding:10px;border:1px solid var(--line);border-radius:10px;background:var(--surface)}.insight b{font-size:17px}.insight span{font-size:11px;color:var(--muted)}html{scroll-behavior:smooth}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
main{max-width:1180px;margin:auto;padding:22px 18px 48px}header{position:relative;overflow:hidden;background:linear-gradient(125deg,#12233f,#1d3b67 65%,#31518b);color:#fff;border-radius:20px;padding:26px 28px;box-shadow:var(--shadow)}
header:after{content:"";position:absolute;width:220px;height:220px;border:1px solid rgba(255,255,255,.12);border-radius:50%;right:-70px;top:-105px;box-shadow:0 0 0 26px rgba(255,255,255,.035),0 0 0 54px rgba(255,255,255,.025)}
h1{font-size:clamp(23px,4vw,32px);line-height:1.15;margin:0;letter-spacing:-.035em}h2{font-size:16px;letter-spacing:-.01em;color:var(--fg);margin:0 0 14px;text-transform:none;font-weight:700}
header p{position:relative;z-index:1}.sub{color:rgba(255,255,255,.78);font-size:13px;margin:8px 0 0}.n{color:var(--muted);font-size:12px;line-height:1.55;margin:12px 0 0}
.tag{display:inline-flex;align-items:center;gap:5px;border-radius:999px;padding:4px 9px;background:rgba(255,255,255,.14);color:inherit;font-size:11px;font-weight:700;letter-spacing:.02em}
.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:12px;margin:14px 0}
.k{min-width:0;background:var(--surface);border:1px solid var(--line);border-radius:15px;padding:15px;box-shadow:var(--shadow)}.k b{display:block;font-size:clamp(21px,3vw,28px);letter-spacing:-.03em;font-variant-numeric:tabular-nums;margin:4px 0}.k span{display:block;color:var(--muted);font-size:12px}
section{background:var(--surface);border:1px solid var(--line);border-radius:17px;padding:20px;margin-top:14px;box-shadow:var(--shadow);min-width:0}
section details{min-width:0}summary{cursor:pointer;list-style:none;display:flex;align-items:center;gap:10px;font-size:15px;font-weight:700;color:var(--fg);padding:2px 0}summary::-webkit-details-marker{display:none}summary:after{content:"＋";margin-left:auto;color:var(--muted);font-size:18px}details[open]>summary:after{content:"−"}
table{border-collapse:separate;border-spacing:0;width:100%;white-space:normal;font-size:13px;font-variant-numeric:tabular-nums}th{text-align:left;font-size:10px;text-transform:uppercase;letter-spacing:.055em;color:var(--muted);font-weight:700;background:var(--surface-2);position:sticky;top:0}td,th{padding:10px 11px;border-bottom:1px solid var(--line);vertical-align:middle}tr:last-child td{border-bottom:0}tbody tr:hover td{background:color-mix(in srgb,var(--accent) 5%,transparent)}td:first-child{font-weight:600}
.ok{color:var(--ok);font-weight:700}.no{color:var(--danger);font-weight:700}.tag.ok{background:color-mix(in srgb,var(--ok) 13%,transparent);color:var(--ok)}.tag.warn{background:color-mix(in srgb,var(--warn) 14%,transparent);color:var(--warn)}.tag.danger{background:color-mix(in srgb,var(--danger) 13%,transparent);color:var(--danger)}
.note{color:var(--muted);font-size:12px;margin:12px 0 0;line-height:1.55}.chart{max-width:100%;height:auto}.m{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}
a{color:var(--accent)}select,input,button{font:inherit;color:var(--fg);background:var(--surface-2);border:1px solid var(--line);border-radius:10px;padding:9px 11px;max-width:100%}label{font-size:12px;font-weight:650;color:var(--muted)}button{cursor:pointer}
.topshot-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}.topshot-card{display:grid;grid-template-columns:34px 1fr;gap:7px 10px;align-items:center;padding:13px;border:1px solid var(--line);border-radius:13px;background:var(--surface-2)}.topshot-rank{grid-row:1/3;font-size:12px;font-weight:800;color:var(--muted)}.topshot-animal{display:flex;align-items:center;gap:8px}.topshot-animal b{font-size:20px}.topshot-animal span{font-size:12px;color:var(--muted)}.topshot-bar{grid-column:2;height:7px;border-radius:99px;background:var(--line);overflow:hidden}.topshot-bar i{display:block;height:100%;background:var(--accent);border-radius:99px}.topshot-metrics{grid-column:2;display:flex;flex-direction:column;gap:2px}.topshot-metrics b{font-size:13px}.topshot-metrics span{font-size:11px;color:var(--muted)}
.rank-list{display:grid;gap:7px}.rank-row{display:grid;grid-template-columns:34px minmax(105px,1fr) minmax(70px,2fr) 78px;gap:9px;align-items:center;padding:7px 9px;border-radius:10px}.rank-row:nth-child(even){background:var(--surface-2)}.rank-pos{color:var(--muted);font-size:12px}.rank-name{font-weight:650}.rank-bar{height:9px;border-radius:99px;background:var(--line);overflow:hidden}.rank-bar>i{display:block;height:100%;border-radius:99px;background:var(--accent)}.rank-value{text-align:right;font-size:12px;font-variant-numeric:tabular-nums;color:var(--muted)}
.today-grid{display:grid;grid-template-columns:1fr;gap:12px}.today-box{border:1px solid var(--line);border-radius:13px;padding:14px;background:var(--surface-2)}.animal{font-weight:700;white-space:normal}
nav{display:flex;gap:7px;flex-wrap:wrap;margin:14px 0}nav a{font-size:12px;text-decoration:none;font-weight:650;color:var(--fg);background:var(--surface);border:1px solid var(--line);padding:8px 12px;border-radius:999px}nav a:hover{border-color:var(--accent)}
footer{padding:22px 6px;color:var(--muted);font-size:12px;text-align:center}
@media(max-width:600px){main{padding:12px 10px 32px}header{padding:20px 17px;border-radius:16px}section{padding:15px;border-radius:14px}.g{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.k{padding:11px}.k span{font-size:11px}table{font-size:12px}td,th{padding:8px 7px}.rank-row{grid-template-columns:25px minmax(92px,1fr) minmax(45px,1fr) 64px;gap:6px;padding:6px 4px}.rank-name{font-size:12px}.rank-value{font-size:11px}}
@media print{body{background:#fff;color:#111}main{max-width:none;padding:0}header{box-shadow:none}section,.k{box-shadow:none;break-inside:avoid}nav{display:none}details>*{display:block!important}table{font-size:9px}th,td{padding:4px}}
"""

def tab(cab, linhas):
    corpo = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in linhas)
    return ("<table><tr>" + "".join(f"<th>{c}</th>" for c in cab) + "</tr>" +
            (corpo or f"<tr><td colspan={len(cab)}>Sem registros</td></tr>") + "</table>")

def sec(titulo, corpo, nota=""):
    return f"<section><h2>{titulo}</h2>{corpo}" + (f"<p class=n>{nota}</p>" if nota else "") + "</section>"

def dobra(titulo, corpo, nota=""):
    return sec(titulo, corpo, nota).replace(f"<section><h2>{titulo}</h2>", f"<section><details><summary>{titulo}</summary>", 1).replace("</section>", "</details></section>")


def detalhe(titulo, corpo, nota=""):
    return sec(titulo, corpo, nota).replace(f"<section><h2>{titulo}</h2>", f"<section><details><summary>{titulo}</summary>", 1).replace("</section>", "</details></section>")

def wilson(h, n, z=1.96):
    p, d = h / n, 1 + z * z / n
    c, a = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - a) / d, (c + a) / d

EMOJI = ("🦩","🦅","🫏","🦋","🐕","🐐","🐏","🐪","🐍","🐇","🐎","🐘","🐓","🐈","🐊","🦁","🐒","🐖","🦚","🦃","🐂","🐅","🐻","🦌","🐄")

def nomes(gs):
    return ", ".join(f"{g:02d} {EMOJI[g - 1]} {B[g - 1]}" for g in gs if 1 <= int(g) <= 25)


def grupos_curto(gs):
    """Formato compacto para consulta humana: somente grupos 01–25 e emoji."""
    return " · ".join(f"{int(g):02d} {EMOJI[int(g) - 1]}" for g in gs if 1 <= int(g) <= 25)

def calor(sorteios):
    dias = sorted({d for d, _ in sorteios})[-14:]
    horas = sorted({t for d, t in sorteios if d in dias})
    cel = lambda n: f"<span class=ok>{n}</span>" if n == 5 else (f"<span class=no>{n}</span>" if n else "-")
    return tab(["Dia"] + horas, [[f"{d[8:]}/{d[5:7]}"] + [cel(len(sorteios.get((d, t), {}))) for t in horas] for d in dias])


def comparar_grupos(st, alvo="G5"):
    """Comparacao pareada. G1: A no 1o premio x B nos premios 2..5. G5: ambos em qualquer premio."""
    if alvo not in ("G1", "G5"):
        raise ValueError("Alvo invalido: use G1 ou G5")
    query = ("SELECT draw_date,draw_time,position,milhar,grupo FROM v_clean_results "
             "ORDER BY draw_date,draw_time,position")
    draws = {}
    for d, h, p, milhar, grupo in st.execute(query):
        key = (d, h)
        draws.setdefault(key, {}).setdefault(int(p), set()).add((str(milhar), int(grupo)))
    presencas = []
    for key in sorted(draws):
        posicoes = draws[key]
        if sorted(posicoes) != [1, 2, 3, 4, 5]:
            continue
        if any(len(posicoes[p]) != 1 for p in range(1, 6)):
            continue
        if alvo == "G1":
            ref = next(iter(posicoes[1]))[1]
            others = {g for p in range(2, 6) for _, g in posicoes[p]}
            if 1 <= ref <= 25 and all(1 <= g <= 25 for g in others):
                presencas.append((ref, others))
        else:
            gs = {g for p in range(1, 6) for _, g in posicoes[p]}
            if all(1 <= g <= 25 for g in gs):
                presencas.append((gs, gs))
    n = len(presencas)
    if not n:
        return {"n": 0, "groups": []}
    if alvo == "G1":
        counts_a = [sum(ref == g for ref, _ in presencas) for g in range(1, 26)]
        counts_b = [sum(g in other for _, other in presencas) for g in range(1, 26)]
        both_fn = lambda a, b: sum(ref == a and b in other for ref, other in presencas)
    else:
        counts_a = [sum(g in left for left, _ in presencas) for g in range(1, 26)]
        counts_b = counts_a
        both_fn = lambda a, b: sum(a in gs and b in gs for gs, _ in presencas)
    groups = []
    for a in range(1, 26):
        rows = []
        na = counts_a[a - 1]
        for b in range(1, 26):
            nb = counts_b[b - 1]
            both = both_fn(a, b)
            n10, n01, n00 = na - both, nb - both, n - na - nb + both
            den = math.sqrt((both+n10)*(both+n01)*(n01+n00)*(n10+n00))
            phi = (both*n00 - n10*n01) / den if den else None
            cond_a = both / na if na else None
            cond_not = (nb - both) / (n - na) if n > na else None
            delta = cond_a - cond_not if cond_a is not None and cond_not is not None else None
            rows.append({"id": b, "name": B[b-1], "count": nb, "rate": nb/n,
                         "both": both, "joint": both/n, "cond_a": cond_a,
                         "cond_not": cond_not, "delta": delta, "phi": phi, "self": a == b})
        rows.sort(key=lambda x: (x["self"], -x["both"], -x["count"], x["id"]))
        groups.append({"id": a, "name": B[a-1], "count": na, "rate": na/n, "rows": rows})
    return {"n": n, "groups": groups, "target": alvo}



def dados_mapa_propagacao(st):
    """Perfis de quatro estrategias por grupo, usando somente previsoes BACKTEST pontuadas."""
    preds = ("freq_all_v1", "freq_recent20_v1", "gap_v1", "repeat_prev_v1")
    by_target = {"G1": {}, "G5": {}}
    rows = st.execute(
        "SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.picks,o.actual "
        "FROM preds p JOIN outcomes o ON o.pred_id=p.id "
        "WHERE p.mode='BACKTEST' AND p.k=3 AND p.predictor IN (?,?,?,?) "
        "ORDER BY p.draw_date,p.draw_slot,p.predictor", preds
    ).fetchall()
    for d, h, pred, target, picks, actual in rows:
        if target not in by_target or pred not in preds:
            continue
        slot = by_target[target].setdefault((d, h), {"picks": {}, "actual": None})
        try:
            pk = sorted({int(x) for x in json.loads(picks) if 1 <= int(x) <= 25})
            ac = sorted({int(x) for x in json.loads(actual) if 1 <= int(x) <= 25})
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        if len(pk) == 3 and ac:
            slot["picks"][pred] = pk
            slot["actual"] = ac
    result = {"predictors": list(preds), "targets": {}}
    for target in ("G1", "G5"):
        events = []
        for key in sorted(by_target[target]):
            item = by_target[target][key]
            if set(item["picks"]) == set(preds) and item["actual"]:
                events.append({"date": key[0], "slot": key[1], "picks": item["picks"]})
        target_data = {"n": len(events), "windows": {}}
        for size in range(10, min(len(events), 120) + 1):
            if len(events) < size:
                target_data["windows"][str(size)] = {"available": False, "n": len(events)}
                continue
            step = max(1, size // 4)
            ends = list(range(size, len(events) + 1, step))
            if not ends or ends[-1] != len(events):
                ends.append(len(events))
            ends = ends[-12:]
            profiles, rankings, labels = [], [], []
            for end in ends:
                sample = events[end-size:end]
                matrix = {}
                for pred in preds:
                    freq = [0] * 26
                    for ev in sample:
                        for g in ev["picks"][pred]:
                            freq[g] += 1
                    rates = [freq[g] / len(sample) for g in range(1, 26)]
                    top = set(sorted(range(1, 26), key=lambda g: (-rates[g-1], g))[:6])
                    matrix[pred] = {"rates": rates, "top": top}
                prof, rank_rows = {}, []
                for g in range(1, 26):
                    vec = [matrix[p]["rates"][g-1] for p in preds]
                    strong = sum(g in matrix[p]["top"] for p in preds)
                    prof[g] = vec
                    rank_rows.append({"id": g, "strong": strong, "total": sum(vec), "methods": [p for p in preds if g in matrix[p]["top"]]})
                rank_rows.sort(key=lambda x: (-x["strong"], -x["total"], x["id"]))
                profiles.append(prof)
                rankings.append(rank_rows)
                last = sample[-1]
                labels.append(last["date"][5:] + " " + last["slot"])
            # Hipotese estritamente pareada: perfil rank 2 contra perfil rank 1.
            transitions = {"second_to_first": [0, 0]}
            for i in range(len(profiles)-1):
                before, after, r = profiles[i], profiles[i+1], rankings[i]
                source, target_group = r[1]["id"], r[0]["id"]
                ref = before[target_group]
                d0 = sum(abs(a-b) for a,b in zip(before[source], ref))
                d1 = sum(abs(a-b) for a,b in zip(after[source], ref))
                transitions["second_to_first"][1] += 1
                if d1 < d0:
                    transitions["second_to_first"][0] += 1
            latest = rankings[-1]
            target_data["windows"][str(size)] = {
                "available": True, "used": size, "labels": labels,
                "rank": [{"id": x["id"], "strong": x["strong"], "total": x["total"], "methods": x["methods"]} for x in latest],
                "profiles": {str(g): [p[g] for p in profiles] for g in range(1, 26)},
                "transitions": {
                    k: {"improved": v[0], "tested": v[1], "rate": (v[0]/v[1] if v[1] else None)}
                    for k,v in transitions.items()
                }
            }
        result["targets"][target] = target_data
    return result


def secao_frequencia_posicional(st, janela=107):
    """Rankings completos de 01 a 25 por premio e no agregado G5."""
    draws = {}
    for d, h, p, g in st.execute(
        "SELECT draw_date,draw_time,position,MIN(grupo) FROM v_clean_results "
        "GROUP BY draw_date,draw_time,position "
        "HAVING COUNT(DISTINCT milhar)=1 AND COUNT(DISTINCT grupo)=1 "
        "ORDER BY draw_date,draw_time,position"
    ):
        if g is not None:
            draws.setdefault((d, h), {}).setdefault(int(p), []).append(int(g))
    completos = []
    for key in sorted(draws):
        pos = draws[key]
        if sorted(pos) == [1, 2, 3, 4, 5] and all(len(pos[p]) == 1 and 1 <= pos[p][0] <= 25 for p in range(1, 6)):
            completos.append((key, {p: pos[p][0] for p in range(1, 6)}))
    amostra = completos[-janela:]
    n = len(amostra)
    if not n:
        return sec("Rankings de frequência dos bichos", "<p>Sem sorteios completos e válidos para calcular frequências.</p>")
    contagens = {label: [0] * 26 for label in ("1º prêmio", "2º prêmio", "3º prêmio", "4º prêmio", "5º prêmio", "G5 agregado")}
    for _, pos in amostra:
        for p in range(1, 6):
            contagens[f"{p}º prêmio"][pos[p]] += 1
            contagens["G5 agregado"][pos[p]] += 1
    blocos = []
    for label, counts in contagens.items():
        den = n if label != "G5 agregado" else n * 5
        rows = []
        for rank, g in enumerate(sorted(range(1, 26), key=lambda x: (-counts[x], x)), 1):
            count = counts[g]
            pct = 100 * count / den if den else 0
            max_pct = 100 * max(counts[1:]) / den if den else 0
            bar_pct = 100 * pct / max_pct if max_pct else 0
            rows.append(
                f'<div class="rank-row"><span class="rank-pos">{rank:02d}</span>'
                f'<span class="rank-name">{g:02d} {EMOJI[g-1]} {E(B[g-1])}</span>'
                f'<span class="rank-bar"><i style="width:{bar_pct:.2f}%"></i></span>'
                f'<span class="rank-value">{count} · {pct:.2f}%</span></div>'
            )
        body = '<div class="rank-list">' + "".join(rows) + '</div>'
        blocos.append(detalhe(f"{label} · ranking completo 01–25", body,
            f"Denominador: {den} observações. Frequência = ocorrências / denominador. Empates ordenados pelo número do grupo."))
    inicio, fim = amostra[0][0], amostra[-1][0]
    nota = f"Janela dos últimos {janela} sorteios completos; usados {n}. Período: {inicio[0]} {inicio[1]} até {fim[0]} {fim[1]}. G1 usa n sorteios por posição; G5 agregado usa n × 5 observações."
    return sec("Rankings de frequência dos bichos", "<p class=n>Selecione uma posição para abrir o ranking completo. Barras mostram a participação percentual dentro do denominador daquela visão.</p>" + "".join(blocos), nota)



def secao_top_shot(st, janela=50):
    """Destaque descritivo dos grupos mais frequentes nos últimos sorteios completos."""
    draws = {}
    rows = st.execute(
        "SELECT draw_date,draw_time,position,MIN(grupo) FROM v_clean_results "
        "GROUP BY draw_date,draw_time,position "
        "HAVING COUNT(DISTINCT milhar)=1 AND COUNT(DISTINCT grupo)=1 "
        "ORDER BY draw_date,draw_time,position"
    )
    for dia, hora, pos, grupo in rows:
        if grupo is None or not 1 <= int(grupo) <= 25:
            continue
        draws.setdefault((str(dia), str(hora)), {})[int(pos)] = int(grupo)
    completos = [
        (key, pos) for key, pos in sorted(draws.items())
        if sorted(pos) == [1, 2, 3, 4, 5]
    ]
    amostra = completos[-max(1, int(janela)):]
    n = len(amostra)
    if not n:
        return sec(
            "Top Shot · destaque estatístico recente",
            "<p>Sem sorteios completos e válidos para formar o destaque.</p>",
            "O Top Shot é descritivo; não representa previsão nem vantagem garantida."
        )
    counts = [0] * 26
    for _, pos in amostra:
        for grupo in pos.values():
            counts[grupo] += 1
    ordem = sorted(range(1, 26), key=lambda g: (-counts[g], g))
    esperado = (n * 5) / 25
    cards = []
    for rank, grupo in enumerate(ordem[:5], 1):
        qtd = counts[grupo]
        pct = 100 * qtd / (n * 5)
        rel = qtd / esperado if esperado else 0
        largura = 100 * qtd / max(counts[ordem[0]], 1)
        cards.append(
            f'<article class="topshot-card"><div class="topshot-rank">#{rank:02d}</div>'
            f'<div class="topshot-animal"><b>{grupo:02d} {EMOJI[grupo-1]}</b>'
            f'<span>{E(B[grupo-1])}</span></div>'
            f'<div class="topshot-bar"><i style="width:{largura:.2f}%"></i></div>'
            f'<div class="topshot-metrics"><b>{qtd} ocorrências</b>'
            f'<span>{pct:.1f}% das {n*5} posições · {rel:.2f}× média uniforme</span></div></article>'
        )
    inicio, fim = amostra[0][0], amostra[-1][0]
    return sec(
        "Top Shot · destaque estatístico recente",
        '<div class="topshot-grid">' + "".join(cards) + '</div>',
        f"Últimos até {janela} sorteios completos; usados {n} ({n*5} posições). "
        f"Período: {inicio[0]} {inicio[1]} até {fim[0]} {fim[1]}. "
        f"Média uniforme de referência: {esperado:.1f} ocorrências por grupo. "
        "Ranking descritivo, não é previsão nem probabilidade do próximo resultado."
    )


def secao_explorador(st):
    """Explorador interativo de frequencias por janela e posicao."""
    draws = {}
    for d, h, p, g in st.execute(
        "SELECT draw_date,draw_time,position,MIN(grupo) FROM v_clean_results "
        "GROUP BY draw_date,draw_time,position "
        "HAVING COUNT(DISTINCT milhar)=1 AND COUNT(DISTINCT grupo)=1 "
        "ORDER BY draw_date,draw_time,position"
    ):
        if g is not None and 1 <= int(g) <= 25:
            draws.setdefault((str(d), str(h)), {})[int(p)] = int(g)
    events = [
        {"date": key[0], "time": key[1], "groups": [pos[i] for i in range(1, 6)]}
        for key, pos in sorted(draws.items())
        if sorted(pos) == [1, 2, 3, 4, 5]
    ]
    payload = json.dumps(events, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\\\/")
    body = """
      <p class=n>Explore frequências sem alterar os dados originais. Escolha uma janela,
      uma posição ou o agregado G5 e pesquise um grupo. Só entram sorteios completos e sem ambiguidade.</p>
      <div class=g>
        <label>Período <select id=ex-janela>
          <option value=20>Últimos 20 sorteios</option><option value=50>Últimos 50 sorteios</option>
          <option value=107 selected>Últimos 107 sorteios</option><option value=0>Histórico completo</option>
        </select></label>
        <label>Posição <select id=ex-posicao>
          <option value=1>1º prêmio · G1</option><option value=2>2º prêmio</option>
          <option value=3>3º prêmio</option><option value=4>4º prêmio</option>
          <option value=5>5º prêmio</option><option value=G5>G5 · qualquer dos cinco</option>
        </select></label>
        <label>Ordenação <select id=ex-ordem>
          <option value=desc>Mais frequentes</option><option value=asc>Menos frequentes</option>
          <option value=num>Número do grupo</option>
        </select></label>
        <label>Pesquisar grupo <input id=ex-busca type=search maxlength=30 placeholder="Ex.: 08 ou Camelo"></label>
      </div>
      <p id=ex-resumo class=n aria-live=polite></p><div id=ex-ranking class=rank-list></div>
      <script>
      (function(){
        const DATA=__DATA__;
        const NAMES=["Avestruz","Águia","Burro","Borboleta","Cachorro","Cabra","Carneiro","Camelo","Cobra","Coelho","Cavalo","Elefante","Galo","Gato","Jacaré","Leão","Macaco","Porco","Pavão","Peru","Touro","Tigre","Urso","Veado","Vaca"];
        const EMOJI=["🦩","🦅","🫏","🦋","🐕","🐐","🐏","🐪","🐍","🐇","🐎","🐘","🐓","🐈","🐊","🦁","🐒","🐖","🦚","🦃","🐂","🐅","🐻","🦌","🐄"];
        const $=id=>document.getElementById(id);
        function render(){
          const size=Number($("ex-janela").value), pos=$("ex-posicao").value;
          const sample=size?DATA.slice(-size):DATA, counts=Array(26).fill(0);
          sample.forEach(ev=>{if(pos==="G5")ev.groups.forEach(g=>counts[g]++);else counts[ev.groups[Number(pos)-1]]++;});
          const den=sample.length*(pos==="G5"?5:1), query=$("ex-busca").value.trim().toLocaleLowerCase("pt-BR");
          let rows=Array.from({length:25},(_,i)=>({id:i+1,count:counts[i+1]}));
          if(query)rows=rows.filter(r=>String(r.id).padStart(2,"0").includes(query)||NAMES[r.id-1].toLocaleLowerCase("pt-BR").includes(query));
          const order=$("ex-ordem").value;
          rows.sort((a,b)=>order==="num"?a.id-b.id:order==="asc"?(a.count-b.count||a.id-b.id):(b.count-a.count||a.id-b.id));
          const max=Math.max(1,...rows.map(r=>r.count));
          const start=sample.length?sample[0].date+" "+sample[0].time:"—", end=sample.length?sample[sample.length-1].date+" "+sample[sample.length-1].time:"—";
          $("ex-resumo").textContent=sample.length+" sorteios completos · "+den+" observações · período "+start+" até "+end+
            (pos==="G5"?" · denominador agregado dos cinco prêmios":" · denominador da posição selecionada");
          $("ex-ranking").innerHTML=rows.map((r,i)=>{
            const pct=den?100*r.count/den:0, width=100*r.count/max;
            return '<div class=rank-row><span class=rank-pos>'+String(i+1).padStart(2,"0")+'</span>'+
              '<span class=rank-name>'+String(r.id).padStart(2,"0")+' '+EMOJI[r.id-1]+' '+NAMES[r.id-1]+'</span>'+
              '<span class=rank-bar><i style="width:'+width.toFixed(2)+'%"></i></span>'+
              '<span class=rank-value>'+r.count+' · '+pct.toFixed(2)+'%</span></div>';
          }).join('')||'<p class=n>Nenhum grupo corresponde à pesquisa.</p>';
        }
        ["ex-janela","ex-posicao","ex-ordem"].forEach(id=>$(id).addEventListener("change",render));
        $("ex-busca").addEventListener("input",render);render();
      })();
      </script>""".replace("__DATA__", payload)
    return sec("Explorador de dados · frequência por período e posição", body,
               "Frequência histórica é descritiva; não altera a probabilidade teórica de um sorteio independente.")


def secao_operacao(D):
    """Resumo humano dos logs append-only da coleta e das execuções."""
    op = D.get("operation", {}) or {}
    run = op.get("last_run")
    if run:
        status = "OK" if run.get("rc") == 0 else f"ERRO · código {run.get('rc')}"
        run_body = tab(["Última execução", "Modo", "Duração", "Resultado"],
                       [[E(run.get("at", "—")), E(run.get("mode", "—")),
                         f"{run.get('seconds', 0):.1f} s", E(status)]])
    else:
        run_body = "<p class=n>Sem registro de execução em data/runs.jsonl.</p>"
    rows = []
    for source in op.get("collections", []):
        result = source.get("result", "sem status")
        state = "SALVO" if result == "salvo" else "ATENÇÃO · " + result
        rows.append([E(source.get("name", "—")), E(source.get("date", "—")),
                     E(source.get("at", "—")), E(state),
                     f"{int(source.get('bytes', 0)):,}".replace(",", ".")])
    source_body = tab(["Fonte", "Data consultada", "Última tentativa", "Resultado", "Bytes"], rows) if rows else "<p class=n>Sem registros em COLETA_LOG.jsonl.</p>"
    bad = int(op.get("invalid_run_lines", 0)) + int(op.get("invalid_collection_lines", 0))
    note = ("Execução e coleta são verificações diferentes: uma rotina pode terminar corretamente "
            "mesmo que uma fonte individual tenha sido bloqueada ou pulada. "
            f"Linhas JSONL inválidas detectadas: {bad}. Os logs originais permanecem preservados.")
    return sec("Operação · execuções e últimas tentativas de coleta",
               "<h3>Rotina</h3>" + run_body + "<h3>Fontes</h3>" + source_body, note)



def secao_mapa_propagacao(st):
    data = dados_mapa_propagacao(st)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    pred_names = {
        "freq_all_v1": "Frequência geral", "freq_recent20_v1": "Frequência recente",
        "gap_v1": "Atraso (gap)", "repeat_prev_v1": "Repete anterior",
    }
    names_json = json.dumps(pred_names, ensure_ascii=False)
    body = """
      <p class=n>Quatro linhas independentes: frequência geral, frequência recente, atraso e repetição.
      A força é o número de linhas em que cada grupo aparece entre os seis mais selecionados.
      Base: previsões BACKTEST pontuadas, k=3, com os quatro métodos presentes no mesmo sorteio.</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin:10px 0">
        <label>Alvo <select id=mp-alvo><option value=G1>G1 · 1º prêmio</option><option value=G5>G5 · 5 prêmios</option></select></label>
        <label style="min-width:240px;flex:1">Janela móvel: <b id=mp-janela-valor>40</b> sorteios<input id=mp-janela type=range min=10 max=120 step=1 value=40 style="width:100%;accent-color:#2563eb"><small class=n>Escolha qualquer janela de 10 até o máximo disponível (limite visual de 120).</small></label>
      </div>
      <div id=mp-resumo class=g></div>
      <div style="font-weight:700;margin:14px 0 6px">Ranking atual de força (0 a 4 linhas fortes)</div>
      <div id=mp-ranking></div>
            <div style="font-weight:700;margin:16px 0 6px">Teste da hipótese de propagação</div>
      <div id=mp-transicoes></div>
      <p class=n>“Linha forte” significa estar entre os seis mais selecionados por uma estratégia na janela. A aproximação compara perfis em janelas consecutivas, mantendo como referência o perfil do grupo acima no ranking anterior. É uma associação descritiva, não causalidade nem previsão garantida. BACKTEST não substitui validação fora da amostra.</p>
      <script>
      (function(){
        const DATA=__PAYLOAD__, NAMES=__NAMES__;
        const $=id=>document.getElementById(id);
        const bichos=__BICHOS__;
        const colors=["#2563eb","#0f9d78","#d97706","#8b5cf6"];
        const fmt=x=>x==null?"—":(100*x).toFixed(1)+"%";
        const esc=s=>String(s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});
        function chart(g,series){
          const W=560,H=170,L=36,R=10,T=12,B=28,n=Math.max(1,series.length);
          const X=i=>L+i*(W-L-R)/Math.max(1,n-1),Y=v=>T+(1-Math.max(0,Math.min(1,v)))*(H-T-B);
          let s="";
          for(let q=0;q<=4;q++){const y=Y(q/4);s+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+y+'" y2="'+y+'" stroke="#e5e7eb"/><text x="'+(L-6)+'" y="'+(y+3)+'" text-anchor="end" font-size="9" fill="#667085">'+(q*25)+'%</text>';}
          series.forEach((arr,j)=>{const pts=arr.map((v,i)=>X(i)+","+Y(v)).join(" ");s+='<polyline points="'+pts+'" fill="none" stroke="'+colors[j]+'" stroke-width="2.4" stroke-linejoin="round"/>';});
          const legend=Object.keys(NAMES).map((k,j)=>'<span style="display:inline-flex;align-items:center;gap:4px;margin:0 9px 4px 0;font-size:11px"><i style="width:15px;height:3px;background:'+colors[j]+';display:inline-block"></i>'+esc(NAMES[k])+'</span>').join("");
          return '<div style="border:1px solid #e4e7ec;border-radius:8px;padding:10px;margin:10px 0"><b>'+String(g).padStart(2,"0")+' '+esc(bichos[g-1])+'</b><div>'+legend+'</div><svg viewBox="0 0 '+W+' '+H+'" style="width:100%;height:auto">'+s+'</svg><small class=n>Taxa de inclusão nas previsões por estratégia, em janelas móveis.</small></div>';
        }
        function render(){
          const target=$("mp-alvo").value,size=Number($("mp-janela").value),d=DATA.targets[target],w=d.windows[String(size)];
           $("mp-janela-valor").textContent=size;
          if(!w||!w.available){
            $("mp-resumo").innerHTML="";$("mp-ranking").innerHTML="<p>Dados insuficientes: "+d.n+" sorteios completos com os quatro métodos. Necessários: "+size+".</p>";
            $("mp-transicoes").innerHTML="";return;
          }
          const top=w.rank.slice(0,2);
          $("mp-resumo").innerHTML=[["Sorteios completos",d.n],["Janela analisada",size],["Linhas fortes do líder",top[0].strong+"/4"]].map(x=>'<div class=k><span>'+x[0]+'</span><b>'+x[1]+'</b></div>').join("");
          $("mp-ranking").innerHTML='<div class=n>0 a 4 = em quantos dos quatro métodos o grupo ficou entre os seis mais selecionados. Não é probabilidade nem quantidade de vezes que saiu.</div><div style="overflow-x:auto"><table><thead><tr><th>Pos.</th><th>Grupo</th><th>Força</th><th>Métodos que selecionaram</th><th>Média de inclusão</th></tr></thead><tbody>'+
            w.rank.slice(0,10).map((r,i)=>'<tr><td>'+(i+1)+'</td><td>'+String(r.id).padStart(2,"0")+' '+esc(bichos[r.id-1])+'</td><td><b>'+r.strong+'/4</b></td><td>'+r.methods.map(x=>esc(NAMES[x])).join(", ")+'</td><td>'+fmt(r.total/4)+'</td></tr>').join("")+'</tbody></table></div>';
          const a=w.transitions.second_to_first;
          $("mp-transicoes").innerHTML='<div class=g><div class=k><span>Perfil do 2º grupo aproximou-se do 1º</span><b>'+fmt(a.rate)+'</b><span>'+a.improved+'/'+a.tested+' transições</span></div></div>';
        }
        $("mp-alvo").addEventListener("change",()=>{
          document.dispatchEvent(new CustomEvent("orbit-target-change",{detail:$("mp-alvo").value}));
        });
        document.addEventListener("orbit-target-change",e=>{
          if(e.detail==="G1"||e.detail==="G5"){
            $("mp-alvo").value=e.detail;
            syncWindow();
          }
        });
        function syncWindow(){
          const d=DATA.targets[$("mp-alvo").value],slider=$("mp-janela"),max=Math.min(d.n,120);
          slider.max=String(Math.max(10,max));slider.disabled=max<10;
          if(max>=10&&Number(slider.value)>max)slider.value=String(max);
          if(max<10)slider.value="10";
          render();
        }
        $("mp-janela").addEventListener("input",render);
        syncWindow();
      })();
      </script>"""
    body = body.replace("__PAYLOAD__", payload).replace("__NAMES__", names_json)
    body = body.replace("__BICHOS__", json.dumps(B, ensure_ascii=False))
    return sec("Mapa de propagação de força | hipótese experimental", body)



def secao_comparador(st):
    """Comparacao estritamente pareada: exatamente dois grupos por analise, no universo G5."""
    data = {"G1": comparar_grupos(st, "G1"), "G5": comparar_grupos(st, "G5")}
    if not data["G5"]["n"]:
        return sec("Comparador pareado de dois grupos",
                   "<p>Sem sorteios completos e sem conflitos para comparar.</p>")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    opts = "".join(
        f'<option value="{g}">{g:02d} - {E(B[g-1])}</option>'
        for g in range(1, 26)
    )
    body = f"""
      <p class=n><b>Como ler:</b> A é a referência; B é o grupo comparado. G5 verifica se B aparece em qualquer dos cinco prêmios quando A aparece em algum deles, comparando com sorteios sem A. G1 verifica se B aparece do 2º ao 5º prêmio quando A saiu no 1º, comparando com sorteios em que A não saiu no 1º. Cada análise usa exatamente dois grupos. São associações históricas, não chances do próximo sorteio.</p>
      <div class=g>
        <label>Universo <select id=par-alvo><option value=G5>G5 · cinco prêmios</option><option value=G1>G1 · 1º contra 2º–5º</option></select></label>
        <label>Grupo A (referencia)
          <select id=par-a style="padding:8px;margin:8px 0;max-width:100%;font:inherit">{opts}</select>
        </label>
        <label>Grupo B (comparado)
          <select id=par-b style="padding:8px;margin:8px 0;max-width:100%;font:inherit">{opts.replace(' selected','')}</select>
        </label>
      </div>
      <div id=par-resumo class=g></div>
      <details><summary>Ver gráfico de comparação (detalhe opcional)</summary><div id=par-grafico style="margin:12px 0"></div></details>
      <div id=par-matriz style="overflow-x:auto;margin-top:10px"></div>
      <p class=n id=par-nota></p>
      <script>
      (function(){{
        const DATA={payload};
        let CURRENT=DATA.G5;
        const TARGET=document.getElementById('par-alvo');
        const A=document.getElementById('par-a'), B=document.getElementById('par-b');
        const resumo=document.getElementById('par-resumo');
        const matriz=document.getElementById('par-matriz');
        const grafico=document.getElementById('par-grafico');
        const nota=document.getElementById('par-nota');
        const pct=x=>x===null||x===undefined?'—':(100*x).toFixed(1)+'%';
        const pp=x=>x===null||x===undefined?'—':(x>0?'+':'')+(100*x).toFixed(1)+' p.p.';
        const wilson=(h,n)=>{{
          if(!n)return null;
          const z=1.96,p=h/n,d=1+z*z/n,c=p+z*z/(2*n);
          const a=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n));
          return [(c-a)/d,(c+a)/d];
        }};
        function card(label,value,sub){{
          return '<div class=k><span>'+label+'</span><b>'+value+'</b><span>'+sub+'</span></div>';
        }}
        function draw(){{
          if(A.value===B.value){{
            const alt=CURRENT.groups.find(x=>String(x.id)!==A.value);
            if(alt)B.value=String(alt.id);
          }}
          const ga=CURRENT.groups.find(x=>x.id===Number(A.value));
          const rb=ga&&ga.rows.find(x=>x.id===Number(B.value));
          if(!ga||!rb){{resumo.innerHTML='';grafico.innerHTML='';matriz.innerHTML='';nota.textContent='Par sem dados.';return;}}
          const n=CURRENT.n,both=rb.both,aOnly=ga.count-both,bOnly=rb.count-both;
          const neither=n-ga.count-rb.count+both;
          const ciA=wilson(both,ga.count),ciNot=wilson(bOnly,n-ga.count);
          const ci=(x)=>x?'IC95% '+pct(x[0])+' a '+pct(x[1]):'IC95% indisponivel';
          const chartRows=ga.rows.filter(r=>r.id!==ga.id&&r.cond_a!==null)
            .sort((x,y)=>(y.cond_a??-1)-(x.cond_a??-1)).slice(0,10);
          const maxBar=Math.max(0.01,...chartRows.flatMap(r=>[r.cond_a||0,r.cond_not||0]));
          grafico.innerHTML='<div style="font-weight:700;margin:8px 0">Coocorrência por grupo quando A é referência</div>'+
            '<div style="font-size:11px;color:#667085;margin-bottom:8px">Azul: P(B | A). Cinza: P(B | não A). Top 10 por P(B | A); valores históricos.</div>'+
            chartRows.map(r=>{{
              const chosen=r.id===Number(B.value),name=String(r.id).padStart(2,'0')+' '+r.name;
              return '<div style="margin:7px 0;padding:6px;border-radius:7px;background:'+(chosen?'rgba(37,99,235,.08)':'transparent')+'">'+
                '<div style="display:flex;justify-content:space-between;gap:8px;font-size:12px"><b>'+name+'</b><span>'+pct(r.cond_a)+' / '+pct(r.cond_not)+'</span></div>'+
                '<div style="display:grid;grid-template-columns:1fr 1fr;gap:5px;margin-top:4px">'+
                '<div style="height:8px;background:#e5e7eb;border-radius:8px;overflow:hidden"><div style="height:8px;width:'+(100*r.cond_a)+'%;background:#2563eb"></div></div>'+
                '<div style="height:8px;background:#e5e7eb;border-radius:8px;overflow:hidden"><div style="height:8px;width:'+(100*(r.cond_not||0))+'%;background:#94a3b8"></div></div>'+
                '</div></div>';
            }}).join('');
          const signal=rb.delta===null?'sem denominador':(rb.delta>0?'associacao positiva observada':(rb.delta<0?'associacao negativa observada':'sem diferenca observada'));
          resumo.innerHTML=[
            card('Sorteios validos',String(n),'mesmo universo para todo o par'),
            card('P(A) historica',pct(ga.rate),ga.count+' ocorrencias de A'),
            card('P(B) historica',pct(rb.rate),rb.count+' ocorrencias de B'),
            card('P(A e B) conjunta',pct(rb.joint),both+' sorteios com os dois'),
            card('P(B | A)',pct(rb.cond_a),'Denominador: '+ga.count+' sorteios com A; '+ci(ciA)),
            card('P(B | nao A)',pct(rb.cond_not),'Denominador: '+(n-ga.count)+' sorteios sem A; '+ci(ciNot)),
            card('Diferenca condicional',pp(rb.delta),signal),
            card('Phi',rb.phi===null?'—':rb.phi.toFixed(3),'associacao entre -1 e +1')
          ].join('');
          matriz.innerHTML='<p><b>Tabela de conferência:</b> a linha A presente é o denominador de P(B | A); a linha A ausente é o denominador de P(B | não A).</p><table><thead><tr><th>Condição do grupo A</th><th>B presente</th><th>B ausente</th><th>Total (denominador)</th></tr></thead><tbody>'+
            '<tr><td>Grupo A presente</td><td><b>'+both+'</b></td><td>'+aOnly+'</td><td>'+ga.count+'</td></tr>'+
            '<tr><td>Grupo A ausente</td><td>'+bOnly+'</td><td>'+neither+'</td><td>'+(n-ga.count)+'</td></tr>'+
            '<tr><td>Total</td><td>'+(both+bOnly)+'</td><td>'+(aOnly+neither)+'</td><td>'+n+'</td></tr>'+
            '</tbody></table>';
          nota.textContent='Par analisado: '+String(ga.id).padStart(2,'0')+' '+ga.name+
            ' × '+String(rb.id).padStart(2,'0')+' '+rb.name+
            '. A mudanca de qualquer seletor recalcula os indicadores usando os mesmos '+n+
            ' sorteios validos no universo '+TARGET.value+'. Intervalos de Wilson sao descritivos; nao corrigem vies de selecao ou dependencia temporal.';
        }}
        function updateTarget(emit=true){{
          CURRENT=DATA[TARGET.value];
          const groups=CURRENT.groups;
          const oldA=Number(A.value)||8,oldB=Number(B.value)||15;
          A.innerHTML=groups.map(g=>'<option value="'+g.id+'">'+String(g.id).padStart(2,'0')+' - '+g.name+'</option>').join('');
          B.innerHTML=A.innerHTML;
          A.value=String(oldA);B.value=String(oldB);
          if(A.value===B.value)B.value=String(groups.find(g=>g.id!==Number(A.value))?.id||15);
          draw();
          if(emit)document.dispatchEvent(new CustomEvent('orbit-target-change',{{detail:TARGET.value}}));
        }}
        TARGET.addEventListener('change',()=>updateTarget(true));
        document.addEventListener('orbit-target-change',e=>{{
          if((e.detail==='G1'||e.detail==='G5')&&TARGET.value!==e.detail){{
            TARGET.value=e.detail;updateTarget(false);
          }}
        }});
        A.addEventListener('change',draw);B.addEventListener('change',draw);updateTarget();
      }})();
      </script>"""
    return sec("Probabilidades historicas | comparacao pareada A x B", body)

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


def secao_resultados_bancas(st, hoje):
    """Resultados por banca e sorteio, com filtros client-side; somente observacoes limpas."""
    draws = {}
    for banca, d, h, p, grupo in st.execute(
        "SELECT banca,draw_date,draw_time,position,MIN(grupo) FROM v_clean_results "
        "GROUP BY banca,draw_date,draw_time,position "
        "HAVING COUNT(DISTINCT milhar)=1 AND COUNT(DISTINCT grupo)=1 "
        "ORDER BY draw_date DESC,draw_time DESC,banca,position"
    ):
        key = (str(banca), str(d), str(h))
        draws.setdefault(key, {})[int(p)] = int(grupo)
    rows = []
    for (banca, d, h), pos in sorted(draws.items(), key=lambda x: (x[0][1], x[0][2], x[0][0]), reverse=True):
        if not any(1 <= g <= 25 for g in pos.values()):
            continue
        rows.append({
            "banca": banca, "date": d, "time": h,
            "weekday": date.fromisoformat(d).weekday(),
            "day": int(d[8:10]),
            "groups": [pos.get(i) for i in range(1, 6)]
        })
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    weekdays = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira",
                "Sexta-feira", "Sábado", "Domingo"]
    body = """
      <p class=n>Resultados observados por banca. Cada linha reúne os cinco prêmios do mesmo sorteio.
      Registros em quarentena ou com posição ambígua não entram nesta tabela.</p>
      <div class=g>
        <label>Banca <select id=rb-banca><option value="">Todas as bancas</option></select></label>
        <label>Data <select id=rb-data><option value="">Data mais recente disponível</option></select></label>
        <label>Dia da semana <select id=rb-semana><option value="">Todos</option></select></label>
        <label>Dia do mês <select id=rb-dia><option value="">Todos</option></select></label>
        <label>Prêmio <select id=rb-premio><option value="0">Todos · 1º ao 5º</option><option value="1">1º prêmio</option><option value="2">2º prêmio</option><option value="3">3º prêmio</option><option value="4">4º prêmio</option><option value="5">5º prêmio</option></select></label>
      </div>
      <div id=rb-status class=n></div>
      <div id=rb-tabela style="overflow-x:auto"></div>
      <script>
      (function(){
        const DATA=__DATA__, DAYS=__DAYS__, TODAY="__TODAY__";
        const $=id=>document.getElementById(id);
        const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
        const dates=[...new Set(DATA.map(x=>x.date))].sort().reverse();
        const banks=[...new Set(DATA.map(x=>x.banca))].sort();
        banks.forEach(x=>$("rb-banca").insertAdjacentHTML("beforeend",'<option value="'+esc(x)+'">'+esc(x)+'</option>'));
        dates.forEach(x=>$("rb-data").insertAdjacentHTML("beforeend",'<option value="'+x+'">'+x.split("-").reverse().join("/")+'</option>'));
        DAYS.forEach((x,i)=>$("rb-semana").insertAdjacentHTML("beforeend",'<option value="'+i+'">'+x+'</option>'));
        for(let i=1;i<=31;i++)$("rb-dia").insertAdjacentHTML("beforeend",'<option value="'+i+'">'+String(i).padStart(2,"0")+'</option>');
        function render(){
          const bank=$("rb-banca").value, day=$("rb-data").value, week=$("rb-semana").value,
                monthDay=$("rb-dia").value, prize=Number($("rb-premio").value);
          let rows=DATA.filter(r=>(!bank||r.banca===bank)&&(!day||r.date===day)&&
            (week===""||String(r.weekday)===week)&&(!monthDay||String(r.day)===monthDay));
          if(!day){
            const latest={};
            rows.forEach(r=>{const stamp=r.date+" "+r.time;if(!latest[r.banca]||stamp>latest[r.banca])latest[r.banca]=stamp;});
            rows=rows.filter(r=>r.date+" "+r.time===latest[r.banca]);
          }
          rows.sort((a,b)=>(b.date+b.time+b.banca).localeCompare(a.date+a.time+a.banca));
          $("rb-status").textContent=rows.length+" sorteio(s) encontrados · "+(day||"último resultado disponível de cada banca")+
            ". Posições sem resultado aparecem como —; isso não significa prêmio zero.";
          if(!rows.length){$("rb-tabela").innerHTML='<p class=n>Nenhum resultado observado para esses filtros. Confira a data de atualização e a cobertura da coleta.</p>';return;}
          const heads=prize?[String(prize)+"º prêmio"]:["1º prêmio","2º prêmio","3º prêmio","4º prêmio","5º prêmio"];
          $("rb-tabela").innerHTML='<table><thead><tr><th>Banca</th><th>Data</th><th>Hora</th>'+
            heads.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+
            rows.map(r=>'<tr><td>'+esc(r.banca)+'</td><td>'+r.date.split("-").reverse().join("/")+'</td><td>'+esc(r.time)+'</td>'+
              (prize?[r.groups[prize-1]]:r.groups).map(g=>'<td><b>'+(g?String(g).padStart(2,"0")+' '+['🦩','🦅','🫏','🦋','🐕','🐐','🐏','🐪','🐍','🐇','🐎','🐘','🐓','🐈','🐊','🦁','🐒','🐖','🦚','🦃','🐂','🐅','🐻','🦌','🐄'][g-1]:'—')+'</b></td>').join('')+'</tr>').join('')+'</tbody></table>';
        }
        ["rb-banca","rb-data","rb-semana","rb-dia","rb-premio"].forEach(id=>$(id).addEventListener("change",render));
        render();
      })();
      </script>""".replace("__DATA__", payload).replace("__DAYS__", json.dumps(weekdays, ensure_ascii=False)).replace("__TODAY__", hoje)
    return sec("Resultados mais recentes por banca · cinco prêmios", body)

def render(D, raiz, g_h1, g_dias, g_horas):
    hoje = D["generated"].strftime("%Y-%m-%d")
    lab = sqlite3.connect(f"file:{raiz}/data/lab/lab.db?mode=ro", uri=True)
    st = sqlite3.connect(f"file:{raiz}/data/store/data.db?mode=ro", uri=True)
    sorteios = {}
    for d, t, p, m in st.execute(
            "SELECT draw_date,draw_time,position,MIN(grupo) FROM v_clean_results "
            "GROUP BY draw_date,draw_time,position HAVING COUNT(DISTINCT milhar)=1 AND COUNT(DISTINCT grupo)=1"):
        sorteios.setdefault((d, t), {})[p] = m
    comp = sorted(k for k, v in sorteios.items() if sorted(v) == [1, 2, 3, 4, 5])
    ultimo = f"{comp[-1][0][8:]}/{comp[-1][0][5:7]} {comp[-1][1]}" if comp else "sem dados"
    acertos, dia = [], []
    for d, s, pr, tg, picks, actual, hit in lab.execute("""SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.picks,o.actual,o.hit
        FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' ORDER BY p.draw_date,p.draw_slot,p.predictor,p.target"""):
        esc = json.loads(picks)
        if d == hoje:
            estado = "aguardando" if hit is None else ("<span class=ok>acertou</span>" if hit else "<span class=no>errou</span>")
            dia.append((s, E(pr), tg, grupos_curto(esc), estado))
        if hit is None:
            continue
        if hit:
            a = json.loads(actual)
            acertos.append((f"{d[8:]}/{d[5:7]} {s}", E(pr), tg, nomes(sorted(set(esc) & set(a[:1] if tg == "G1" else a)))))
    linhas, ic_rows, acima = [], [], 0
    for i, s in enumerate(D["strategies"]):
        n, h, p0 = s["n"], s["hits"], s["p0"]
        if not n:
            continue
        lo, hi = wilson(h, n)
        sinal = n >= 30 and s["pa"] < 0.05
        acima += sinal
        nome = E(f"{s['predictor']} {s['target']}")
        linhas.append((nome, n, h, f"{p0 * n:.1f}", f"{100 * h / n:.1f}%", f"{100 * lo:.1f} a {100 * hi:.1f}%", f"{100 * p0:.1f}%",
                       f"{100 * (h / n - p0):+.1f}", "-" if s["bt_rate"] is None else f"{100 * s['bt_rate']:.1f}%",
                       f"{s['pv']:.3f}", f"{s['pa']:.3f}", E(s["reading"])))
        ic_rows.append((nome, n, h, f"{100*h/n:.1f}%", f"{100*lo:.1f}% a {100*hi:.1f}%",
                        f"{100*p0:.1f}%", f"{p0*n:.1f}", f"{100*(h/n-p0):+.1f} p.p."))
    pend = lab.execute("""SELECT p.draw_date,p.draw_slot,COUNT(*) FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id
        WHERE p.mode='LIVE' AND o.pred_id IS NULL GROUP BY 1,2 ORDER BY 1,2""").fetchall()
    pend_status = []
    try:
        import calendario
    except Exception:
        calendario = None
    for d, t, q in pend:
        npos = len(sorteios.get((d, t), {}))
        if calendario is not None and not calendario.existe(d, t):
            estado = "slot bloqueado no calendario; nao realocar automaticamente"
        elif npos == 5:
            estado = "resultado completo coletado; conferir vinculo com outcome"
        elif npos:
            estado = f"resultado parcial: {npos}/5 posicoes; revisar coleta"
        else:
            estado = "slot nao bloqueado pelas regras atuais, mas sem resultado observado; conferir horario e fontes"
        pend_status.append((f"{d[8:]}/{d[5:7]}", t, q, E(estado)))
    res = [(f"{d[8:]}/{d[5:7]} {t}", *[f"{sorteios[(d, t)][i]:02d} {EMOJI[sorteios[(d, t)][i]-1]}" for i in range(1, 6)]) for d, t in comp[-12:][::-1]]
    hoje_slots = sorted((k, v) for k, v in sorteios.items() if k[0] == hoje)
    hoje_rows = []
    for (d, t), pos in hoje_slots:
        qtd = len(pos)
        estado = "Completo" if qtd == 5 else f"Parcial · {qtd}/5"
        valores = [f"{pos[i]:02d} {EMOJI[pos[i]-1]}" if i in pos else "—" for i in range(1, 6)]
        hoje_rows.append([t, *valores, estado])
    hoje_table = tab(["Horário observado", "1º", "2º", "3º", "4º", "5º", "Situação"], hoje_rows)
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
    nav = '<nav aria-label="Navegação do painel"><a href="#hoje">Hoje</a><a href="#h1">H1</a><a href="#rankings">Rankings</a><a href="#estrategias">Estratégias</a><a href="#propagacao">Propagação</a><a href="#operacao">Operação</a><a href="#auditoria">Auditoria</a></nav>'
    hoje_secao = (
        sec("Resultados de hoje · grupos 01–25", hoje_table,
            "Somente resultados observados e limpos do dia. Parcial significa que nem todas as cinco posições foram observadas.")
        + sec("Palpites de hoje · grupos 01–25",
            tab(["Horário-alvo", "Estratégia", "Alvo", "Grupos", "Situação"], dia),
            "Palpites registrados antes do horário-alvo. Sem resultado confirmado, o palpite permanece aguardando; não é contado como erro.")
    )
    partes = [f"<header><h1>PT-RIO ORBIT</h1><p class=sub>Central de monitoramento e inteligência · posição em {D['generated'].strftime('%d/%m/%Y %H:%M')} (Brasília)</p>"
              f"<p><span class=tag>PAINEL EXPERIMENTAL</span> <span class=tag>Integridade {'OK' if ok else 'REVISAR'}</span></p>"
              f"<p><b>{E(veredito)}</b></p></header>",
        nav,
        '<div class="g">' + "".join(f'<div class=k><span>{a}</span><b>{b}</b><span>{c}</span></div>' for a, b, c in kpis) + '</div>',
        '<div id="hoje"></div>' + hoje_secao,
        '<div id="h1"></div>' + sec("H1 · Gap · G1 · seleção de 3 grupos", g_h1,
            "Azul: taxa acumulada de acertos. Vermelho tracejado: -log10(p). Referência cinza: acaso; linha vermelha: p=0,05. Meta planejada: n=250. O gráfico não representa três grupos comparados."),
        '<div id="estrategias"></div>' + sec("Desempenho das estratégias ao vivo", tab(["Combinação", "n", "Acertos", "Esperado", "Taxa", "IC 95%", "Acaso", "Dif. p.p.", "Backtest", "p", "p ajustado", "Leitura"], linhas),
            "p ajustado por Bonferroni. Amostras pequenas devem ser interpretadas com cautela."),
        detalhe("Intervalo de confiança versus acaso", tab(["Combinação", "n", "Acertos", "Taxa observada", "IC95% Wilson", "Taxa de acaso", "Acertos esperados", "Diferença"], ic_rows),
            "Barra azul: IC95%; ponto: taxa observada; marca vermelha: taxa de acaso."),
        secao_top_shot(st, 50),
        '<div id="rankings"></div>' + secao_frequencia_posicional(st, 107),
        secao_explorador(st),
        '<div id="resultados-bancas"></div>' + secao_resultados_bancas(st, hoje),
        '<div id="propagacao"></div>' + secao_mapa_propagacao(lab),
        '<div id="operacao"></div>' + secao_operacao(D),
        '<div id="operacao"></div>' + dobra("Últimos resultados · grupos 01–25", tab(["Sorteio", "1º", "2º", "3º", "4º", "5º"], res)),
        sec("Cobertura por hora", calor(sorteios), "Cada célula representa posições observadas no sorteio; 5 = completo."),
        dobra("Fontes e cobertura independente", tab(["Fonte", "Páginas", "Registros", "De", "Até", "Sozinha"], [(E(k), *[E(str(v)) for v in t], au["unica"].get(k, 0)) for k, t in D["sources"].items()]),
            "Fonte única indica ausência de confirmação independente, não divergência por si só."),
        dobra("Palpites pendentes · diagnóstico de horário", tab(["Data", "Hora", "Quantidade", "Situação"], pend_status),
            "O calendário contém exceções conhecidas, não uma grade completa. Slot sem bloqueio não confirma que houve sorteio. Nenhum palpite é realocado ou pontuado automaticamente."),
        '<div id="auditoria"></div>' + sec("Alertas e auditoria", "<ol>" + "".join(f"<li>{E(a)}</li>" for a in D["alerts"]) + "</ol>"),
        dobra("Perguntas para revisão técnica", "<ol>" + "".join(f"<li>{E(q)}</li>" for q in D["questions"]) + "</ol>"),
        "<footer>PT-RIO ORBIT · leitura humana, pesquisa e revisão · não é recomendação de aposta</footer>"]
    lab.close()
    st.close()
    return ("<!doctype html><html lang=pt-BR><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>PT-RIO ORBIT - Painel</title><style>{CSS}</style></head><body><main>{''.join(partes)}</main></body></html>")
