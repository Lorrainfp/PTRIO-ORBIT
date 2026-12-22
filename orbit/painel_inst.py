"""Painel institucional. Recebe os dados de dashboard.collect e le os bancos em modo ro."""
import hashlib, html, json, math, os, sqlite3
from datetime import date, datetime
E = html.escape
try:
    from grupos import BICHOS, EMOJIS, group_emoji, group_label
except ImportError:
    from orbit.grupos import BICHOS, EMOJIS, group_emoji, group_label
B = list(BICHOS)
EMOJI = EMOJIS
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
.rank-list{display:grid;gap:7px}.rank-row{display:grid;grid-template-columns:34px minmax(105px,1fr) minmax(70px,2fr) 78px;gap:9px;align-items:center;padding:7px 9px;border-radius:10px}.rank-row:nth-child(even){background:var(--surface-2)}.rank-pos{color:var(--muted);font-size:12px}.rank-name{font-weight:650}.rank-bar{height:9px;border-radius:99px;background:var(--line);overflow:hidden}.rank-bar>i{display:block;height:100%;border-radius:99px;background:var(--accent)}.rank-value{text-align:right;font-size:12px;font-variant-numeric:tabular-nums;color:var(--muted)}
.today-grid{display:grid;grid-template-columns:1fr;gap:12px}.today-box{border:1px solid var(--line);border-radius:13px;padding:14px;background:var(--surface-2)}.animal{font-weight:700;white-space:normal}
.today-picks-list{display:grid;gap:10px}.today-slot{border:1px solid var(--line);border-radius:13px;padding:12px;background:var(--surface-2)}
.today-slot-head{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:9px}
.today-slot-head>b{font-size:18px;letter-spacing:-.02em}.today-slot-head>span,.today-target-head>span{font-size:10px;color:var(--muted)}
.today-target{margin-top:8px}.today-target-head{display:flex;align-items:center;gap:8px;margin-bottom:5px}
.today-target-head>b{font-size:11px;padding:2px 7px;border-radius:6px;background:var(--line)}
.today-strategy{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:9px 8px;border-top:1px solid var(--line)}
.today-strategy-main{display:flex;flex-direction:column;gap:3px;min-width:0}.today-strategy-main>b{font-size:12px}
.today-picks{font-size:14px;font-weight:750;letter-spacing:.02em}.today-status{font-size:10px;color:var(--muted)}
.today-rate{flex:0 0 auto;text-align:right;display:flex;flex-direction:column;gap:1px}
.today-rate>b{font-size:12px;color:var(--accent);font-variant-numeric:tabular-nums}.today-rate>span{font-size:9px;color:var(--muted)}
@media(max-width:600px){.today-slot{padding:10px}.today-strategy{padding:8px 4px}.today-picks{font-size:13px}}
nav{display:flex;gap:7px;flex-wrap:wrap;margin:14px 0}nav a{font-size:12px;text-decoration:none;font-weight:650;color:var(--fg);background:var(--surface);border:1px solid var(--line);padding:8px 12px;border-radius:999px}nav a:hover{border-color:var(--accent)}
footer{padding:22px 6px;color:var(--muted);font-size:12px;text-align:center}
@media(max-width:600px){main{padding:12px 10px 32px}header{padding:20px 17px;border-radius:16px}section{padding:15px;border-radius:14px}.g{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.k{padding:11px}.k span{font-size:11px}table{font-size:12px}td,th{padding:8px 7px}.rank-row{grid-template-columns:25px minmax(92px,1fr) minmax(45px,1fr) 64px;gap:6px;padding:6px 4px}.rank-name{font-size:12px}.rank-value{font-size:11px}}
@media print{body{background:#fff;color:#111}main{max-width:none;padding:0}header{box-shadow:none}section,.k{box-shadow:none;break-inside:avoid}nav{display:none}details>*{display:block!important}table{font-size:9px}th,td{padding:4px}}
"""

from painel_tema import CSS_DOCUMENTOS
CSS += CSS_DOCUMENTOS

def tab(cab, linhas):
    corpo = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in l) + "</tr>" for l in linhas)
    return ("<table><tr>" + "".join(f"<th>{c}</th>" for c in cab) + "</tr>" +
            (corpo or f"<tr><td colspan={len(cab)}>Sem registros</td></tr>") + "</table>")

def sec(titulo, corpo, nota=""):
    nota_html = f"<p class=n>{nota}</p>" if nota else ""
    return f"<section><details open><summary>{titulo}</summary>{corpo}{nota_html}</details></section>"

def dobra(titulo, corpo, nota=""):
    return sec(titulo, corpo, nota).replace("<details open>", "<details>", 1)


def detalhe(titulo, corpo, nota=""):
    return dobra(titulo, corpo, nota)

def wilson(h, n, z=1.96):
    p, d = h / n, 1 + z * z / n
    c, a = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - a) / d, (c + a) / d

def nomes(gs):
    return ", ".join(group_label(g) for g in gs if 1 <= int(g) <= 25)


def grupos_curto(gs):
    """Formato compacto para consulta humana: somente grupos 01–25 e emoji."""
    return " · ".join(f"{int(g):02d} {group_emoji(g)}" for g in gs if 1 <= int(g) <= 25)

def calor(sorteios):
    dias = sorted({d for d, _ in sorteios})[-14:]
    horas = sorted({t for d, t in sorteios if d in dias})
    cel = lambda n: f"<span class=ok>{n}</span>" if n == 5 else (f"<span class=no>{n}</span>" if n else "-")
    return tab(["Dia"] + horas, [[f"{d[8:]}/{d[5:7]}"] + [cel(len(sorteios.get((d, t), {}))) for t in horas] for d in dias])


def comparar_grupos(st, alvo="X5"):
    """Comparacao pareada. 1º prêmio: A na primeira posição x B nas posições 2..5. 1º ao 5º: ambos em qualquer das cinco posições."""
    if alvo not in ("G1", "X5"):
        raise ValueError("Alvo invalido: use G1 ou X5")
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
    """Perfis de quatro estrategias; G5 legado e exposto como 1º ao 5º."""
    preds = ("freq_all_v1", "freq_recent20_v1", "gap_v1", "repeat_prev_v1")
    by_target = {"G1": {}, "X5": {}}
    rows = st.execute(
        "SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.picks,o.actual "
        "FROM preds p JOIN outcomes o ON o.pred_id=p.id "
        "WHERE p.mode='BACKTEST' AND p.k=3 AND p.predictor IN (?,?,?,?) "
        "ORDER BY p.draw_date,p.draw_slot,p.predictor", preds
    ).fetchall()
    for d, h, pred, target, picks, actual in rows:
        mapped = {"G1": "G1", "G5": "X5"}.get(target)
        if mapped not in by_target or pred not in preds:
            continue
        slot = by_target[mapped].setdefault((d, h), {"picks": {}, "actual": None})
        try:
            pk = sorted({int(x) for x in json.loads(picks) if 1 <= int(x) <= 25})
            ac = sorted({int(x) for x in json.loads(actual) if 1 <= int(x) <= 25})
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        if len(pk) == 3 and ac:
            slot["picks"][pred] = pk
            slot["actual"] = ac
    result = {"predictors": list(preds), "targets": {}}
    for target in ("G1", "X5"):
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
    """Rankings completos de 01 a 25 por premio e no agregado 1º ao 5º."""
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
    contagens = {label: [0] * 26 for label in ("1º prêmio", "2º prêmio", "3º prêmio", "4º prêmio", "5º prêmio", "1º ao 5º")}
    for _, pos in amostra:
        for p in range(1, 6):
            contagens[f"{p}º prêmio"][pos[p]] += 1
            contagens["1º ao 5º"][pos[p]] += 1
    blocos = []
    for label, counts in contagens.items():
        den = n if label != "1º ao 5º" else n * 5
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
    nota = f"Janela dos últimos {janela} sorteios completos; usados {n}. Período: {inicio[0]} {inicio[1]} até {fim[0]} {fim[1]}. Cada prêmio individual usa n sorteios; 1º ao 5º usa n × 5 observações."
    return sec("Rankings de frequência dos bichos", "<p class=n>Selecione uma posição para abrir o ranking completo. Barras mostram a participação percentual dentro do denominador daquela visão.</p>" + "".join(blocos), nota)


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
        <label>Alvo <select id=mp-alvo><option value=G1>1º prêmio</option><option value=X5>1º ao 5º</option></select></label>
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
          if(e.detail==="G1"||e.detail==="X5"){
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
    data = {"G1": comparar_grupos(st, "G1"), "X5": comparar_grupos(st, "X5")}
    if not data["X5"]["n"]:
        return sec("Comparador pareado de dois grupos",
                   "<p>Sem sorteios completos e sem conflitos para comparar.</p>")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    opts = "".join(
        f'<option value="{g}">{g:02d} - {E(B[g-1])}</option>'
        for g in range(1, 26)
    )
    body = f"""
      <p class=n><b>Como ler:</b> A é a referência; B é o grupo comparado. 1º ao 5º verifica se B aparece em qualquer dos cinco prêmios quando A aparece em algum deles, comparando com sorteios sem A. 1º prêmio verifica se B aparece do 2º ao 5º prêmio quando A saiu no 1º, comparando com sorteios em que A não saiu no 1º. Cada análise usa exatamente dois grupos. São associações históricas, não chances do próximo sorteio.</p>
      <div class=g>
        <label>Universo <select id=par-alvo><option value=X5>1º ao 5º</option><option value=G1>1º prêmio · 1º contra 2º–5º</option></select></label>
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
        let CURRENT=DATA.X5;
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
          if((e.detail==='G1'||e.detail==='X5')&&TARGET.value!==e.detail){{
            TARGET.value=e.detail;updateTarget(false);
          }}
        }});
        A.addEventListener('change',draw);B.addEventListener('change',draw);updateTarget();
      }})();
      </script>"""
    return sec("Probabilidades historicas | comparacao pareada A x B", body)


def eventos_coocorrencia(st):
    """Sorteios completos por data e horário; conflitos não são escondidos."""
    eventos = {}
    query = (
        "SELECT draw_date,draw_time,position,MIN(grupo) "
        "FROM v_clean_results "
        "GROUP BY draw_date,draw_time,position "
        "HAVING COUNT(DISTINCT milhar)=1 AND COUNT(DISTINCT grupo)=1 "
        "ORDER BY draw_date,draw_time,position"
    )
    for dia, hora, posicao, grupo in st.execute(query):
        key = (str(dia), str(hora))
        eventos.setdefault(key, {})[int(posicao)] = int(grupo) if grupo is not None else None
    completos = []
    for (dia, hora), posicoes in sorted(eventos.items()):
        if sorted(posicoes) != [1, 2, 3, 4, 5]:
            continue
        grupos = [posicoes[p] for p in range(1, 6)]
        if all(g is not None and 1 <= int(g) <= 25 for g in grupos):
            completos.append({
                "date": dia, "time": hora,
                "positions": [int(posicoes[p]) for p in range(1, 6)],
                "groups": sorted(set(int(g) for g in grupos)),
            })
    return completos


def calcular_coocorrencia(eventos, grupo_a, quantidade, fim):
    """Calcula 24 pares A x B na janela de sorteios completos, com fim inclusivo."""
    grupo_a, quantidade, fim = int(grupo_a), int(quantidade), int(fim)
    if not 1 <= grupo_a <= 25:
        raise ValueError("grupo A deve estar entre 1 e 25")
    if quantidade < 1 or not eventos:
        raise ValueError("quantidade e eventos devem ser positivos")
    if not 1 <= fim <= len(eventos):
        raise ValueError("sorteio final fora da amostra")
    amostra = eventos[max(0, fim - quantidade):fim]
    n = len(amostra)
    a_count = sum(grupo_a in ev["groups"] for ev in amostra)
    linhas = []
    for b in range(1, 26):
        if b == grupo_a:
            continue
        b_count = sum(b in ev["groups"] for ev in amostra)
        ambos = sum(grupo_a in ev["groups"] and b in ev["groups"] for ev in amostra)
        sem_a = n - a_count
        cond_a = ambos / a_count if a_count else None
        cond_nao = (b_count - ambos) / sem_a if sem_a else None
        delta = cond_a - cond_nao if cond_a is not None and cond_nao is not None else None
        esperado = (a_count * b_count / n) if n else 0
        lift = ambos / esperado if esperado else None
        linhas.append({
            "id": b, "name": B[b - 1], "count": b_count, "both": ambos,
            "cond_a": cond_a, "cond_not": cond_nao, "delta": delta, "lift": lift,
        })
    linhas.sort(key=lambda x: (-x["both"], -(x["cond_a"] if x["cond_a"] is not None else -1),
                               -(x["delta"] if x["delta"] is not None else -2), x["id"]))
    return {
        "n": n, "a": grupo_a, "a_count": a_count,
        "start": amostra[0]["date"] + " " + amostra[0]["time"],
        "end": amostra[-1]["date"] + " " + amostra[-1]["time"],
        "rows": linhas,
    }


def secao_coocorrencia(st):
    """Comparação pareada com filtros visuais e combináveis."""
    eventos = eventos_coocorrencia(st)
    if not eventos:
        return sec("Coocorrência entre bichos · comparação pareada",
                   "<p>Não há sorteios completos e válidos suficientes para esta análise.</p>")
    payload = json.dumps(eventos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    opts = "".join(f'<option value="{g}">{g:02d} · {E(B[g-1])}</option>' for g in range(1, 26))
    hour_names = {
        "09:00": "PPT · 09h30", "11:00": "PTM · 11h30",
        "14:00": "PT · 14h30", "16:00": "PTV · 16h30",
        "18:00": "PTN · 18h20", "19:00": "PTN · 19h30 (sábado)",
        "21:00": "COR · 21h30",
    }
    # Só exibe horários com observações reais no histórico; não cria opções vazias.
    hours = sorted({ev["time"] for ev in eventos})
    weekday_names = ["domingo", "segunda-feira", "terça-feira", "quarta-feira",
                     "quinta-feira", "sexta-feira", "sábado"]
    prize_html = "".join(f'<label class="co-chip"><input type="checkbox" value="{i}"><span>{i}º</span></label>' for i in range(1, 6))
    hour_html = "".join(
        f'<label class="co-chip"><input type="checkbox" value="{E(x)}"><span>{E(hour_names.get(x, "Horário " + x))}</span></label>'
        for x in hours
    )
    week_html = "".join(
        f'<label class="co-chip"><input type="checkbox" value="{i}"><span>{name.title()}</span></label>'
        for i, name in enumerate(weekday_names)
    )
    month_html = "".join(f'<label class="co-day"><input type="checkbox" value="{i}"><span>{i:02d}</span></label>' for i in range(1, 32))
    body = f"""
      <p class=n>Escolha um bicho de referência. Cada linha compara esse bicho com apenas um dos outros 24. Combine posições dos prêmios, horários/apurações, dias da semana e dias do mês. Em cada grupo, deixar tudo desmarcado significa considerar todos. O intervalo percentual é cronológico e aplicado depois dos filtros: 0%–100% usa todo o histórico filtrado; 20%–100% começa no ponto de 20% da série e segue até o registro mais recente.</p>
      <div class="g co-controls">
        <label>Bicho de referência<select id=co-a>{opts}</select></label>
        <label>Início do histórico · 0% a 100%
          <input id=co-pct-inicio type=range min=0 max=100 step=1 value=0>
          <output id=co-pct-inicio-value>0%</output>
        </label>
        <label>Fim do histórico · 0% a 100%
          <input id=co-pct-fim type=range min=0 max=100 step=1 value=100>
          <output id=co-pct-fim-value>100%</output>
        </label>
        <div class="co-chip-group" id=co-premios>
          <div class="co-chip-head"><span>Posições dos prêmios</span><span><button type=button data-all>Todos</button><button type=button data-clear>Limpar</button></span></div>
          <div class=co-chips>{prize_html}</div>
        </div>
        <div class="co-chip-group" id=co-horas>
          <div class="co-chip-head"><span>Horários dos sorteios</span><span><button type=button data-all>Todos</button><button type=button data-clear>Limpar</button></span></div>
          <div class=co-chips>{hour_html}</div>
        </div>
        <div class="co-chip-group" id=co-semana>
          <div class="co-chip-head"><span>Dias da semana</span><span><button type=button data-all>Todos</button><button type=button data-clear>Limpar</button></span></div>
          <div class=co-chips>{week_html}</div>
        </div>
        <div class="co-chip-group co-month" id=co-mes>
          <div class="co-chip-head"><span>Dias do mês</span><span><button type=button data-all>Todos</button><button type=button data-clear>Limpar</button></span></div>
          <div class=co-calendar-grid>{month_html}</div>
        </div>
      </div>
      <div id=co-resumo class=g aria-live=polite></div>
      <div id=co-tabela style="overflow-x:auto"></div>
      <p class=n id=co-nota>Associação histórica não é previsão de resultado.</p>
      <style>
        .co-controls{{grid-template-columns:repeat(auto-fit,minmax(220px,1fr));align-items:start}}
        .co-controls>label{{display:flex;flex-direction:column;gap:7px;min-width:0;padding:10px;border:1px solid var(--line);border-radius:12px;background:var(--surface-2)}}
        .co-controls>label select,.co-controls>label input{{width:100%;min-width:0}}
        .co-controls output{{font-weight:750;color:var(--accent)}}
        .co-chip-group{{min-width:0;padding:10px;border:1px solid var(--line);border-radius:12px;background:var(--surface-2)}}
        .co-chip-head{{display:flex;align-items:center;justify-content:space-between;gap:6px;margin-bottom:9px;font-size:12px;font-weight:750}}
        .co-chip-head button{{padding:3px 7px;font-size:10px;border-radius:7px}}
        .co-chips{{display:flex;flex-wrap:wrap;gap:6px}}
        #co-semana .co-chips{{display:grid;grid-template-columns:repeat(auto-fit,minmax(112px,1fr))}}
        .co-chip span{{white-space:normal;text-align:center}}
        .co-chip,.co-day{{position:relative;display:inline-flex;cursor:pointer}}
        .co-chip input,.co-day input{{position:absolute;opacity:0;pointer-events:none}}
        .co-chip span{{display:inline-flex;align-items:center;justify-content:center;min-width:38px;padding:7px 9px;border:1px solid var(--line);border-radius:9px;background:var(--surface);color:var(--fg);font-size:12px;font-weight:700}}
        .co-day span{{display:flex;align-items:center;justify-content:center;aspect-ratio:1;min-width:34px;border:1px solid var(--line);border-radius:8px;background:var(--surface);font-size:11px;font-weight:650}}
        .co-chip input:checked+span,.co-day input:checked+span{{background:var(--accent);border-color:var(--accent);color:white}}
        .co-chip input:focus-visible+span,.co-day input:focus-visible+span{{outline:2px solid var(--accent);outline-offset:2px}}
        .co-calendar-grid{{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px}}
        #co-tabela table{{min-width:690px}}#co-tabela th,#co-tabela td{{white-space:nowrap}}
      </style>
      <script>
      (function(){{
        const DATA={payload}, A=document.getElementById('co-a');
        const START=document.getElementById('co-pct-inicio'), END=document.getElementById('co-pct-fim');
        const STARTVAL=document.getElementById('co-pct-inicio-value'), ENDVAL=document.getElementById('co-pct-fim-value');
        const PRIZES=document.getElementById('co-premios'), HOURS=document.getElementById('co-horas');
        const WEEK=document.getElementById('co-semana'), MONTH=document.getElementById('co-mes');
        const SUMMARY=document.getElementById('co-resumo'), TABLE=document.getElementById('co-tabela');
        const NOTE=document.getElementById('co-nota'), NAMES={json.dumps(B, ensure_ascii=False)};
        const pct=x=>x===null||x===undefined?'—':(100*x).toFixed(1)+'%';
        const pp=x=>x===null||x===undefined?'—':(100*x).toFixed(1)+' p.p.';
        const selected=s=>Array.from(s.querySelectorAll('input[type=checkbox]:checked')).map(o=>o.value);
        const weekday=e=>{{const [y,m,d]=e.date.split('-').map(Number);return new Date(y,m-1,d).getDay();}};
        function render(){{
          const prizes=selected(PRIZES), hours=selected(HOURS), weekdays=selected(WEEK), monthdays=selected(MONTH);
          const groupsOf=e=>e.positions.filter((g,i)=>!prizes.length||prizes.includes(String(i+1)));
          const filtered=DATA.filter(e=>
            (!prizes.length||groupsOf(e).length>0)&&
            (!hours.length||hours.includes(e.time))&&
            (!weekdays.length||weekdays.includes(String(weekday(e))))&&
            (!monthdays.length||monthdays.includes(String(Number(e.date.slice(8,10)))));
          const startPercent=Number(START.value), endPercent=Number(END.value);
          const startIndex=Math.floor(filtered.length*startPercent/100);
          const endIndex=Math.ceil(filtered.length*endPercent/100);
          const sample=filtered.slice(startIndex,endIndex), a=Number(A.value);
          STARTVAL.textContent=startPercent+'%';
          ENDVAL.textContent=endPercent+'%';
          
          if(!sample.length){{
            SUMMARY.innerHTML='<div class=k><span>Sorteios analisados</span><b>0</b><span>Selecione um percentual maior que zero ou ajuste os filtros.</span></div>';
            TABLE.innerHTML='';NOTE.textContent='Nenhuma observação foi incluída nesta amostra.';return;
          }}
          const aCount=sample.filter(x=>groupsOf(x).includes(a)).length, rows=[];
          for(let b=1;b<=25;b++){{
            if(b===a)continue;
            const bCount=sample.filter(x=>groupsOf(x).includes(b)).length;
            const both=sample.filter(x=>groupsOf(x).includes(a)&&groupsOf(x).includes(b)).length;
            const noA=sample.length-aCount, condA=aCount?both/aCount:null;
            const condNot=noA?(bCount-both)/noA:null;
            const delta=condA===null||condNot===null?null:condA-condNot;
            const expected=sample.length?aCount*bCount/sample.length:0;
            rows.push({{id:b,name:NAMES[b-1],count:bCount,both,condA,condNot,delta,lift:expected?both/expected:null}});
          }}
          rows.sort((x,y)=>y.both-x.both||
            (y.condA===null?-1:y.condA)-(x.condA===null?-1:x.condA)||
            (y.delta===null?-2:y.delta)-(x.delta===null?-2:x.delta)||x.id-y.id);
          const first=sample[0],last=sample[sample.length-1];
          SUMMARY.innerHTML=[
            '<div class=k><span>Sorteios analisados</span><b>'+sample.length+'</b><span>intervalo '+startPercent+'%–'+endPercent+'% do histórico filtrado</span></div>',
            '<div class=k><span>'+String(a).padStart(2,'0')+' '+NAMES[a-1]+' apareceu</span><b>'+aCount+'</b><span>'+pct(aCount/sample.length)+' dos sorteios</span></div>',
            '<div class=k><span>Filtros ativos</span><b>'+[prizes,hours,weekdays,monthdays].filter(x=>x.length).length+'</b><span>posição · horário · semana · dia do mês</span></div>'
          ].join('');
          TABLE.innerHTML='<table><thead><tr><th>Bicho comparado</th><th>B apareceu</th><th>A e B juntos</th><th>P(B | A)</th><th>P(B | não A)</th><th>Diferença</th><th>Lift</th></tr></thead><tbody>'+
            rows.map(r=>'<tr><td>'+String(r.id).padStart(2,'0')+' '+r.name+'</td><td>'+r.count+'/'+sample.length+'</td><td><b>'+r.both+'</b></td><td>'+pct(r.condA)+'</td><td>'+pct(r.condNot)+'</td><td class="'+(r.delta===null?'':r.delta<0?'no':'ok')+'">'+pp(r.delta)+'</td><td>'+(r.lift===null?'—':r.lift.toFixed(2)+'×')+'</td></tr>').join('')+'</tbody></table>';
          NOTE.textContent='Referência: '+String(a).padStart(2,'0')+' '+NAMES[a-1]+'. Cada linha é um par independente. Amostra cronológica: '+first.date+' '+first.time+' até '+last.date+' '+last.time+'. Associação histórica não é previsão.';
        }}
        function adjustRange(changed){{
          if(Number(START.value)>Number(END.value)){{
            if(changed===START) END.value=START.value;
            else START.value=END.value;
          }}
          render();
        }}
        START.addEventListener('input',()=>adjustRange(START));
        END.addEventListener('input',()=>adjustRange(END));
        A.addEventListener('change',render);
        PRIZES.addEventListener('change',render);
        WEEK.addEventListener('change',render);
        MONTH.addEventListener('change',render);
        HOURS.addEventListener('change',()=>{{
          const chosen=selected(HOURS);
          if(chosen.length>3){{
            const keep=new Set(chosen.slice(0,3));
            HOURS.querySelectorAll('input[type=checkbox]').forEach(x=>x.checked=keep.has(x.value));
            NOTE.textContent='Limite de três horários por análise: foram mantidos os três primeiros selecionados.';
          }}
          render();
        }});
        [PRIZES,HOURS,WEEK,MONTH].forEach(group=>{{
          group.querySelector('[data-all]').addEventListener('click',()=>{{
            const boxes=Array.from(group.querySelectorAll('input[type=checkbox]'));
            boxes.forEach((x,i)=>x.checked=group===HOURS?i<3:true);
            render();
            if(group===HOURS) NOTE.textContent='Foram selecionados os três primeiros horários disponíveis. O limite é de três por análise.';
          }});
          group.querySelector('[data-clear]').addEventListener('click',()=>{{
            group.querySelectorAll('input[type=checkbox]').forEach(x=>x.checked=false);render();
          }});
        }});
        render();
      }})();
      </script>"""
    return sec("Coocorrência entre bichos · comparação pareada", body)

def integridade(raiz):
    try:
        rt = os.path.join(raiz, "runtime")
        with open(os.path.join(rt, "SHA256SUMS"), encoding="utf-8") as arquivo:
            for linha in arquivo:
                h, nome = linha.split()
                with open(os.path.join(rt, nome.lstrip("*")), "rb") as fonte:
                    if hashlib.sha256(fonte.read()).hexdigest() != h:
                        return False
        return True
    except Exception:
        return False


def secao_previsoes(lab, x5=None):
    """Previsoes LIVE com filtros multisselecao; nao mistura resultados observados."""
    rows = []
    query = ("SELECT draw_date,draw_slot,predictor,target,k,picks FROM preds "
             "WHERE mode='LIVE' ORDER BY draw_date DESC,draw_slot DESC,predictor,target")
    for d, slot, predictor, target, k, picks in lab.execute(query):
        try:
            dia = date.fromisoformat(str(d))
            groups = sorted({int(x) for x in json.loads(picks) if 1 <= int(x) <= 25})
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        mapped = {"G1": "G1", "G5": "X5"}.get(str(target))
        if mapped is None or not groups:
            continue
        rows.append({"date": str(d), "slot": str(slot), "day": dia.day,
                     "weekday": (dia.weekday() + 1) % 7, "strategy": str(predictor),
                     "target": mapped, "k": int(k), "picks": groups,
                     "status": "LIVE legado"})
    if x5 is not None:
        try:
            for d, slot, predictor, target, k, picks, hit in x5.execute(
                "SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.k,p.picks,o.hit "
                "FROM x5_live_predictions p LEFT JOIN x5_live_outcomes o ON o.prediction_id=p.id "
                "ORDER BY p.draw_date DESC,p.draw_slot DESC,p.predictor,p.target"
            ):
                dia = date.fromisoformat(str(d))
                rows.append({"date": str(d), "slot": str(slot), "day": dia.day,
                             "weekday": (dia.weekday() + 1) % 7, "strategy": str(predictor),
                             "target": str(target), "k": int(k),
                             "picks": sorted({int(x) for x in json.loads(picks) if 1 <= int(x) <= 25}),
                             "status": "acertou" if hit == 1 else ("errou" if hit == 0 else "aguardando")})
        except sqlite3.Error:
            pass
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    weekdays = ["Domingo", "Segunda-feira", "Terça-feira", "Quarta-feira",
                "Quinta-feira", "Sexta-feira", "Sábado"]
    strategies = {
        "freq_all_v1": "Frequência geral",
        "freq_recent20_v1": "Frequência · últimos 20",
        "gap_v1": "Maior intervalo (Gap)",
        "random_v1": "Aleatório · controle",
        "repeat_prev_v1": "Repetição + frequência",
    }
    historico_html = '<p class=n>O replay retroativo ainda não foi executado nesta instalação.</p>'
    if x5 is not None:
        try:
            resumo = x5.execute(
                "SELECT target,predictor,COUNT(*) n,SUM(hit) h,MIN(draw_date),MAX(draw_date) "
                "FROM x5_predictions WHERE k=3 GROUP BY target,predictor ORDER BY target,predictor"
            ).fetchall()
            historico = x5.execute(
                "SELECT draw_date,draw_slot,target,predictor,picks,actual,hit,n_hist,cutoff "
                "FROM x5_predictions WHERE k=3 ORDER BY draw_date DESC,draw_slot DESC,target,predictor LIMIT 120"
            ).fetchall()
            total = x5.execute("SELECT COUNT(*) FROM x5_predictions WHERE k=3").fetchone()[0]
            inicio = x5.execute("SELECT MIN(draw_date) FROM x5_predictions WHERE k=3").fetchone()[0]
            fim = x5.execute("SELECT MAX(draw_date) FROM x5_predictions WHERE k=3").fetchone()[0]
            resumo_rows = [
                (E(t), E(str(p)), int(n), int(h), f"{100*int(h)/int(n):.1f}%", E(str(di)), E(str(df)))
                for t,p,n,h,di,df in resumo if n
            ]
            hist_rows = []
            for d,slot,target,predictor,picks,actual,hit,n_hist,cutoff in historico:
                estado = '<span class=ok>acertou</span>' if hit else '<span class=no>errou</span>'
                hist_rows.append((E(str(d)), E(str(slot)), E(str(target)),
                                  E(strategies.get(predictor,predictor)),
                                  E(grupos_curto(json.loads(picks))),
                                  E(grupos_curto(json.loads(actual))), estado,
                                  int(n_hist), E(str(cutoff))))
            historico_html = (
                f'<p class=n>Replay walk-forward: {total} previsões pontuadas, de {E(str(inicio))} até {E(str(fim))}. '
                f'Exibindo as 120 mais recentes; cada previsão usou somente os { "sorteios anteriores" } ao alvo.</p>'
                + '<h3>Desempenho histórico por alvo e estratégia</h3>'
                + tab(["Alvo","Estratégia","n","Acertos","Taxa","Início","Fim"], resumo_rows)
                + '<h3>Detalhamento retroativo · dias já sorteados</h3>'
                + tab(["Data","Hora","Alvo","Estratégia","Previsto","Resultado","Status","Histórico n","Corte"], hist_rows)
            )
        except sqlite3.Error:
            historico_html = '<p class=n>Banco X5 encontrado, mas a estrutura do replay ainda não está disponível.</p>'
    body = """
      <p class=n>Previsões LIVE registradas antes do horário-alvo. Os filtros aceitam várias seleções simultâneas.
      A data completa aparece na previsão, mas não é um filtro. Nenhum resultado observado é apresentado como previsão.</p>
      <div class="prediction-filters">
        <fieldset><legend>Apuração / horário</legend><div id=pf-apuracao class=prediction-options></div></fieldset>
        <fieldset><legend>Dia do mês</legend><div id=pf-dia class=prediction-options></div></fieldset>
        <fieldset><legend>Dia da semana</legend><div id=pf-semana class=prediction-options></div></fieldset>
        <fieldset><legend>Prêmio / alvo disponível</legend><div id=pf-premio class=prediction-options></div></fieldset>
        <fieldset><legend>Estratégias</legend><div id=pf-estrategia class=prediction-options></div></fieldset>
      </div>
      <div class=g><button type=button id=pf-todos>Marcar todos</button><button type=button id=pf-limpar>Limpar seleções</button></div>
      <div id=pf-status class=n aria-live=polite></div>
      <div id=pf-tabela style="overflow-x:auto"></div>
      <style>
        .prediction-filters{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin:14px 0}
        .prediction-filters fieldset{min-width:0;border:1px solid var(--line);border-radius:12px;padding:10px;background:var(--surface-2)}
        .prediction-filters legend{font-size:12px;font-weight:750;color:var(--fg);padding:0 5px}
        .prediction-options{display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:5px;max-height:190px;overflow:auto}
        .prediction-options label{display:flex;align-items:center;gap:6px;padding:5px;border-radius:7px;background:var(--surface);font-size:11px;cursor:pointer}
        .prediction-options input{width:16px;height:16px;flex:0 0 auto;padding:0}
      </style>
      <script>
      (function(){
        const DATA=__DATA__, DAYS=__DAYS__, NAMES=__NAMES__;
        const $=id=>document.getElementById(id);
        const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
        const TARGET_LABELS={"G1":"1º prêmio","G2":"2º prêmio","G3":"3º prêmio","G4":"4º prêmio","G5":"5º prêmio","X5":"1º ao 5º"};
        const specs=[
          ["pf-apuracao","slot",x=>x],
          ["pf-dia","day",x=>String(x).padStart(2,"0")],
          ["pf-semana","weekday",x=>DAYS[Number(x)]],
          ["pf-premio","target",x=>({"G1":"1º prêmio","G2":"2º prêmio","G3":"3º prêmio","G4":"4º prêmio","G5":"5º prêmio","X5":"1º ao 5º"}[x]||x)],
          ["pf-estrategia","strategy",x=>NAMES[x]||x]
        ];
        function values(key){
          if(key==="day")return Array.from({length:31},(_,i)=>i+1);
          if(key==="weekday")return [0,1,2,3,4,5,6];
          if(key==="target")return ["G1","G2","G3","G4","G5","X5"];
          return [...new Set(DATA.map(x=>x[key]))].sort();
        }
        specs.forEach(([id,key,label])=>{
          const box=$(id), vals=values(key);
          box.innerHTML=vals.map(v=>'<label><input type=checkbox value="'+esc(String(v))+'" checked><span>'+esc(label(v))+'</span></label>').join("");
          box.addEventListener("change",render);
        });
        const selected=id=>new Set([...$(id).querySelectorAll("input:checked")].map(x=>x.value));
        function render(){
          const chosen=specs.map(([id,key])=>[key,selected(id)]);
          const rows=DATA.filter(r=>chosen.every(([key,set])=>set.has(String(r[key]))));
          $("pf-status").textContent=rows.length+" previsão(ões) LIVE encontradas de "+DATA.length+" registrada(s).";
          if(!rows.length){$("pf-tabela").innerHTML='<p class=n>Nenhuma previsão LIVE registrada corresponde à combinação. Isso não autoriza criar previsão retroativa.</p>';return;}
          $("pf-tabela").innerHTML='<table><thead><tr><th>Data-alvo</th><th>Horário</th><th>Dia da semana</th><th>Estratégia</th><th>Prêmio / alvo</th><th>Grupos previstos</th><th>Situação</th></tr></thead><tbody>'+
            rows.map(r=>'<tr><td>'+r.date.split("-").reverse().join("/")+'</td><td>'+esc(r.slot)+'</td><td>'+DAYS[r.weekday]+'</td><td>'+esc(NAMES[r.strategy]||r.strategy)+'</td><td>'+esc(TARGET_LABELS[r.target]||r.target)+'</td><td><b>'+r.picks.map(g=>String(g).padStart(2,"0")).join(" · ")+'</b></td><td>'+esc(r.status||"LIVE")+'</td></tr>').join("")+
            '</tbody></table>';
        }
        $("pf-todos").addEventListener("click",()=>{specs.forEach(([id])=>$(id).querySelectorAll("input").forEach(x=>x.checked=true));render();});
        $("pf-limpar").addEventListener("click",()=>{specs.forEach(([id])=>$(id).querySelectorAll("input").forEach(x=>x.checked=false));render();});
        render();
      })();
      </script>""".replace("__DATA__", payload).replace("__DAYS__", json.dumps(weekdays, ensure_ascii=False)).replace("__NAMES__", json.dumps(strategies, ensure_ascii=False))
    body += '<details class="x5-history"><summary>Backtest retroativo · dias já sorteados (abrir para revisar)</summary>' + historico_html + '</details>'
    return sec("Previsões por apuração · filtros múltiplos", body,
               "Os cinco prêmios são alvos posicionais independentes. 1º ao 5º é o agregado de qualquer grupo nas cinco posições. O 1º prêmio e o agregado preservam o LIVE legado; os prêmios 2º a 5º são alimentados pelo replay integrado.")


def secao_filtros_calendario(lab):
    """Filtros de calendario e analise descritiva integrados ao painel institucional."""
    rows = []
    query = (
        "SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.mode,p.picks,o.hit "
        "FROM preds p JOIN outcomes o ON o.pred_id=p.id "
        "ORDER BY p.draw_date,p.draw_slot,p.predictor,p.target,p.mode"
    )
    for d, slot, predictor, target, mode, picks, hit in lab.execute(query):
        try:
            numeros = sorted({int(x) for x in json.loads(picks) if 1 <= int(x) <= 25})
            dia = date.fromisoformat(str(d))
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        if not numeros or target not in ("G1", "G5") or hit not in (0, 1):
            continue
        k = len(numeros)
        chance = k / 25 if target == "G1" else 1 - (1 - k / 25) ** 5
        ultimo_dia = (date(dia.year + (dia.month == 12), 1 if dia.month == 12 else dia.month + 1, 1)
                      - date.resolution).day
        rows.append({
            "date": dia.isoformat(), "slot": str(slot),
            "strategy": str(predictor) + " " + ("G1" if target == "G1" else "X5"),
            "target": "G1" if target == "G1" else "X5", "mode": str(mode), "hit": int(hit),
            "chance": round(chance, 8), "weekday": (dia.weekday() + 1) % 7,
            "week": (dia.day - 1) // 7 + 1,
            "last_week": dia.day + 7 > ultimo_dia, "day": dia.day,
        })
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    body = r"""
      <p class=n>Analise dos palpites pontuados, com filtros combinaveis de calendario. Os resultados sao historicos e descritivos; nao representam previsao.</p>
      <div class=g>
        <label>Estratégia<select id=cal-estrategia></select></label>
        <label>Modo<select id=cal-modo><option value="">LIVE + BACKTEST</option><option value="LIVE">LIVE</option><option value="BACKTEST">BACKTEST</option></select></label>
        <label>Horário<select id=cal-horario></select></label>
        <label>Dia da semana<select id=cal-semana></select></label>
        <label>Semana do mês<select id=cal-semana-mes></select></label>
        <label>Dia do mês<select id=cal-dia-mes></select></label>
      </div>
      <div class=g id=cal-kpis></div>
      <div class=insight-panel id=cal-alerta></div>
      <h3>Melhores cortes · dia da semana × horário</h3>
      <p class=n id=cal-ranking-nota></p>
      <div id=cal-ranking style="overflow-x:auto"></div>
      <h3>Sorteios incluídos no filtro</h3>
      <div id=cal-lista style="overflow-x:auto"></div>
      <script>
      (function(){
        const DATA=__DATA__;
        const DAYS=["domingo","segunda-feira","terça-feira","quarta-feira","quinta-feira","sexta-feira","sábado"];
        const $=id=>document.getElementById(id);
        const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
        const unique=(key)=>[...new Set(DATA.map(x=>x[key]))].sort();
        const addOptions=(el,items,first)=>{el.innerHTML="";const z=document.createElement("option");z.value="";z.textContent=first;el.appendChild(z);items.forEach(v=>{const o=document.createElement("option");o.value=String(v);o.textContent=String(v);el.appendChild(o);});};
        addOptions($("cal-estrategia"),unique("strategy"),"Selecione");
        $("cal-estrategia").remove(0);
        addOptions($("cal-horario"),unique("slot"),"Todos");
        addOptions($("cal-semana"),[0,1,2,3,4,5,6].map(i=>DAYS[i]),"Todos");
        $("cal-semana").querySelectorAll("option").forEach((o,i)=>{if(i)o.value=String(i-1);});
        addOptions($("cal-semana-mes"),["1","2","3","4","5","ultima"],"Todas");
        addOptions($("cal-dia-mes"),Array.from({length:31},(_,i)=>i+1),"Todos");
        const strategies=unique("strategy");$("cal-estrategia").value=strategies.includes("gap_v1 G1")?"gap_v1 G1":(strategies[0]||"");
        const selected=()=>({strategy:$("cal-estrategia").value,mode:$("cal-modo").value,slot:$("cal-horario").value,
          weekday:$("cal-semana").value,week:$("cal-semana-mes").value,day:$("cal-dia-mes").value});
        const filter=(f,source=DATA)=>source.filter(x=>(!f.strategy||x.strategy===f.strategy)&&(!f.mode||x.mode===f.mode)&&
          (!f.slot||x.slot===f.slot)&&(f.weekday===""||String(x.weekday)===f.weekday)&&
          (!f.week|| (f.week==="ultima"?x.last_week:String(x.week)===f.week))&&(!f.day||String(x.day)===f.day));
        const logFact=[0];function lf(n){for(let i=logFact.length;i<=n;i++)logFact[i]=logFact[i-1]+Math.log(i);return logFact[n];}
        function tail(h,n,p){if(!n||h<=0)return 1;if(p<=0)return 0;if(p>=1)return 1;
          const terms=[];for(let k=h;k<=n;k++)terms.push(lf(n)-lf(k)-lf(n-k)+k*Math.log(p)+(n-k)*Math.log1p(-p));
          const mx=Math.max(...terms);return Math.min(1,Math.exp(mx)*terms.reduce((a,v)=>a+Math.exp(v-mx),0));}
        function wilson(h,n){if(!n)return[0,0];const z=1.96,p=h/n,d=1+z*z/n,c=p+z*z/(2*n),a=z*Math.sqrt(p*(1-p)/n+z*z/(4*n));return[(c-a)/d,(c+a)/d];}
        const pct=x=>(100*x).toFixed(1)+"%";
        function stats(L){const n=L.length,h=L.reduce((a,x)=>a+x.hit,0),p=L.length?L[0].chance:0,ic=wilson(h,n);
          return {n,h,p,rate:n?h/n:0,expected:n*p,pv:n?tail(h,n,p):1,lo:ic[0],hi:ic[1]};}
        function render(){
          const f=selected(),L=filter(f),r=stats(L);
          $("cal-kpis").innerHTML=[["Sorteios",r.n,"no filtro"],["Acertos",r.h,"esperado "+r.expected.toFixed(1)],
            ["Taxa",r.n?pct(r.rate):"-","referência "+pct(r.p)],["IC 95%",r.n?pct(r.lo)+" a "+pct(r.hi):"-","Wilson"],
            ["p-valor",r.n?r.pv.toFixed(4):"-","teste unilateral"]]
            .map(a=>'<div class=k><span>'+a[0]+'</span><b>'+a[1]+'</b><span>'+a[2]+'</span></div>').join("");
          const mde=r.n?(2.487*Math.sqrt(r.p*(1-r.p)/r.n)*100).toFixed(1):"-";
          $("cal-alerta").innerHTML=r.n<30?'<b>Amostra pequena (n='+r.n+').</b> Efeito detectável aproximado: '+mde+' pontos percentuais.':
            'Efeito detectável aproximado: '+mde+' p.p. Os filtros são exploratórios e escolhidos após observar os dados; confirme qualquer hipótese em dados futuros.';
          const base=DATA.filter(x=>(!f.strategy||x.strategy===f.strategy)&&(!f.mode||x.mode===f.mode));
          const cells={};base.forEach(x=>{const k=x.weekday+"|"+x.slot;(cells[k]||(cells[k]=[])).push(x);});
          const ranked=Object.entries(cells).filter(([,v])=>v.length>=8).map(([k,v])=>{const s=stats(v),z=k.split("|");return {weekday:+z[0],slot:z[1],...s};});
          ranked.forEach(x=>x.adjusted=Math.min(1,x.pv*Math.max(1,ranked.length)));
          ranked.sort((a,b)=>a.adjusted-b.adjusted||b.n-a.n);
          $("cal-ranking-nota").textContent=ranked.length+" cortes com n ≥ 8. Correção de Bonferroni aplicada aos p-valores; ranking exploratório, não evidência preditiva.";
          $("cal-ranking").innerHTML=ranked.length?'<table><thead><tr><th>Dia</th><th>Horário</th><th>n</th><th>Acertos</th><th>Taxa</th><th>p</th><th>p ajustado</th></tr></thead><tbody>'+
            ranked.slice(0,20).map(x=>'<tr><td>'+DAYS[x.weekday]+'</td><td>'+esc(x.slot)+'</td><td>'+x.n+'</td><td>'+x.h+'</td><td>'+pct(x.rate)+'</td><td>'+x.pv.toFixed(4)+'</td><td>'+x.adjusted.toFixed(4)+'</td></tr>').join("")+'</tbody></table>':'<p class=n>Nenhum corte com amostra mínima de 8 sorteios.</p>';
          const latest=L.slice().sort((a,b)=>(b.date+b.slot).localeCompare(a.date+a.slot)).slice(0,40);
          $("cal-lista").innerHTML=latest.length?'<table><thead><tr><th>Data</th><th>Dia</th><th>Horário</th><th>Estratégia</th><th>Alvo</th><th>Modo</th><th>Resultado</th></tr></thead><tbody>'+
            latest.map(x=>'<tr><td>'+x.date.split("-").reverse().join("/")+'</td><td>'+DAYS[x.weekday]+'</td><td>'+esc(x.slot)+'</td><td>'+esc(x.strategy)+'</td><td>'+esc(x.target)+'</td><td>'+esc(x.mode)+'</td><td class="'+(x.hit?"ok":"no")+'">'+(x.hit?"acertou":"errou")+'</td></tr>').join("")+'</tbody></table>'+
            (L.length>40?'<p class=n>Mostrando os 40 mais recentes de '+L.length+'.</p>':''):'<p class=n>Nenhum sorteio corresponde aos filtros selecionados.</p>';
        }
        ["cal-estrategia","cal-modo","cal-horario","cal-semana","cal-semana-mes","cal-dia-mes"].forEach(id=>$(id).addEventListener("change",render));
        render();
      })();
      </script>""".replace("__DATA__", payload)
    return sec("Filtros por calendário · análise integrada", body,
               "Dados lidos em modo somente leitura de data/lab/lab.db. A seção integra o painel; não gera página independente.")



def render_palpites_dia(dia, lab, hoje, x5=None):
    """Apresenta G1..G5 e X5; G1/X5 preservam o LIVE V1 e G2..G5 usam o replay integrado."""
    nomes = {
        "freq_all_v1": "Frequência geral",
        "freq_recent20_v1": "Frequência recente · 20",
        "gap_v1": "Maior intervalo · Gap",
        "repeat_prev_v1": "Repetição do sorteio anterior",
    }
    alvo_nome = {
        "G1": "1º prêmio", "G2": "2º prêmio", "G3": "3º prêmio",
        "G4": "4º prêmio", "G5": "5º prêmio", "X5": "1º ao 5º",
    }
    metricas = {}
    if x5 is not None:
        try:
            rows = x5.execute(
                "SELECT target,predictor,COUNT(*) n,SUM(hit) hits FROM x5_predictions "
                "WHERE k=3 AND predictor<>'random_v1' GROUP BY target,predictor"
            ).fetchall()
            for target, predictor, n, hits in rows:
                if target in alvo_nome and predictor in nomes and n:
                    metricas.setdefault(target, []).append(
                        {"predictor": predictor, "n": int(n), "hits": int(hits or 0),
                         "rate": int(hits or 0) / int(n)}
                    )
        except sqlite3.Error:
            pass
    # Compatibilidade: antes do primeiro backfill X5, G1/G5 seguem visíveis com sua própria amostra.
    if not metricas:
        rows = lab.execute(
            "SELECT p.target,p.predictor,COUNT(*) n,SUM(o.hit) hits FROM preds p "
            "JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='BACKTEST' AND p.predictor<>'random_v1' "
            "GROUP BY p.target,p.predictor"
        ).fetchall()
        for target, predictor, n, hits in rows:
            mapped = {"G1": "G1", "G5": "X5"}.get(target)
            if mapped and predictor in nomes and n:
                metricas.setdefault(mapped, []).append(
                    {"predictor": predictor, "n": int(n), "hits": int(hits or 0),
                     "rate": int(hits or 0) / int(n)}
                )
    for target in metricas:
        metricas[target].sort(key=lambda x: (-x["rate"], -x["n"], x["predictor"]))
    por_slot = {}
    for slot, predictor, target, picks, status in dia:
        mapped = {"G1": "G1", "G5": "X5"}.get(target)
        if mapped:
            por_slot.setdefault(slot, {}).setdefault(mapped, {})[predictor] = (picks, status)
    if x5 is not None:
        try:
            rows = x5.execute(
                "SELECT p.draw_slot,p.predictor,p.target,p.picks,o.hit FROM x5_live_predictions p "
                "LEFT JOIN x5_live_outcomes o ON o.prediction_id=p.id WHERE p.draw_date=? "
                "ORDER BY p.draw_slot,p.target,p.predictor", (hoje,)
            ).fetchall()
            for slot, predictor, target, picks_json, hit in rows:
                status = ('<span class=ok>resultado confirmado · acertou</span>' if hit else
                          '<span class=no>resultado confirmado · não acertou</span>') if hit is not None else \
                         '<span class=tag warn>futuro ou aguardando resultado</span>'
                por_slot.setdefault(slot, {}).setdefault(target, {})[predictor] = (
                    grupos_curto(json.loads(picks_json)), status
                )
        except sqlite3.Error:
            pass
    if not por_slot:
        return '<p class=n>Nenhum palpite LIVE foi registrado para hoje.</p>'
    blocos = []
    for slot in sorted(por_slot):
        alvos = []
        for target in ("G1", "G2", "G3", "G4", "G5", "X5"):
            disponiveis = por_slot[slot].get(target, {})
            selecionadas = [x["predictor"] for x in metricas.get(target, []) if x["predictor"] in disponiveis]
            for predictor in nomes:
                if len(selecionadas) >= 3:
                    break
                if predictor in disponiveis and predictor not in selecionadas:
                    selecionadas.append(predictor)
            linhas = []
            for predictor in selecionadas[:3]:
                picks, status = disponiveis[predictor]
                metric = next((x for x in metricas.get(target, []) if x["predictor"] == predictor), None)
                taxa = f'{100*metric["rate"]:.1f}%' if metric else "—"
                n = f'n={metric["n"]}' if metric else "sem amostra histórica deste alvo"
                linhas.append(
                    f'<div class="today-strategy"><div class="today-strategy-main">'
                    f'<b>{E(nomes[predictor])}</b><span class="today-picks">{picks or "—"}</span>'
                    f'<span class="today-status">{status}</span></div>'
                    f'<div class="today-rate"><b>{taxa}</b><span>{n}</span></div></div>'
                )
            if linhas:
                if len(linhas) < 3:
                    linhas.append(
                        f'<p class=n>Somente {len(linhas)} estratégia(s) LIVE registrada(s); o painel não inventa as ausentes.</p>'
                    )
                alvos.append(
                    f'<div class="today-target"><div class="today-target-head">'
                    f'<b>{alvo_nome[target]}</b>'
                    f'</div>{"".join(linhas)}</div>'
                )
            elif target in ("G2", "G3", "G4", "G5"):
                alvos.append(
                    f'<div class="today-target"><div class="today-target-head">'
                    f'<b>{alvo_nome[target]}</b></div>'
                    f'<p class=n>Backfill ou previsão LIVE ainda não disponível para este alvo.</p></div>'
                )
        if alvos:
            blocos.append(
                f'<article class="today-slot"><div class="today-slot-head">'
                f'<b>{E(slot)}</b><span>horário-alvo</span></div>{"".join(alvos)}</article>'
            )
    return '<div class="today-picks-list">' + "".join(blocos) + '</div>'

def secao_resultados_bancas(st, hoje):
    """Resultados observados com filtros distintos de banca e fonte original."""
    has_sources = st.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='raw_sources'"
    ).fetchone() is not None
    source_expr = "COALESCE(rs.source_name, 'FONTE NÃO IDENTIFICADA')" if has_sources else "'FONTE NÃO IDENTIFICADA'"
    source_join = "LEFT JOIN raw_sources rs ON rs.id=o.raw_id" if has_sources else ""
    query = (
        "SELECT o.banca, " + source_expr + " AS source_name, o.draw_date, o.draw_time, "
        "o.position, MIN(o.grupo) "
        "FROM v_clean_results o " + source_join + " "
        "GROUP BY o.banca, source_name, o.draw_date, o.draw_time, o.position "
        "HAVING COUNT(DISTINCT o.milhar)=1 AND COUNT(DISTINCT o.grupo)=1 "
        "ORDER BY o.draw_date DESC,o.draw_time DESC,o.banca,source_name,o.position"
    )
    draws = {}
    for banca, fonte, d, h, p, grupo in st.execute(query):
        key = (str(banca), str(fonte), str(d), str(h))
        draws.setdefault(key, {})[int(p)] = int(grupo)
    rows = []
    for (banca, fonte, d, h), pos in sorted(
            draws.items(), key=lambda x: (x[0][2], x[0][3], x[0][0], x[0][1]), reverse=True):
        if not any(1 <= g <= 25 for g in pos.values()):
            continue
        rows.append({
            "banca": banca, "source": fonte, "date": d, "time": h,
            "weekday": date.fromisoformat(d).weekday(),
            "day": int(d[8:10]),
            "groups": [pos.get(i) for i in range(1, 6)]
        })
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    weekdays = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira",
                "Sexta-feira", "Sábado", "Domingo"]
    body = """
      <p class=n>Resultados observados e limpos. <b>Banca</b> identifica a categoria normalizada do sorteio;
      <b>fonte</b> identifica o arquivo/site que originou cada observação. Uma mesma banca pode ter várias fontes.
      Registros em quarentena ou com posição ambígua não entram nesta tabela.</p>
      <div class=g>
        <label>Banca <select id=rb-banca><option value="">Todas as bancas</option></select></label>
        <label>Fonte original <select id=rb-fonte><option value="">Todas as fontes</option></select></label>
        <label>Data <select id=rb-data><option value="">Data mais recente disponível</option></select></label>
        <label>Dia da semana <select id=rb-semana><option value="">Todos</option></select></label>
        <label>Dia do mês <select id=rb-dia><option value="">Todos</option></select></label>
        <label>Prêmio <select id=rb-premio><option value="0">Todos · 1º ao 5º</option><option value="1">1º prêmio</option><option value="2">2º prêmio</option><option value="3">3º prêmio</option><option value="4">4º prêmio</option><option value="5">5º prêmio</option></select></label>
      </div>
      <div id=rb-status class=n></div>
      <div id=rb-tabela style="overflow-x:auto"></div>
      <script>
      (function(){
        const DATA=__DATA__, DAYS=__DAYS__;
        const $=id=>document.getElementById(id);
        const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
        const emojis=__EMOJIS__;
        const dates=[...new Set(DATA.map(x=>x.date))].sort().reverse();
        const banks=[...new Set(DATA.map(x=>x.banca))].sort();
        const sources=[...new Set(DATA.map(x=>x.source))].sort();
        banks.forEach(x=>$("rb-banca").insertAdjacentHTML("beforeend",'<option value="'+esc(x)+'">'+esc(x)+'</option>'));
        sources.forEach(x=>$("rb-fonte").insertAdjacentHTML("beforeend",'<option value="'+esc(x)+'">'+esc(x)+'</option>'));
        dates.forEach(x=>$("rb-data").insertAdjacentHTML("beforeend",'<option value="'+x+'">'+x.split("-").reverse().join("/")+'</option>'));
        DAYS.forEach((x,i)=>$("rb-semana").insertAdjacentHTML("beforeend",'<option value="'+i+'">'+x+'</option>'));
        for(let i=1;i<=31;i++)$("rb-dia").insertAdjacentHTML("beforeend",'<option value="'+i+'">'+String(i).padStart(2,"0")+'</option>');
        function render(){
          const bank=$("rb-banca").value, source=$("rb-fonte").value, day=$("rb-data").value,
                week=$("rb-semana").value, monthDay=$("rb-dia").value, prize=Number($("rb-premio").value);
          let rows=DATA.filter(r=>(!bank||r.banca===bank)&&(!source||r.source===source)&&(!day||r.date===day)&&
            (week===""||String(r.weekday)===week)&&(!monthDay||String(r.day)===monthDay));
          if(!day){
            const latest={};
            rows.forEach(r=>{const stamp=r.date+" "+r.time;if(!latest[r.banca+"|"+r.source]||stamp>latest[r.banca+"|"+r.source])latest[r.banca+"|"+r.source]=stamp;});
            rows=rows.filter(r=>r.date+" "+r.time===latest[r.banca+"|"+r.source]);
          }
          rows.sort((a,b)=>(b.date+b.time+b.banca+b.source).localeCompare(a.date+a.time+a.banca+a.source));
          $("rb-status").textContent=rows.length+" combinação(ões) banca/fonte encontradas · "+(day||"último resultado disponível por banca e fonte")+
            ". Fonte identifica a origem da observação; banca é a categoria normalizada.";
          if(!rows.length){$("rb-tabela").innerHTML='<p class=n>Nenhum resultado observado para esses filtros. Confira a data de atualização e a cobertura da coleta.</p>';return;}
          const heads=prize?[String(prize)+"º prêmio"]:["1º prêmio","2º prêmio","3º prêmio","4º prêmio","5º prêmio"];
          $("rb-tabela").innerHTML='<table><thead><tr><th>Banca</th><th>Fonte</th><th>Data</th><th>Hora</th>'+
            heads.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+
            rows.map(r=>'<tr><td>'+esc(r.banca)+'</td><td>'+esc(r.source)+'</td><td>'+r.date.split("-").reverse().join("/")+'</td><td>'+esc(r.time)+'</td>'+
              (prize?[r.groups[prize-1]]:r.groups).map(g=>'<td><b>'+(g?String(g).padStart(2,"0")+' '+emojis[g-1]:'—')+'</b></td>').join('')+'</tr>').join('')+'</tbody></table>';
        }
        ["rb-banca","rb-fonte","rb-data","rb-semana","rb-dia","rb-premio"].forEach(id=>$(id).addEventListener("change",render));
        render();
      })();
      </script>""".replace("__DATA__", payload).replace("__DAYS__", json.dumps(weekdays, ensure_ascii=False)).replace("__EMOJIS__", json.dumps(list(EMOJI), ensure_ascii=False))
    return sec("Resultados por banca e fonte · cinco prêmios", body)


def render(D, raiz, g_h1, g_dias, g_horas):
    hoje = D["generated"].strftime("%Y-%m-%d")
    lab = sqlite3.connect(f"file:{raiz}/data/lab/lab.db?mode=ro", uri=True)
    st = sqlite3.connect(f"file:{raiz}/data/store/data.db?mode=ro", uri=True)
    x5_path = os.path.join(raiz, "data", "lab", "x5_replay.db")
    x5 = sqlite3.connect(f"file:{x5_path}?mode=ro", uri=True) if os.path.isfile(x5_path) else None
    sorteios = {}
    for d, t, p, m in st.execute(
            "SELECT draw_date,draw_time,position,MIN(grupo) FROM v_clean_results "
            "GROUP BY draw_date,draw_time,position HAVING COUNT(DISTINCT milhar)=1 AND COUNT(DISTINCT grupo)=1"):
        sorteios.setdefault((d, t), {})[p] = m
    comp = sorted(k for k, v in sorteios.items() if sorted(v) == [1, 2, 3, 4, 5])
    # Resumo descritivo recente; nao e previsao nem probabilidade futura.
    freq50 = {g: 0 for g in range(1, 26)}
    for key in comp[-50:]:
        for grupo in sorteios[key].values():
            if 1 <= int(grupo) <= 25:
                freq50[int(grupo)] += 1
    n_freq50 = min(len(comp), 50)
    top_freq50 = sorted(freq50, key=lambda g: (-freq50[g], g))[:5]
    resumo_freq50 = ('<div class="insight-grid">' + "".join(
        f'<div class="insight"><b>{g:02d} {EMOJI[g-1]}</b><span>{freq50[g]} ocorrencias em ate {n_freq50} sorteios completos</span></div>'
        for g in top_freq50 if freq50[g] > 0) + '</div>') if n_freq50 else '<p>Sem amostra recente completa.</p>'
    ultimo = f"{comp[-1][0][8:]}/{comp[-1][0][5:7]} {comp[-1][1]}" if comp else "sem dados"
    dia, acertos = [], []
    alvo_nome = {
        "G1": "1º prêmio", "G2": "2º prêmio", "G3": "3º prêmio",
        "G4": "4º prêmio", "G5": "5º prêmio", "X5": "1º ao 5º",
    }
    for d, s, pr, tg, picks, hit in lab.execute("""SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.picks,o.hit
        FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' ORDER BY p.draw_date,p.draw_slot,p.predictor,p.target"""):
        picks_list = json.loads(picks)
        if d == hoje:
            alvo = datetime.strptime(str(d) + " " + str(s), "%Y-%m-%d %H:%M").replace(tzinfo=D["generated"].tzinfo)
            if hit is not None:
                estado = "<span class=ok>resultado confirmado · acertou</span>" if hit else "<span class=no>resultado confirmado · não acertou</span>"
            elif alvo > D["generated"]:
                estado = "<span class=tag warn>futuro · não sorteado</span>"
            else:
                estado = "<span class=tag muted>aguardando resultado</span>"
            dia.append((s, pr, tg, grupos_curto(picks_list), estado))
    # Acertos recentes: G1/G5 legados e G2..G5 posicionais do replay.
    for d, s, pr, tg, picks, actual in lab.execute("""SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.picks,o.actual
        FROM preds p JOIN outcomes o ON o.pred_id=p.id
        WHERE p.mode='LIVE' AND o.hit=1 ORDER BY p.draw_date DESC,p.draw_slot DESC,p.predictor,p.target"""):
        if tg not in alvo_nome or not actual:
            continue
        picks_list, actual_list = json.loads(picks), json.loads(actual)
        if tg == "G1":
            actual_pos = actual_list[:1]
            target_display = "1º prêmio"
        elif tg == "G5":
            # Na tabela LIVE legada, G5 significa agregado de cinco prêmios.
            actual_pos = actual_list[:5]
            target_display = "1º ao 5º"
        else:
            idx = int(tg[1:]) - 1
            actual_pos = actual_list[idx:idx + 1]
            target_display = alvo_nome[tg]
        matched = sorted(set(picks_list) & set(actual_pos))
        if matched:
            acertos.append((d + " " + s, f"{d[8:]}/{d[5:7]}/{d[:4]} {s}",
                            E(pr), target_display, grupos_curto(matched)))
    if x5 is not None:
        try:
            rows = x5.execute("""SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.picks,o.actual
                FROM x5_live_predictions p JOIN x5_live_outcomes o ON o.prediction_id=p.id
                WHERE o.hit=1 ORDER BY p.draw_date DESC,p.draw_slot DESC,p.target,p.predictor""")
            for d, s, pr, tg, picks, actual in rows:
                if tg not in alvo_nome or not actual:
                    continue
                picks_list, actual_list = json.loads(picks), json.loads(actual)
                idx = int(tg[1:]) - 1
                matched = sorted(set(picks_list) & set(actual_list[idx:idx + 1]))
                if matched:
                    acertos.append((d + " " + s, f"{d[8:]}/{d[5:7]}/{d[:4]} {s}",
                                    E(pr), alvo_nome[tg], grupos_curto(matched)))
        except sqlite3.Error:
            pass
    acertos.sort(key=lambda x: x[0], reverse=True)
    acertos_html = (tab(["Data/hora", "Estratégia", "Alvo", "Grupo(s) acertado(s)"],
                        [(x[1], x[2], x[3], x[4]) for x in acertos[:20]])
                    if acertos else "<p>Sem acertos LIVE confirmados no histórico disponível.</p>")
    linhas, ic_rows, acima = [], [], 0
    for i, s in enumerate(D["strategies"]):
        n, h, p0 = s["n"], s["hits"], s["p0"]
        if not n:
            continue
        lo, hi = wilson(h, n)
        sinal = n >= 30 and s["pa"] < 0.05
        acima += sinal
        nome = E(f"{s['predictor']} {'1º prêmio' if s['target'] == 'G1' else '1º ao 5º'}")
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
    nav = '<nav aria-label="Navegação do painel"><a href="#hoje">Hoje</a><a href="#h1">H1</a><a href="#rankings">Rankings</a><a href="#resultados-bancas">Resultados por fonte</a><a href="#coocorrencia">Coocorrência</a><a href="#estrategias">Estratégias</a><a href="#propagacao">Propagação</a><a href="#operacao">Operação</a><a href="#auditoria">Auditoria</a></nav>'
    hoje_secao = (
        sec("Resultados de hoje · grupos 01–25", hoje_table,
            "Somente resultados observados e limpos do dia. Parcial significa que nem todas as cinco posições foram observadas.")
        + sec("Palpites de hoje · três estratégias por horário",
            render_palpites_dia(dia, lab, hoje, x5),
            "Mostra 1º prêmio, 2º prêmio, 3º prêmio, 4º prêmio, 5º prêmio e 1º ao 5º. G1 e o G5 legado são exibidos com seus significados corretos; G2 a G5 posicionais vêm do replay. A seleção por taxa histórica é exploratória e sujeita a viés de seleção; não é probabilidade garantida.")
        + sec("Acertos recentes · previsões LIVE confirmadas", acertos_html,
            "Somente previsões com resultado confirmado e acerto. Cada alvo usa sua posição correta; o G5 legado é apresentado como agregado 1º ao 5º.")
        + detalhe("Frequência histórica recente · descritiva",
            resumo_freq50,
            "Indicador dos últimos até 50 sorteios completos; frequência passada e atraso não tornam um grupo mais provável no próximo sorteio.")
    )
    import painel_tendencia
    partes = [f"<header><h1>PT-RIO ORBIT</h1><p class=sub>Central de monitoramento e inteligência · posição em {D['generated'].strftime('%d/%m/%Y %H:%M')} (Brasília)</p>"
              f"<p><span class=tag>TESTE / NÃO HOMOLOGADO</span> <span class=tag>Integridade {'OK' if ok else 'REVISAR'}</span></p>"
              f"<p><b>{E(veredito)}</b></p></header>",
        nav,
        '<div class="g">' + "".join(f'<div class=k><span>{a}</span><b>{b}</b><span>{c}</span></div>' for a, b, c in kpis) + '</div>',
        '<div id="hoje"></div>' + hoje_secao,
        '<div id="h1"></div>' + sec("H1 · estratégia Gap · 1º prêmio · 3 grupos por palpite", g_h1,
            "Azul: taxa acumulada de acertos. Vermelho tracejado: -log10(p). Referência cinza: acaso; linha vermelha: p=0,05. Meta planejada: n=250. O gráfico não representa três grupos comparados."),
        '<div id="estrategias"></div>' + sec("Desempenho das estratégias ao vivo", tab(["Combinação", "n", "Acertos", "Esperado", "Taxa", "IC 95%", "Acaso", "Dif. p.p.", "Backtest", "p", "p ajustado", "Leitura"], linhas),
            "p ajustado por Bonferroni. Amostras pequenas devem ser interpretadas com cautela."),
        detalhe("Intervalo de confiança versus acaso", tab(["Combinação", "n", "Acertos", "Taxa observada", "IC95% Wilson", "Taxa de acaso", "Acertos esperados", "Diferença"], ic_rows),
            "Barra azul: IC95%; ponto: taxa observada; marca vermelha: taxa de acaso."),
        '<div id="rankings"></div>' + painel_tendencia.render(st, B, EMOJI),
        '<div id="resultados-bancas"></div>' + secao_resultados_bancas(st, hoje),
        '<div id="coocorrencia"></div>' + secao_coocorrencia(st),

        '<div id="previsoes-apuracao"></div>' + secao_previsoes(lab, x5),
        '<div id="propagacao"></div>' + secao_mapa_propagacao(lab),
        '<div id="operacao"></div>' + dobra("Últimos resultados · grupos 01–25", tab(["Sorteio", "1º", "2º", "3º", "4º", "5º"], res)),
        dobra("Sorteios por dia", g_dias),
        sec("Cobertura por hora", calor(sorteios), "Cada célula representa posições observadas no sorteio; 5 = completo."),
        dobra("Fontes e cobertura independente", tab(["Fonte", "Páginas", "Registros", "De", "Até", "Sozinha"], [(E(k), *[E(str(v)) for v in t], au["unica"].get(k, 0)) for k, t in D["sources"].items()]),
            "Fonte única indica ausência de confirmação independente, não divergência por si só."),
        dobra("Palpites pendentes · diagnóstico de horário", tab(["Data", "Hora", "Quantidade", "Situação"], pend_status),
            "O calendário contém exceções conhecidas, não uma grade completa. Slot sem bloqueio não confirma que houve sorteio. Nenhum palpite é realocado ou pontuado automaticamente."),
        '<div id="auditoria"></div>' + sec("Alertas e auditoria", "<ol>" + "".join(f"<li>{E(a)}</li>" for a in D["alerts"]) + "</ol>"),
        dobra("Perguntas para revisão técnica", "<ol>" + "".join(f"<li>{E(q)}</li>" for q in D["questions"]) + "</ol>"),
        "<footer>PT-RIO ORBIT · leitura humana, pesquisa e revisão · não é recomendação de aposta</footer>"]
    import pacote_0048
    partes.append(pacote_0048.render(raiz, D))
    import painel_estudo
    partes.append(painel_estudo.render(raiz, D))
    import painel_calendario
    partes.append(painel_calendario.render(raiz))
    import painel_replay_cego
    partes.append(painel_replay_cego.render(raiz))
    import mapa_engenharia
    partes.append(mapa_engenharia.render(raiz))
    return ("<!doctype html><html lang=pt-BR><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>PT-RIO ORBIT - Painel</title><style>{CSS}</style></head><body><main>{''.join(partes)}</main></body></html>")
