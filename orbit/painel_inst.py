"""Painel institucional. Recebe os dados de dashboard.collect e le os bancos em modo ro."""
import hashlib, html, json, math, os, re, sqlite3
from datetime import date, datetime
from zoneinfo import ZoneInfo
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
.rank-list{display:grid;gap:7px}.rank-row{display:grid;grid-template-columns:34px minmax(105px,1fr) minmax(70px,2fr) 78px;gap:9px;align-items:center;padding:7px 9px;border-radius:10px}.rank-row:nth-child(even){background:var(--surface-2)}.rank-pos{color:var(--muted);font-size:12px}.rank-name{font-weight:650}.rank-bar{height:9px;border-radius:99px;background:var(--line);overflow:hidden}.rank-bar>i{display:block;height:100%;border-radius:99px;background:var(--accent)}.rank-value{text-align:right;font-size:12px;font-variant-numeric:tabular-nums;color:var(--muted)}
.today-grid{display:grid;grid-template-columns:1fr;gap:12px}.today-box{border:1px solid var(--line);border-radius:13px;padding:14px;background:var(--surface-2)}.animal{font-weight:700;white-space:normal}
nav{display:flex;gap:7px;flex-wrap:wrap;margin:14px 0}nav a{font-size:12px;text-decoration:none;font-weight:650;color:var(--fg);background:var(--surface);border:1px solid var(--line);padding:8px 12px;border-radius:999px}nav a:hover{border-color:var(--accent)}
footer{padding:22px 6px;color:var(--muted);font-size:12px;text-align:center}
@media(max-width:600px){main{padding:12px 10px 32px}header{padding:20px 17px;border-radius:16px}section{padding:15px;border-radius:14px}.g{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.k{padding:11px}.k span{font-size:11px}table{font-size:12px}td,th{padding:8px 7px}.rank-row{grid-template-columns:25px minmax(92px,1fr) minmax(45px,1fr) 64px;gap:6px;padding:6px 4px}.rank-name{font-size:12px}.rank-value{font-size:11px}}
@media print{body{background:#fff;color:#111}main{max-width:none;padding:0}header{box-shadow:none}section,.k{box-shadow:none;break-inside:avoid}nav{display:none}details>*{display:block!important}table{font-size:9px}th,td{padding:4px}}
"""

try:
    from .painel_tema import CSS_DOCUMENTOS
except ImportError:
    from painel_tema import CSS_DOCUMENTOS
CSS += CSS_DOCUMENTOS
CSS += """
/* Interface única do ORBIT: navegação lateral e conteúdo em estilo BI. */
main.orbit-layout{max-width:none;margin:0;padding:0;display:grid;grid-template-columns:248px minmax(0,1fr);min-height:100vh;gap:0}
.orbit-sidebar{position:sticky;top:0;height:100vh;overflow-y:auto;background:#101a2b;color:#e7edf7;border-right:1px solid #26364b;padding:22px 14px;z-index:20}
.orbit-brand{display:flex;align-items:center;gap:10px;padding:3px 8px 18px;border-bottom:1px solid #26364b}
.orbit-brand-mark{width:34px;height:34px;border-radius:10px;background:#4263eb;color:white;display:grid;place-items:center;font-weight:900}
.orbit-brand small{display:block;color:#9aa9bd;font-size:10px;letter-spacing:.08em}
.orbit-menu{display:grid;gap:5px;margin:20px 0}
.orbit-menu a{display:block;padding:9px 11px;border-radius:9px;color:#cbd5e1;text-decoration:none;font-size:12px;font-weight:650;border:1px solid transparent}
.orbit-menu a:hover,.orbit-menu a:focus{background:#1b2b43;border-color:#344965;color:#fff}
.orbit-menu .menu-label{padding:13px 10px 4px;color:#8193aa;font-size:9px;letter-spacing:.13em;text-transform:uppercase}
.orbit-sidebar-note{padding:10px;border:1px solid #26364b;border-radius:10px;color:#9aa9bd;font-size:10px;line-height:1.5}
.orbit-module-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}
.orbit-module{display:flex;flex-direction:column;gap:6px;padding:13px;border:1px solid var(--line);border-radius:12px;text-decoration:none;color:var(--fg);background:var(--surface-2)}
.orbit-module:hover{border-color:var(--accent);background:var(--surface)}
.orbit-module span{font-size:12px;color:var(--muted)}

.orbit-content{width:100%;max-width:1500px;min-width:0;margin:0 auto;padding:20px clamp(12px,2vw,30px) 48px}
.orbit-content>header{margin-bottom:14px}
.orbit-content nav{position:sticky;top:0;z-index:10;background:var(--bg);padding:8px 0}
.orbit-content section{scroll-margin-top:62px}
.orbit-content details[id]{scroll-margin-top:70px}
@media(max-width:820px){
 main.orbit-layout{grid-template-columns:1fr}
 .orbit-sidebar{position:sticky;top:0;height:auto;max-height:none;padding:9px 10px;border-right:0;border-bottom:1px solid #26364b}
 .orbit-brand{padding:2px 5px 8px;border:0}
 .orbit-brand-mark{width:28px;height:28px}
 .orbit-menu{display:flex;gap:4px;overflow-x:auto;white-space:nowrap;margin:6px 0 0;padding-bottom:3px}
 .orbit-menu a{padding:7px 9px;font-size:11px}
 .orbit-menu .menu-label,.orbit-sidebar-note{display:none}
 .orbit-content{padding:10px 10px 34px}
}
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


def comparar_grupos(st, alvo="TODOS"):
    """Comparação pareada A×B entre uma posição e as demais; TODOS usa os cinco prêmios."""
    targets = ("G1", "G2", "G3", "G4", "G5", "TODOS")
    if alvo not in targets:
        raise ValueError("Alvo inválido: use G1, G2, G3, G4, G5 ou TODOS")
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
        grupos = {p: next(iter(posicoes[p]))[1] for p in range(1, 6)}
        if any(not 1 <= g <= 25 for g in grupos.values()):
            continue
        if alvo == "TODOS":
            left = right = set(grupos.values())
        else:
            selected = int(alvo[1])
            left = {grupos[selected]}
            right = {g for p, g in grupos.items() if p != selected}
        presencas.append((left, right))
    n = len(presencas)
    if not n:
        return {"n": 0, "groups": [], "target": alvo}
    counts_a = [sum(g in left for left, _ in presencas) for g in range(1, 26)]
    counts_b = [sum(g in right for _, right in presencas) for g in range(1, 26)]
    groups = []
    for a in range(1, 26):
        rows = []
        na = counts_a[a - 1]
        for b in range(1, 26):
            nb = counts_b[b - 1]
            both = sum(a in left and b in right for left, right in presencas)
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
    by_target = {target: {} for target in ("G1", "G2", "G3", "G4", "G5", "TODOS")}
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
    for target in ("G1", "G2", "G3", "G4", "G5", "TODOS"):
        events = []
        for key in sorted(by_target[target]):
            item = by_target[target][key]
            if set(item["picks"]) == set(preds) and item["actual"]:
                events.append({"date": key[0], "slot": key[1], "picks": item["picks"]})
        target_data = {"n": len(events), "events": events, "windows": {}}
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
    """Ranking 01–25 por G1–G5/TODOS, com janela móvel e filtros de escopo."""
    eventos = eventos_coocorrencia(st)
    if not eventos:
        return sec("Rankings de frequência dos bichos",
                   "<p>Sem sorteios completos e válidos para calcular frequências.</p>")
    payload = json.dumps(eventos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    alvos = "".join(
        f'<option value="{target}">{"Todos os prêmios · 1º ao 5º" if target == "TODOS" else f"{int(target[1])}º prêmio · {target}"}</option>'
        for target in ("G1", "G2", "G3", "G4", "G5", "TODOS")
    )
    horarios = sorted({ev["bank"] for ev in eventos})
    apuracoes = sorted({ev["apuracao"] for ev in eventos})
    modalidades = sorted({ev["modality"] for ev in eventos})
    fontes = sorted({ev["source"] for ev in eventos})
    dias = ["domingo", "segunda-feira", "terça-feira", "quarta-feira",
            "quinta-feira", "sexta-feira", "sábado"]
    def options(values):
        return "".join(f'<option value="{E(v)}">{E(v)}</option>' for v in values)

    # Conteúdo inicial renderizado no servidor: frequências não somem se o JS falhar.
    initial_map = {}
    for ev in eventos:
        key = (ev["date"], ev["time"], ev["modality"])
        if key not in initial_map:
            initial_map[key] = {"event": ev, "conflict": False}
        elif initial_map[key]["event"]["positions"] != ev["positions"]:
            initial_map[key]["conflict"] = True
    initial_sample = [v["event"] for v in initial_map.values() if not v["conflict"]]
    initial_counts = [0] * 26
    for ev in initial_sample:
        initial_counts[ev["positions"][0]] += 1
    initial_ranked = sorted(range(1, 26), key=lambda g: (-initial_counts[g], g))
    initial_positions = {}
    last_count = None
    current_position = 0
    for index, group in enumerate(initial_ranked, 1):
        if initial_counts[group] != last_count:
            current_position = index
            last_count = initial_counts[group]
        initial_positions[group] = current_position
    initial_rows = []
    for group in initial_ranked:
        rank = initial_positions[group]
        count = initial_counts[group]
        initial_rows.append(
            "<tr>"
            f"<td>G1</td><td>{group:02d} {E(B[group-1])}</td><td>{count}</td>"
            f"<td>{(100*count/len(initial_sample)) if initial_sample else 0:.2f}%</td>"
            f"<td>{rank}</td><td>—</td><td>—</td><td>Calculando tendência…</td>"
            "</tr>"
        )
    initial_top = " · ".join(
        f"{g:02d} {B[g-1]} ({initial_counts[g]})" for g in initial_ranked[:5]
    )
    first_event = initial_sample[0] if initial_sample else None
    last_event = initial_sample[-1] if initial_sample else None
    initial_summary = (
        f'<div class="k"><span>Eventos válidos na base</span><b>{len(initial_sample)}</b>'
        f'<span>{E(first_event["date"] if first_event else "—")} até {E(last_event["date"] if last_event else "—")}</span></div>'
        f'<div class="k"><span>Mais frequentes em G1</span><b style="font-size:13px">{E(initial_top or "—")}</b>'
        '<span>Contagem inicial; filtros e alvo atualizam a tabela.</span></div>'
    )
    initial_table = (
        '<table><thead><tr><th>Posição</th><th>Grupo</th><th>Ocorrências</th>'
        '<th>Participação</th><th>Ranking</th><th>Contagem por recorte</th>'
        '<th>Posição por recorte</th><th>Tendência geral / recente</th></tr></thead><tbody>'
        + "".join(initial_rows)
        + "</tbody></table>"
    )
    body = f"""
      <p class=n>Frequência observada em sorteios completos. Defina livremente o início e o fim da janela. G1–G5 contam somente a posição correspondente; TODOS agrega as cinco. A linha de contagem mostra os totais em cada recorte cronológico; a linha de posição mostra a evolução no ranking (1 = melhor). A classificação de tendência usa inclinação de ±0,12 posição por recorte; inclinações e contagens ficam visíveis. Tendências são descritivas, não garantem resultado futuro. Base deduplicada disponível: {len(initial_sample)} sorteios completos sem conflito, de {E(first_event["date"] if first_event else "—")} a {E(last_event["date"] if last_event else "—")}.</p>
      <span id=premio-1></span><span id=premio-2></span><span id=premio-3></span>
      <span id=premio-4></span><span id=premio-5></span><span id=premio-todos></span>
      <div class="g freq-controls"><div class=orbit-filter-set><h3>Janela e período</h3><div class=orbit-filter-grid>
        <label>Alvo <select id=freq-alvo>{alvos}</select></label>
        <div class="freq-window-control">
          <div class="freq-window-head"><b>Janela histórica única</b><span>0% — 100%</span></div>
          <div class="freq-window-labels">
            <label for=freq-inicio>Limite inicial <output id=freq-inicio-valor>0%</output></label>
            <label for=freq-fim>Limite final <output id=freq-fim-valor>100%</output></label>
          </div>
          <div class="freq-window-track" aria-label="Uma janela com dois limites móveis">
            <input id=freq-inicio type=range min=0 max=100 step=1 value=0 aria-label="Mover início da janela entre zero e cem por cento">
            <input id=freq-fim type=range min=0 max=100 step=1 value=100 aria-label="Mover fim da janela entre zero e cem por cento">
          </div>
          <p class=n id=freq-window-periodo>Todo o histórico disponível</p>
          <p class=n>As duas alças movem os limites da mesma janela. A área entre elas é o intervalo analisado.</p>
        </div>
        </div></div><div class=orbit-filter-set><h3>Recorte do universo</h3><div class=orbit-filter-grid>
        <label>Apuração / horário (vazio = todas)>
          <select id=freq-apuracoes multiple size=4>{options(apuracoes)}</select></label>
        <label>Modalidade PT/PTN (vazio = todas)
          <select id=freq-modalidades multiple size=3>{options(modalidades)}</select></label>
        <label>Origem do registro (vazio = todas)
          <select id=freq-fontes multiple size=3>{options(fontes)}</select></label>
        <label>Dia da semana (vazio = todos)
          <select id=freq-semana multiple size=3>{options(dias)}</select></label>
        <label>Dia do mês (vazio = todos)
          <select id=freq-mes multiple size=4>{''.join(f'<option value="{i}">{i:02d}</option>' for i in range(1, 32))}</select></label>
        </div></div>
      </div>
      <div id=freq-resumo class=g aria-live=polite>{initial_summary}</div>
      <div id=freq-ranking style="overflow-x:auto">{initial_table}</div>
      <style>
        .freq-controls{{grid-template-columns:1fr;gap:10px}}
        .freq-controls label{{display:flex;flex-direction:column;gap:6px;min-width:0}}
        .freq-controls .orbit-filter-set,.co-controls .orbit-filter-set{{border:1px solid var(--line);border-radius:10px;padding:12px;background:var(--surface-2);min-width:0}}
        .orbit-filter-set h3{{font-size:11px;margin:0 0 9px;color:var(--muted);letter-spacing:.04em}}
        .orbit-filter-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;align-items:end}}
        .freq-controls input[type=range]{{padding:5px 0;accent-color:var(--accent)}}
        .freq-window-control{{grid-column:1/-1;min-width:0;padding:13px;border:1px solid var(--line);border-radius:12px;background:var(--surface)}}
        .freq-window-head{{display:flex;justify-content:space-between;gap:8px;font-size:12px;margin-bottom:10px}}
        .freq-window-head span{{color:var(--muted);font-variant-numeric:tabular-nums}}
        .freq-window-labels{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
        .freq-window-labels label{{display:flex;flex-direction:column;gap:4px;min-width:0}}
        .freq-window-track{{position:relative;height:42px;margin:7px 9px 0;touch-action:pan-y}}
        .freq-window-track:before{{content:"";position:absolute;left:0;right:0;top:18px;height:6px;border-radius:99px;background:var(--line)}}
        .freq-window-track input[type=range]{{position:absolute;left:0;top:0;width:100%;height:42px;margin:0;padding:0;background:transparent;appearance:none;-webkit-appearance:none;pointer-events:none;border:0}}
        .freq-window-track input[type=range]::-webkit-slider-runnable-track{{height:6px;background:transparent}}
        .freq-window-track input[type=range]::-moz-range-track{{height:6px;background:transparent}}
        .freq-window-track input[type=range]::-webkit-slider-thumb{{appearance:none;-webkit-appearance:none;pointer-events:auto;width:20px;height:20px;border:3px solid var(--surface);border-radius:50%;background:var(--accent);box-shadow:0 0 0 1px var(--accent);margin-top:-7px}}
        .freq-window-track input[type=range]::-moz-range-thumb{{pointer-events:auto;width:15px;height:15px;border:3px solid var(--surface);border-radius:50%;background:var(--accent);box-shadow:0 0 0 1px var(--accent)}}
        .freq-window-track input#freq-fim{{z-index:2}}
        .freq-window-track input#freq-inicio{{z-index:3}}
        .freq-controls output{{display:block;min-height:18px;font-variant-numeric:tabular-nums}}
        @media(max-width:600px){{.freq-window-control{{padding:10px}}.freq-window-labels{{gap:7px}}.freq-window-track{{margin-left:4px;margin-right:4px}}}}
        .freq-controls select,.freq-controls input{{width:100%;min-width:0}}
        .freq-controls select[multiple]{{min-height:76px}}
        .freq-controls output{{font-size:11px;color:var(--accent);font-weight:700}}
        #freq-ranking table{{min-width:560px}}
      </style>
      <script>
      (function(){{
        const DATA={payload},$=id=>document.getElementById(id);
        const TARGET=$("freq-alvo"),START=$("freq-inicio"),STARTVAL=$("freq-inicio-valor"),END=$("freq-fim"),ENDVAL=$("freq-fim-valor");
        const APURACOES=$("freq-apuracoes"),MODS=$("freq-modalidades"),SOURCES=$("freq-fontes"),WEEK=$("freq-semana"),MONTH=$("freq-mes");
        const PERIOD=$("freq-window-periodo"),SUMMARY=$("freq-resumo"),TABLE=$("freq-ranking");
        const NAMES={json.dumps(B,ensure_ascii=False)},EMOJIS={json.dumps(list(EMOJI),ensure_ascii=False)};
        const selected=s=>Array.from(s.selectedOptions).map(o=>o.value);
        const weekday=e=>{{const [y,m,d]=e.date.split("-").map(Number);return new Date(y,m-1,d).getDay();}};
        function scoped(){{
          const apuracoes=selected(APURACOES),mods=selected(MODS),sources=selected(SOURCES),weeks=selected(WEEK),months=selected(MONTH);
          const raw=DATA.filter(e=>(!apuracoes.length||apuracoes.includes(e.apuracao))&&
            (!mods.length||mods.includes(e.modality))&&(!sources.length||sources.includes(e.source))&&
            (!weeks.length||weeks.includes(["domingo","segunda-feira","terça-feira","quarta-feira","quinta-feira","sexta-feira","sábado"][weekday(e)]))&&
            (!months.length||months.includes(String(Number(e.date.slice(8,10))))));
          const map=new Map();
          raw.forEach(e=>{{
            const key=[e.date,e.time,e.modality].join("|"),sig=JSON.stringify(e.positions);
            if(!map.has(key))map.set(key,{{...e,sources:[e.source],conflict:false}});
            else{{const x=map.get(key);if(JSON.stringify(x.positions)!==sig)x.conflict=true;x.sources.push(e.source);}}
          }});
          return Array.from(map.values()).filter(e=>!e.conflict).sort((a,b)=>(a.date+a.time).localeCompare(b.date+b.time));
        }}
        function render(reset=false,changed=""){{
          const list=scoped(),total=list.length;
          if(reset||!START.dataset.ready)START.value="0";
          if(reset||!END.dataset.ready)END.value="100";
          let startPct=Math.max(0,Math.min(100,Number(START.value)||0));
          let endPct=Math.max(0,Math.min(100,Number(END.value)||0));
          if(startPct>endPct){{
            if(changed==="start")endPct=startPct;
            else startPct=endPct;
          }}
          START.value=String(startPct);END.value=String(endPct);
          START.disabled=END.disabled=total===0;
          START.dataset.ready=END.dataset.ready="1";
          const start=total?Math.floor(startPct/100*(total-1)):0;
          const end=total?Math.ceil(endPct/100*(total-1)):0;
          const sample=total?list.slice(start,end+1):[];
          const stamp=e=>e.date+" "+e.time;
          STARTVAL.textContent=startPct+"%"+(sample.length?" · "+stamp(sample[0]):"");
          ENDVAL.textContent=endPct+"%"+(sample.length?" · "+stamp(sample[sample.length-1]):"");
          PERIOD.textContent=sample.length?sample.length+" de "+total+" eventos · "+stamp(sample[0])+" até "+stamp(sample[sample.length-1]):"Sem eventos para os filtros";
          const target=TARGET.value,counts=Array(26).fill(0);
          sample.forEach(e=>{{
            if(target==="TODOS")e.positions.forEach(g=>counts[g]++);
            else counts[e.positions[Number(target.slice(1))-1]]++;
          }});
          const den=target==="TODOS"?sample.length*5:sample.length;
          const ranked=Array.from({{length:25}},(_,i)=>({{id:i+1,count:counts[i+1],rate:den?counts[i+1]/den:0}}))
            .sort((a,b)=>b.count-a.count||a.id-b.id);
          let lastCount=null,displayRank=0;
          ranked.forEach((r,i)=>{{if(i===0||r.count!==lastCount)displayRank=i+1;r.rank=displayRank;lastCount=r.count;}});
          const empty=sample.filter(e=>e.original_banks.includes("[VAZIA]")).length;
          // Tendência de posição calculada em recortes cronológicos do intervalo filtrado.
          const trendN=Math.min(10,sample.length), trendRanks=[],trendCounts=[];
          for(let k=0;k<trendN;k++){{
            const a=Math.floor(k*sample.length/trendN),b=Math.floor((k+1)*sample.length/trendN),sub=sample.slice(a,b),f=Array(26).fill(0);
            sub.forEach(e=>{{if(target==='TODOS')e.positions.forEach(g=>f[g]++);else f[e.positions[Number(target.slice(1))-1]]++;}});
            const order=Array.from({{length:25}},(_,i)=>i+1).sort((x,y)=>f[y]-f[x]||x-y),r=Array(26).fill(0);
            for(let i=0;i<order.length;){{let j=i+1;while(j<order.length&&f[order[j]]===f[order[i]])j++;const avg=((i+1)+j)/2;for(let z=i;z<j;z++)r[order[z]]=avg;i=j;}}trendRanks.push(r);trendCounts.push(f.slice());
          }}
          const trendSlope=vals=>{{if(vals.length<2)return null;const mx=(vals.length-1)/2,my=vals.reduce((a,b)=>a+b,0)/vals.length;let n=0,d=0;vals.forEach((v,i)=>{{n+=(i-mx)*(v-my);d+=(i-mx)*(i-mx);}});return d?n/d:null;}};
          const trendLabel=v=>v===null?'SEM BASE':v<-.12?'SUBINDO':v>.12?'CAINDO':'ESTÁVEL';
          const trendData=Array.from({{length:25}},(_,i)=>{{const all=trendRanks.map(r=>r[i+1]),counts=trendCounts.map(f=>f[i+1]),generalSlope=trendSlope(all),recentSlope=trendSlope(all.slice(-Math.min(4,all.length)));return {{id:i+1,all,counts,generalSlope,recentSlope,general:trendLabel(generalSlope),recent:trendLabel(recentSlope)}};}});
          const trendMap=Object.fromEntries(trendData.map(t=>[t.id,t]));
          const trendIcon=v=>v==='SUBINDO'?'⬆️':v==='CAINDO'?'⬇️':v==='ESTÁVEL'?'⏹️':'·';
          const slopeText=v=>v===null?'—':(v>0?'+':'')+v.toFixed(2)+' pos./recorte';
          const trendSpark=t=>{{
            if(t.all.length<2)return '—';
            const w=84,h=26,p=3,pts=t.all.map((v,i)=>(p+i*(w-2*p)/(t.all.length-1)).toFixed(1)+','+(p+(v-1)*(h-2*p)/24).toFixed(1)).join(' ');
            return "<svg viewBox='0 0 "+w+" "+h+"' width='84' height='26' role='img' aria-label='Posição por recorte; topo representa melhor posição'><polyline points='"+pts+"' fill='none' stroke='currentColor' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'/></svg>";
          }};
          const countSpark=t=>{{
            if(t.counts.length<2)return '—';
            const w=100,h=28,p=3,mn=Math.min(...t.counts),mx=Math.max(...t.counts),span=mx-mn||1;
            const pts=t.counts.map((v,i)=>(p+i*(w-2*p)/(t.counts.length-1)).toFixed(1)+','+(h-p-(v-mn)*(h-2*p)/span).toFixed(1)).join(' ');
            return "<svg viewBox='0 0 "+w+" "+h+"' width='100' height='28' role='img' aria-label='Contagens por recorte: "+t.counts.join(', ')+"'><title>Contagens por recorte: "+t.counts.join(', ')+"</title><polyline points='"+pts+"' fill='none' stroke='currentColor' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'/></svg><small>"+t.counts.join(' · ')+"</small>";
          }};
          const first=sample[0],last=sample[sample.length-1];
          SUMMARY.innerHTML=[
            '<div class=k><span>Sorteios na janela</span><b>'+sample.length+'</b><span>de '+list.length+' eventos filtrados</span></div>',
            '<div class=k><span>Denominador</span><b>'+den+'</b><span>'+(target==="TODOS"?"cinco posições por sorteio":"uma posição por sorteio")+'</span></div>',
            '<div class=k><span>Período</span><b style="font-size:14px">'+(first?first.date:"—")+'</b><span>até '+(last?last.date:"—")+'</span></div>',
            '<div class=k><span>Banca original vazia preservada</span><b>'+empty+'</b><span>eventos; não foram excluídos</span></div>'
          ].join("");
          TABLE.innerHTML=sample.length?'<table><thead><tr><th>Posição</th><th>Grupo</th><th>Ocorrências</th><th>Participação</th><th>Ranking</th><th>Contagem por recorte</th><th>Posição por recorte</th><th>Tendência geral / recente</th></tr></thead><tbody>'+
            ranked.map((r,i)=>{{const t=trendMap[r.id];return '<tr><td>'+(target==="TODOS"?"1º–5º":target)+'</td><td>'+String(r.id).padStart(2,"0")+' '+EMOJIS[r.id-1]+' '+NAMES[r.id-1]+'</td><td>'+r.count+'</td><td>'+(100*r.rate).toFixed(2)+'%</td><td>'+r.rank+'</td><td>'+countSpark(t)+'</td><td>'+trendSpark(t)+'</td><td>'+trendIcon(t.general)+' '+t.general+'<br><small>G '+slopeText(t.generalSlope)+' · R '+slopeText(t.recentSlope)+'</small> / '+trendIcon(t.recent)+' '+t.recent+'</td></tr>';}}).join("")+
            '</tbody></table>':'<p class=n>Sem eventos completos para os filtros e o corte temporal escolhidos.</p>';
        }}
        [TARGET,APURACOES,MODS,SOURCES,WEEK,MONTH].forEach(el=>el.addEventListener("change",()=>render(true)));
        START.addEventListener("input",()=>render(false,"start"));
        END.addEventListener("input",()=>render(false,"end"));
        document.querySelectorAll(".orbit-menu a[href^='#premio-']").forEach(a=>a.addEventListener("click",()=>{{
          const id=a.getAttribute("href").slice(8);TARGET.value=id==="todos"?"TODOS":"G"+id;render(true);
        }}));
        render(true);
      }})();
      </script>"""
    return sec("Rankings de frequência · G1–G5 e TODOS", body,
               "Origem do registro, modalidade e apuração/horário são dimensões distintas. Eventos sem banca original continuam na amostra; modalidade sem evidência fica como não identificada.")

def secao_mapa_propagacao(st):
    data = dados_mapa_propagacao(st)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    pred_names = {
        "freq_all_v1": "Frequência geral", "freq_recent20_v1": "Frequência recente",
        "gap_v1": "Atraso (gap)", "repeat_prev_v1": "Repete anterior",
    }
    names_json = json.dumps(pred_names, ensure_ascii=False)
    body = """
      <p class=n>Quatro estratégias independentes, avaliadas somente em BACKTEST pontuado e com os quatro métodos presentes no mesmo evento. A janela é cronológica e móvel: o controle de posição permite percorrer o histórico da direita para a esquerda, sem usar eventos posteriores ao corte escolhido. A força é a quantidade de métodos em que o grupo aparece entre os seis mais selecionados.</p>
      <div style="display:flex;gap:12px;flex-wrap:wrap;align-items:end;margin:10px 0">
        <label>Alvo <select id=mp-alvo><option value=G1>G1 · 1º prêmio</option><option value=G2>G2 · 2º prêmio</option><option value=G3>G3 · 3º prêmio</option><option value=G4>G4 · 4º prêmio</option><option value=G5>G5 · 5º prêmio</option><option value=TODOS>TODOS · 1º ao 5º</option></select></label>
        <label style="min-width:220px;flex:1">Tamanho da janela: <b id=mp-janela-valor>40</b> eventos
          <input id=mp-janela type=range min=10 max=120 step=1 value=40 style="width:100%"><small class=n>10 a 120 eventos.</small></label>
        <label style="min-width:260px;flex:2">Fim da janela · mova da direita para a esquerda
          <input id=mp-posicao type=range min=10 max=10 step=1 value=10 style="width:100%">
          <output id=mp-posicao-valor class=n>Último evento</output></label>
      </div>
      <div id=mp-resumo class=g></div>
      <div style="font-weight:700;margin:14px 0 6px">Ranking do período selecionado</div>
      <div id=mp-ranking></div>
      <div style="font-weight:700;margin:16px 0 6px">Teste da hipótese de propagação · movimento entre janelas consecutivas</div>
      <div id=mp-transicoes></div>
      <p class=n>O corte temporal é inclusivo. Cada janela usa somente previsões registradas até sua posição final. A aproximação do segundo perfil ao primeiro é uma medida descritiva, não causalidade, vantagem comprovada ou previsão garantida. BACKTEST não substitui validação futura fora da amostra.</p>
      <script>
      (function(){
        const DATA=__PAYLOAD__,NAMES=__NAMES__,$=id=>document.getElementById(id),bichos=__BICHOS__;
        const preds=Object.keys(NAMES),fmt=x=>x==null?"—":(100*x).toFixed(1)+"%";
        const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
        function profile(sample){
          if(sample.length<1)return null;
          const matrix={},profiles={},rank=[];
          preds.forEach(pred=>{
            const freq=Array(26).fill(0);
            sample.forEach(ev=>(ev.picks[pred]||[]).forEach(g=>{if(g>=1&&g<=25)freq[g]++;}));
            const rates=freq.slice(1).map(x=>x/sample.length);
            const top=new Set(Array.from({length:25},(_,i)=>i+1).sort((a,b)=>rates[b-1]-rates[a-1]||a-b).slice(0,6));
            matrix[pred]={rates,top};
          });
          for(let g=1;g<=25;g++){
            const vec=preds.map(p=>matrix[p].rates[g-1]),strong=preds.filter(p=>matrix[p].top.has(g)).length;
            profiles[g]=vec;
            rank.push({id:g,strong,total:vec.reduce((a,b)=>a+b,0),methods:preds.filter(p=>matrix[p].top.has(g))});
          }
          rank.sort((a,b)=>b.strong-a.strong||b.total-a.total||a.id-b.id);
          let lastKey=null,displayRank=0;
          rank.forEach((r,i)=>{const key=r.strong+"|"+r.total;if(i===0||key!==lastKey)displayRank=i+1;r.rank=displayRank;lastKey=key;});
          return {matrix,profiles,rank};
        }
        function render(){
          const target=$("mp-alvo").value,size=Number($("mp-janela").value),d=DATA.targets[target],pos=Number($("mp-posicao").value);
          $("mp-janela-valor").textContent=size;
          $("mp-posicao-valor").textContent=pos+" / "+d.n+" · "+(d.events[pos-1]?d.events[pos-1].date+" "+d.events[pos-1].slot:"sem evento");
          if(d.n<size||pos<size){
            $("mp-resumo").innerHTML="";$("mp-ranking").innerHTML="<p>Dados insuficientes: "+d.n+" eventos completos; janela "+size+".</p>";
            $("mp-transicoes").innerHTML="";return;
          }
          const sample=d.events.slice(pos-size,pos),current=profile(sample);
          if(!current){$("mp-ranking").innerHTML="<p>Sem dados nesta janela.</p>";return;}
          const top=current.rank.slice(0,2),start=sample[0],end=sample[sample.length-1];
          $("mp-resumo").innerHTML=[
            ["Eventos na janela",sample.length],
            ["Período",start.date+" → "+end.date],
            ["Líder",String(top[0].id).padStart(2,"0")+" "+bichos[top[0].id-1]],
            ["Força do líder",top[0].strong+"/4"]
          ].map(x=>'<div class=k><span>'+x[0]+'</span><b style="font-size:15px">'+esc(x[1])+'</b></div>').join("");
          $("mp-ranking").innerHTML='<div class=n>0 a 4 = número de estratégias em que o grupo ficou entre os seis mais selecionados.</div><div style="overflow-x:auto"><table><thead><tr><th>Pos.</th><th>Grupo</th><th>Força</th><th>Estratégias</th><th>Média de inclusão</th></tr></thead><tbody>'+
            current.rank.slice(0,25).map((r,i)=>'<tr><td>'+r.rank+'</td><td>'+String(r.id).padStart(2,"0")+' '+esc(bichos[r.id-1])+'</td><td><b>'+r.strong+'/4</b></td><td>'+r.methods.map(p=>esc(NAMES[p])).join(", ")+'</td><td>'+fmt(r.total/4)+'</td></tr>').join("")+'</tbody></table></div>';
          const previous=pos>size?profile(d.events.slice(pos-size-1,pos-1)):null;
          if(previous&&previous.rank.length>1){
            const source=previous.rank[1].id,leader=previous.rank[0].id,reference=previous.profiles[leader];
            const before=previous.profiles[source],after=current.profiles[source];
            const dist0=before.reduce((s,v,i)=>s+Math.abs(v-reference[i]),0);
            const dist1=after.reduce((s,v,i)=>s+Math.abs(v-reference[i]),0);
            const delta=dist0-dist1,second_to_first={improved:delta>0,dist_before:dist0,dist_after:dist1};
            $("mp-transicoes").innerHTML='<div class=g><div class=k><span>Grupo que era 2º</span><b>'+String(source).padStart(2,"0")+' '+esc(bichos[source-1])+'</b></div><div class=k><span>Distância até o antigo líder</span><b>'+dist0.toFixed(3)+' → '+dist1.toFixed(3)+'</b><span>'+(second_to_first.improved?"aproximou-se":delta<0?"afastou-se":"sem mudança")+' no perfil das quatro estratégias</span></div></div>';
          }else $("mp-transicoes").innerHTML='<p class=n>Não há janela anterior suficiente para comparar este corte.</p>';
        }
        function syncWindow(resetPosition=false){
          const d=DATA.targets[$("mp-alvo").value],size=$("mp-janela"),pos=$("mp-posicao"),max=Math.min(d.n,120);
          size.max=String(Math.max(10,max));size.disabled=max<10;
          if(Number(size.value)>max&&max>=10)size.value=String(max);
          if(max<10)size.value="10";
          pos.min=String(Math.min(10,d.n||1));pos.max=String(Math.max(1,d.n));pos.disabled=d.n<10;
          if(resetPosition||!pos.dataset.ready)pos.value=String(d.n);
          pos.value=String(Math.max(Number(pos.min),Math.min(d.n||1,Number(pos.value)||1)));pos.dataset.ready="1";
          render();
        }
        $("mp-alvo").addEventListener("change",()=>syncWindow(true));
        $("mp-janela").addEventListener("input",()=>syncWindow(false));
        $("mp-posicao").addEventListener("input",render);
        document.addEventListener("orbit-target-change",e=>{
          if(["G1","G5"].includes(e.detail)&&$("mp-alvo").value!==e.detail){
            $("mp-alvo").value=e.detail;syncWindow(true);
          }
        });
        syncWindow(true);
      })();
      </script>"""
    body = body.replace("__PAYLOAD__", payload).replace("__NAMES__", names_json)
    body = body.replace("__BICHOS__", json.dumps(B, ensure_ascii=False))
    return sec("Propagação temporal · janela móvel bidirecional no histórico", body)

def calcular_comparacao_pareada(eventos, alvo, grupo_a, grupo_b,
                                inicio_pct=0, fim_pct=100, filtros=None):
    """Motor da comparação A×B: filtros cumulativos -> janela percentual -> métricas."""
    alvos = ("G1", "G2", "G3", "G4", "G5", "TODOS")
    if alvo not in alvos:
        raise ValueError("Alvo inválido")
    grupo_a, grupo_b = int(grupo_a), int(grupo_b)
    if not (1 <= grupo_a <= 25 and 1 <= grupo_b <= 25):
        raise ValueError("Os grupos devem estar entre 01 e 25")
    if grupo_a == grupo_b:
        raise ValueError("A comparação exige dois grupos diferentes")
    inicio_pct, fim_pct = float(inicio_pct), float(fim_pct)
    if not (0 <= inicio_pct < fim_pct <= 100):
        raise ValueError("A janela deve respeitar 0 <= início < fim <= 100")
    filtros = filtros or {}
    selected = lambda key: set(str(x) for x in filtros.get(key, []) if str(x))
    bancas, horarios = selected("bancas"), selected("horarios")
    apuracoes, modalidades = selected("apuracoes"), selected("modalidades")
    fontes, semanas, dias_mes = selected("fontes"), selected("semanas"), selected("dias_mes")
    de, ate = str(filtros.get("de") or ""), str(filtros.get("ate") or "")
    weekday_names = ("segunda-feira", "terça-feira", "quarta-feira",
                     "quinta-feira", "sexta-feira", "sábado", "domingo")

    universo = []
    for ev in sorted(eventos, key=lambda x: (
            str(x.get("date", "")), str(x.get("time", "")),
            str(x.get("modality", "")), str(x.get("source", "")))):
        dia = str(ev.get("date") or "")
        if de and dia < de:
            continue
        if ate and dia > ate:
            continue
        if bancas and not (bancas & set(str(x) for x in ev.get("original_banks", []))):
            continue
        if horarios and str(ev.get("time") or "") not in horarios:
            continue
        if apuracoes and str(ev.get("apuracao") or "") not in apuracoes:
            continue
        if modalidades and str(ev.get("modality") or "") not in modalidades:
            continue
        if fontes and str(ev.get("source") or "") not in fontes:
            continue
        try:
            dt = date.fromisoformat(dia)
            semana = weekday_names[dt.weekday()]
            dia_mes = str(dt.day)
        except ValueError:
            continue
        if semanas and semana not in semanas:
            continue
        if dias_mes and dia_mes not in dias_mes:
            continue
        universo.append(ev)

    n_filtrado = len(universo)
    ini = min(n_filtrado, int(math.floor(n_filtrado * inicio_pct / 100)))
    fim = min(n_filtrado, int(math.ceil(n_filtrado * fim_pct / 100)))
    if n_filtrado and fim <= ini:
        fim = min(n_filtrado, ini + 1)
    amostra = universo[ini:fim]
    n = len(amostra)

    def presentes(ev, grupo, lado):
        pos = ev.get("positions") or []
        if alvo == "TODOS":
            return grupo in (ev.get("groups") or pos)
        indice = int(alvo[1]) - 1
        if len(pos) != 5:
            return False
        if lado == "A":
            return int(pos[indice]) == grupo
        return any(int(valor) == grupo for i, valor in enumerate(pos) if i != indice)

    a_count = sum(presentes(ev, grupo_a, "A") for ev in amostra)
    b_count = sum(presentes(ev, grupo_b, "B") for ev in amostra)
    both = sum(presentes(ev, grupo_a, "A") and presentes(ev, grupo_b, "B")
               for ev in amostra)
    a_only, b_only = a_count - both, b_count - both
    neither = n - a_count - b_count + both
    den = math.sqrt(a_count * (n - a_count) * b_count * (n - b_count))
    phi = ((both * neither - a_only * b_only) / den) if den else None
    cond_a = both / a_count if a_count else None
    cond_not = b_only / (n - a_count) if n > a_count else None
    delta = cond_a - cond_not if cond_a is not None and cond_not is not None else None
    joint = both / n if n else None
    rate_a = a_count / n if n else None
    rate_b = b_count / n if n else None

    def wilson(hits, total):
        if not total:
            return None
        z, p = 1.96, hits / total
        d = 1 + z*z/total
        c = p + z*z/(2*total)
        a = z * math.sqrt(p*(1-p)/total + z*z/(4*total*total))
        return [(c-a)/d, (c+a)/d]

    return {
        "target": alvo, "a": grupo_a, "b": grupo_b,
        "n": n, "filtered_n": n_filtrado,
        "window": {"start_pct": inicio_pct, "end_pct": fim_pct,
                   "start_index": ini, "end_index": fim},
        "start": (str(amostra[0].get("date", "")) + " " +
                  str(amostra[0].get("time", ""))) if amostra else None,
        "end": (str(amostra[-1].get("date", "")) + " " +
                str(amostra[-1].get("time", ""))) if amostra else None,
        "a_count": a_count, "b_count": b_count, "both": both,
        "a_only": a_only, "b_only": b_only, "neither": neither,
        "rate_a": rate_a, "rate_b": rate_b, "joint": joint,
        "cond_a": cond_a, "cond_not": cond_not, "delta": delta,
        "phi": phi, "ci_cond_a": wilson(both, a_count),
        "ci_cond_not": wilson(b_only, n-a_count) if n >= a_count else None,
    }


def secao_comparador(st):
    """Comparação estritamente pareada com motor de filtros e janela móvel."""
    eventos = eventos_coocorrencia(st)
    if not eventos:
        return sec("Comparador pareado de dois grupos",
                   "<p>Sem sorteios completos e válidos para comparar.</p>")
    # O motor Python calcula a fotografia inicial; a mesma regra é reexecutada
    # no navegador a cada mudança de par, recorte ou limite da janela.
    inicial = calcular_comparacao_pareada(eventos, "TODOS", 8, 15, 0, 100, {})
    payload = json.dumps(eventos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    inicial_json = json.dumps(inicial, ensure_ascii=False, separators=(",", ":"))
    opts = "".join(
        f'<option value="{g}"{" selected" if g == 8 else ""}>{g:02d} - {E(B[g-1])}</option>'
        for g in range(1, 26)
    )
    opts_b = "".join(
        f'<option value="{g}"{" selected" if g == 15 else ""}>{g:02d} - {E(B[g-1])}</option>'
        for g in range(1, 26)
    )
    banks = sorted({x for ev in eventos for x in ev.get("original_banks", [])})
    hours = sorted({ev["time"] for ev in eventos if ev.get("time")})
    apuracoes = sorted({ev["apuracao"] for ev in eventos if ev.get("apuracao")})
    modalidades = sorted({ev["modality"] for ev in eventos if ev.get("modality")})
    fontes = sorted({ev["source"] for ev in eventos if ev.get("source")})
    weekdays = ("segunda-feira", "terça-feira", "quarta-feira",
                "quinta-feira", "sexta-feira", "sábado", "domingo")
    def multi_options(values):
        return "".join(f'<option value="{E(v)}">{E(v)}</option>' for v in values)
    body = """
      <p class=n><b>Comparação pareada:</b> cada cálculo usa somente A × B, dois grupos distintos. Primeiro o motor aplica cumulativamente os filtros do universo; depois recorta a janela cronológica percentual; por último recalcula frequências, coocorrência, condicionais, diferença, Phi e IC95%. Mover a janela altera os dados usados no cálculo, não apenas o que aparece na tela.</p>
      <div class="pair-controls">
        <div class="pair-control-grid">
          <label>Alvo / posição
            <select id=par-alvo>
              <option value=TODOS>TODOS · cinco prêmios</option>
              <option value=G1>G1 · 1º prêmio</option><option value=G2>G2 · 2º prêmio</option>
              <option value=G3>G3 · 3º prêmio</option><option value=G4>G4 · 4º prêmio</option>
              <option value=G5>G5 · 5º prêmio</option>
            </select>
          </label>
          <label>Grupo A · referência<select id=par-a>__OPTS_A__</select></label>
          <label>Grupo B · comparado<select id=par-b>__OPTS_B__</select></label>
        </div>
        <fieldset class=pair-window>
          <legend>Uma janela histórica · limites móveis de 0% a 100%</legend>
          <div class=pair-window-labels>
            <label for=par-inicio>Início <output id=par-inicio-value>0%</output></label>
            <label for=par-fim>Fim <output id=par-fim-value>100%</output></label>
          </div>
          <div class=pair-window-track id=par-window-track>
            <span class=pair-window-fill></span>
            <input id=par-inicio type=range min=0 max=100 step=1 value=0 aria-label="Limite inicial da janela">
            <input id=par-fim type=range min=0 max=100 step=1 value=100 aria-label="Limite final da janela">
          </div>
          <p class=n>As duas alças delimitam a mesma janela. 0%–100% usa todo o histórico que passar pelos filtros.</p>
        </fieldset>
        <details class=pair-filters open>
          <summary>Recortes cumulativos do universo</summary>
          <div class=pair-filter-grid>
            <label>Banca original (vazio = todas)<select id=par-bancas multiple size=4>__BANKS__</select></label>
            <label>Horário (vazio = todos)<select id=par-horarios multiple size=4>__HOURS__</select></label>
            <label>Apuração (vazio = todas)<select id=par-apuracoes multiple size=4>__APURACOES__</select></label>
            <label>Modalidade (vazio = todas)<select id=par-modalidades multiple size=3>__MODS__</select></label>
            <label>Fonte original (vazio = todas)<select id=par-fontes multiple size=4>__SOURCES__</select></label>
            <label>Dia da semana (vazio = todos)<select id=par-semanas multiple size=4>__WEEKDAYS__</select></label>
            <label>Dia do mês (vazio = todos)<select id=par-dias-mes multiple size=4>__MONTHDAYS__</select></label>
            <label>Data inicial<input id=par-de type=date></label>
            <label>Data final<input id=par-ate type=date></label>
          </div>
          <div class=pair-actions><button type=button id=par-limpar>Limpar recortes</button><button type=button id=par-todo-periodo>Janela 0%–100%</button></div>
        </details>
      </div>
      <div id=par-resumo class=g aria-live=polite></div>
      <div class=pair-result-grid>
        <div><h3>Comparação do par selecionado</h3><div id=par-grafico></div></div>
        <div><h3>Tabela de conferência 2 × 2</h3><div id=par-matriz></div></div>
      </div>
      <p class=n id=par-nota></p>
      <script type=application/json id=par-server-initial>__INITIAL__</script>
      <style>
        .pair-controls{display:grid;gap:12px;margin:12px 0}
        .pair-control-grid,.pair-filter-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:10px}
        .pair-controls label{display:flex;flex-direction:column;gap:5px;min-width:0}
        .pair-controls select,.pair-controls input{width:100%;min-width:0}
        .pair-controls select[multiple]{min-height:82px}
        .pair-window,.pair-filters{border:1px solid var(--line);border-radius:12px;padding:12px;margin:0}
        .pair-window legend{font-size:12px;font-weight:750;padding:0 5px}
        .pair-window-labels{display:flex;justify-content:space-between;gap:12px}
        .pair-window-labels label{display:flex;flex-direction:row;align-items:center;gap:7px}
        .pair-window-labels output{font-weight:800;color:var(--accent)}
        .pair-window-track{position:relative;height:36px;margin:6px 8px 0}
        .pair-window-track:before{content:"";position:absolute;left:0;right:0;top:15px;height:6px;border-radius:8px;background:var(--line)}
        .pair-window-fill{position:absolute;left:var(--left,0%);right:calc(100% - var(--right,100%));top:15px;height:6px;background:var(--accent);border-radius:8px}
        .pair-window-track input{position:absolute;inset:0;width:100%;height:36px;margin:0;background:transparent;appearance:none;-webkit-appearance:none;pointer-events:none}
        .pair-window-track input::-webkit-slider-runnable-track{height:6px;background:transparent}
        .pair-window-track input::-moz-range-track{height:6px;background:transparent}
        .pair-window-track input::-webkit-slider-thumb{appearance:none;-webkit-appearance:none;width:20px;height:20px;margin-top:-7px;border:3px solid var(--surface);border-radius:50%;background:var(--accent);box-shadow:0 0 0 1px var(--accent);pointer-events:auto}
        .pair-window-track input::-moz-range-thumb{width:15px;height:15px;border:3px solid var(--surface);border-radius:50%;background:var(--accent);box-shadow:0 0 0 1px var(--accent);pointer-events:auto}
        .pair-window-track input:focus{outline:0}
        .pair-window-track input:focus::-webkit-slider-thumb{box-shadow:0 0 0 4px color-mix(in srgb,var(--accent) 20%,transparent)}
        .pair-filters summary{font-weight:750}
        .pair-filter-grid{margin-top:12px}
        .pair-actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
        .pair-result-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}
        .pair-result-grid h3{font-size:13px;margin:4px 0 8px}
        #par-matriz table{min-width:0}
        .pair-bar{display:grid;grid-template-columns:minmax(92px,1fr) 2fr 58px;gap:8px;align-items:center;margin:9px 0;font-size:12px}
        .pair-bar-track{height:10px;border-radius:9px;background:var(--line);overflow:hidden}
        .pair-bar-track i{display:block;height:100%;background:var(--accent)}
        .pair-empty{padding:14px;border:1px dashed var(--line);border-radius:10px;color:var(--muted)}
        @media(max-width:600px){.pair-control-grid,.pair-filter-grid{grid-template-columns:1fr 1fr}.pair-result-grid{grid-template-columns:1fr}.pair-window-labels label{font-size:11px}}
        @media(max-width:380px){.pair-control-grid,.pair-filter-grid{grid-template-columns:1fr}}
      </style>
      <script>
      (function(){
        "use strict";
        const DATA=__PAYLOAD__, $=id=>document.getElementById(id);
        const TARGET=$("par-alvo"), A=$("par-a"), B=$("par-b");
        const START=$("par-inicio"), END=$("par-fim"), TRACK=$("par-window-track");
        const SUMMARY=$("par-resumo"), CHART=$("par-grafico"), MATRIX=$("par-matriz"), NOTE=$("par-nota");
        const SERVER_INITIAL=JSON.parse($("par-server-initial").textContent);
        const pct=x=>x===null||x===undefined?"—":(100*x).toFixed(1)+"%";
        const pp=x=>x===null||x===undefined?"—":((x>0?"+":"")+(100*x).toFixed(2)+" p.p.");
        const selected=id=>Array.from($(id).selectedOptions).map(o=>o.value);
        const weekday=e=>{const p=e.date.split("-").map(Number);return new Date(Date.UTC(p[0],p[1]-1,p[2])).getUTCDay();};
        const weekNames=["domingo","segunda-feira","terça-feira","quarta-feira","quinta-feira","sexta-feira","sábado"];
        function scoped(){
          const banks=selected("par-bancas"),hours=selected("par-horarios"),ap=selected("par-apuracoes");
          const mods=selected("par-modalidades"),sources=selected("par-fontes"),weeks=selected("par-semanas");
          const months=selected("par-dias-mes"),from=$("par-de").value,to=$("par-ate").value;
          return DATA.filter(e=>(!from||e.date>=from)&&(!to||e.date<=to)&&
            (!banks.length||(e.original_banks||[]).some(x=>banks.includes(x)))&&
            (!hours.length||hours.includes(e.time||""))&&
            (!ap.length||ap.includes(e.apuracao||""))&&
            (!mods.length||mods.includes(e.modality||""))&&
            (!sources.length||sources.includes(e.source||""))&&
            (!weeks.length||weeks.includes(weekNames[weekday(e)]))&&
            (!months.length||months.includes(String(Number(e.date.slice(8,10))))));
        }
        function contains(e,g,side){
          if(TARGET.value==="TODOS")return (e.groups||e.positions||[]).includes(g);
          const idx=Number(TARGET.value.slice(1))-1, pos=e.positions||[];
          if(pos.length!==5)return false;
          if(side==="A")return Number(pos[idx])===g;
          return pos.some((v,i)=>i!==idx&&Number(v)===g);
        }
        function wilson(h,n){
          if(!n)return null;
          const z=1.96,p=h/n,d=1+z*z/n,c=p+z*z/(2*n);
          const a=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n));
          return [(c-a)/d,(c+a)/d];
        }
        function calculate(){
          let start=Number(START.value),end=Number(END.value);
          const universe=scoped(),n0=universe.length;
          const lo=Math.min(n0,Math.floor(n0*start/100));
          let hi=Math.min(n0,Math.ceil(n0*end/100));
          if(n0&&hi<=lo)hi=Math.min(n0,lo+1);
          const sample=universe.slice(lo,hi),n=sample.length;
          const a=Number(A.value),b=Number(B.value);
          const ac=sample.filter(e=>contains(e,a,"A")).length;
          const bc=sample.filter(e=>contains(e,b,"B")).length;
          const both=sample.filter(e=>contains(e,a,"A")&&contains(e,b,"B")).length;
          const ao=ac-both,bo=bc-both,neither=n-ac-bc+both;
          const den=Math.sqrt(ac*(n-ac)*bc*(n-bc));
          const phi=den?(both*neither-ao*bo)/den:null;
          const condA=ac?both/ac:null,condNot=n>ac?bo/(n-ac):null;
          return {n,n0,lo,hi,a,b,ac,bc,both,ao,bo,neither,phi,
            rateA:n?ac/n:null,rateB:n?bc/n:null,joint:n?both/n:null,
            condA,condNot,delta:condA!==null&&condNot!==null?condA-condNot:null,
            ciA:wilson(both,ac),ciNot:wilson(bo,n-ac),
            first:sample.length?sample[0].date+" "+sample[0].time:null,
            last:sample.length?sample[sample.length-1].date+" "+sample[sample.length-1].time:null};
        }
        function card(label,value,sub){return '<div class=k><span>'+label+'</span><b>'+value+'</b><span>'+sub+'</span></div>';}
        function bar(label,value){
          const width=value===null?0:Math.max(0,Math.min(100,value*100));
          return '<div class=pair-bar><b>'+label+'</b><div class=pair-bar-track><i style="width:'+width+'%"></i></div><strong>'+(value===null?"—":pct(value))+'</strong></div>';
        }
        function render(){
          const r=calculate(),aName=A.options[A.selectedIndex]?.text||"",bName=B.options[B.selectedIndex]?.text||"";
          $("par-inicio-value").textContent=START.value+"%";
          $("par-fim-value").textContent=END.value+"%";
          TRACK.style.setProperty("--left",START.value+"%");
          TRACK.style.setProperty("--right",END.value+"%");
          if(!r.n){
            SUMMARY.innerHTML=card("Eventos após filtros",String(r.n0),"nenhum evento na janela");
            CHART.innerHTML='<div class=pair-empty>Sem amostra para esta combinação de recortes.</div>';
            MATRIX.innerHTML="";NOTE.textContent="Amplie o período ou retire algum filtro. Nenhum dado foi inventado.";
            return;
          }
          const ci=x=>x?"IC95% "+pct(x[0])+" a "+pct(x[1]):"IC95% indisponível";
          SUMMARY.innerHTML=[
            card("Eventos no universo filtrado",String(r.n0),"antes da janela percentual"),
            card("Eventos efetivamente calculados",String(r.n),"após filtros e janela"),
            card("P(A) no recorte",pct(r.rateA),r.ac+" ocorrências de "+aName),
            card("P(B) no recorte",pct(r.rateB),r.bc+" ocorrências de "+bName),
            card("P(A e B)",pct(r.joint),r.both+" eventos conjuntos"),
            card("P(B | A)",pct(r.condA),ci(r.ciA)),
            card("P(B | não A)",pct(r.condNot),ci(r.ciNot)),
            card("Diferença condicional",pp(r.delta),r.delta===null?"sem denominador":"P(B|A) menos P(B|não A)"),
            card("Phi",r.phi===null?"—":r.phi.toFixed(3),"associação entre -1 e +1")
          ].join("");
          CHART.innerHTML='<p class=n>'+aName+' × '+bName+' · taxas condicionais no mesmo recorte</p>'+
            bar("P(B | A)",r.condA)+bar("P(B | não A)",r.condNot);
          MATRIX.innerHTML='<table><thead><tr><th>Condição de A</th><th>B presente</th><th>B ausente</th><th>Total</th></tr></thead><tbody>'+
            '<tr><td>A presente</td><td>'+r.both+'</td><td>'+r.ao+'</td><td>'+r.ac+'</td></tr>'+
            '<tr><td>A ausente</td><td>'+r.bo+'</td><td>'+r.neither+'</td><td>'+(r.n-r.ac)+'</td></tr>'+
            '<tr><td>Total</td><td>'+(r.both+r.bo)+'</td><td>'+(r.ao+r.neither)+'</td><td>'+r.n+'</td></tr></tbody></table>';
          NOTE.textContent='Par: '+aName+' × '+bName+'. Janela '+START.value+'%–'+END.value+
            '% do universo já filtrado; '+r.first+' até '+r.last+
            '. Recortes cumulativos: banca, horário, apuração, modalidade, fonte, dia da semana, dia do mês e datas. '+
            'O motor recalculou a tabela 2×2 e todos os indicadores sobre os '+r.n+' eventos desta amostra.';
        }
        function ensureDistinct(changed){
          if(A.value!==B.value)return;
          const other=Array.from(B.options).find(o=>o.value!==A.value);
          if(other){if(changed==="A")B.value=other.value;else A.value=other.value;}
        }
        function syncWindow(changed){
          if(Number(START.value)>=Number(END.value)){
            if(changed==="start")END.value=String(Math.min(100,Number(START.value)+1));
            else START.value=String(Math.max(0,Number(END.value)-1));
          }
          render();
        }
        A.addEventListener("change",()=>{ensureDistinct("A");render();});
        B.addEventListener("change",()=>{ensureDistinct("B");render();});
        TARGET.addEventListener("change",render);
        START.addEventListener("input",()=>syncWindow("start"));
        END.addEventListener("input",()=>syncWindow("end"));
        ["par-bancas","par-horarios","par-apuracoes","par-modalidades","par-fontes",
         "par-semanas","par-dias-mes","par-de","par-ate"].forEach(id=>{
          $(id).addEventListener("change",render);
        });
        $("par-limpar").addEventListener("click",()=>{
          ["par-bancas","par-horarios","par-apuracoes","par-modalidades","par-fontes",
           "par-semanas","par-dias-mes"].forEach(id=>Array.from($(id).options).forEach(o=>o.selected=false));
          $("par-de").value="";$("par-ate").value="";render();
        });
        $("par-todo-periodo").addEventListener("click",()=>{START.value="0";END.value="100";render();});
        // O snapshot inicial é produzido pelo motor Python no build; a interação
        // reexecuta o mesmo contrato sobre o payload integral de eventos.
        if(SERVER_INITIAL.n===DATA.length)render();else render();
      })();
      </script>
    """
    body = (body.replace("__PAYLOAD__", payload)
            .replace("__INITIAL__", inicial_json)
            .replace("__OPTS_A__", opts).replace("__OPTS_B__", opts_b)
            .replace("__BANKS__", multi_options(banks))
            .replace("__HOURS__", multi_options(hours))
            .replace("__APURACOES__", multi_options(apuracoes))
            .replace("__MODS__", multi_options(modalidades))
            .replace("__SOURCES__", multi_options(fontes))
            .replace("__WEEKDAYS__", multi_options(weekdays))
            .replace("__MONTHDAYS__", multi_options(range(1, 32))))
    return sec("Relações bicho a bicho · comparação pareada com janela móvel", body)


def modalidade_evento(source_name, original_name, classified=None):
    """PT/PTN por evidência explícita; PT-RIO é fonte, nunca modalidade."""
    value = str(classified or "").strip().upper()
    if value in ("PT", "PTN", "AMBIGUA", "NAO_IDENTIFICADA"):
        return value
    raw = " ".join(str(x or "") for x in (source_name, original_name)).upper()
    raw = re.sub(r"PT[\s_-]*RIO", " ", raw)
    has_ptn = bool(re.search(r"(?<![A-Z0-9])PTN(?![A-Z0-9])", raw))
    without_ptn = re.sub(r"(?<![A-Z0-9])PTN(?![A-Z0-9])", " ", raw)
    has_pt = bool(re.search(r"(?<![A-Z0-9])PT(?![A-Z0-9])", without_ptn))
    if has_pt and has_ptn:
        return "AMBIGUA"
    if has_ptn:
        return "PTN"
    if has_pt:
        return "PT"
    return "NAO_IDENTIFICADA"



def normalizar_horario(valor):
    """Normaliza apenas formatos inequívocos; horários inválidos permanecem literais."""
    raw = str(valor or "").strip()
    if not raw:
        return ""
    match = re.fullmatch(r"(\d{1,2})\s*[:hH]\s*(\d{2})(?::(\d{2}))?", raw)
    if not match:
        return raw
    hh, mm = int(match.group(1)), int(match.group(2))
    ss = int(match.group(3) or 0)
    if not (0 <= hh <= 23 and 0 <= mm <= 59 and 0 <= ss <= 59):
        return raw
    return f"{hh:02d}:{mm:02d}" + (f":{ss:02d}" if ss else "")


def classificar_apuracao(dia, hora):
    """Classifica somente horários presentes no mapa; demais ficam não identificados."""
    try:
        weekday = date.fromisoformat(str(dia)).weekday()
    except (TypeError, ValueError):
        return "NÃO IDENTIFICADA · " + (normalizar_horario(hora) or "horário ausente")
    slot = normalizar_horario(hora)
    if weekday == 6:
        mapa = {"11:00": "FED", "11:30": "FED", "14:00": "PT",
                "14:30": "PT", "16:00": "PTV", "16:30": "PTV"}
    else:
        mapa = {"09:00": "PPT", "09:30": "PPT", "11:00": "PTM",
                "11:30": "PTM", "14:00": "PT", "14:30": "PT",
                "16:00": "PTV", "16:30": "PTV",
                "21:00": "COR/Corujinha", "21:20": "COR/Corujinha"}
        if weekday == 5:
            mapa.update({"18:00": "PTN", "19:00": "PTN", "19:30": "PTN"})
        elif weekday != 2:
            mapa.update({"18:00": "PTN", "18:20": "PTN", "18:30": "PTN"})
        else:
            mapa["20:00"] = "FED"
    return f"{mapa.get(slot, 'NÃO IDENTIFICADA')} · {slot or 'horário ausente'}"


def eventos_coocorrencia(st):
    """Eventos completos por fonte/modalidade; banca visual = horário, vazios preservados."""
    objects = {str(r[0]) for r in st.execute(
        "SELECT name FROM sqlite_master WHERE type IN ('table','view')"
    )}
    cols = {str(row[1]) for row in st.execute("PRAGMA table_info(v_clean_results)")}
    has_raw = "raw_sources" in objects and "raw_id" in cols
    has_classification = "event_classification" in objects
    if has_raw:
        modality_expr = "c.modalidade" if has_classification else "NULL"
        banca_expr = "COALESCE(v.banca,'')" if "banca" in cols else "''"
        query = (
            "SELECT v.id," + banca_expr + ",v.draw_date,v.draw_time,v.position,"
            "v.milhar,v.grupo,r.source_name,r.original_name," + modality_expr + " "
            "FROM v_clean_results v JOIN raw_sources r ON r.id=v.raw_id "
            + ("LEFT JOIN event_classification c ON c.observation_id=v.id " if has_classification else "")
            + "ORDER BY v.draw_date,v.draw_time,v.position,r.source_name,v.id"
        )
    else:
        banca_expr = "COALESCE(banca,'')" if "banca" in cols else "''"
        query = (
            "SELECT NULL," + banca_expr + ",draw_date,draw_time,position,milhar,grupo,"
            "'FONTE NÃO IDENTIFICADA','',NULL FROM v_clean_results "
            "ORDER BY draw_date,draw_time,position"
        )

    buckets = {}
    for ident, banca_original, dia, hora, posicao, milhar, grupo, source, original, classified in st.execute(query):
        source = str(source or "FONTE NÃO IDENTIFICADA").strip() or "FONTE NÃO IDENTIFICADA"
        modality = modalidade_evento(source, original, classified)
        horario_original = str(hora or "").strip()
        horario = normalizar_horario(horario_original)
        key = (str(dia or ""), horario, modality, source)
        item = buckets.setdefault(key, {"positions": {}, "original_banks": set(), "times_original": set()})
        item["times_original"].add(horario_original or "[VAZIO]")
        item["positions"].setdefault(int(posicao), set()).add((str(milhar), int(grupo)))
        item["original_banks"].add(str(banca_original or "").strip() or "[VAZIA]")

    completos = []
    for (dia, hora, modality, source), item in buckets.items():
        pos = item["positions"]
        if sorted(pos) != [1, 2, 3, 4, 5]:
            continue
        if any(len(pos[p]) != 1 for p in range(1, 6)):
            continue
        ordered = [next(iter(pos[p]))[1] for p in range(1, 6)]
        if any(not 1 <= int(g) <= 25 for g in ordered):
            continue
        completos.append({
            "date": dia, "time": hora,
            "time_original": sorted(item["times_original"]),
            "bank": hora if hora else "[HORÁRIO NÃO IDENTIFICADO]",
            "apuracao": classificar_apuracao(dia, hora),
            "source": source, "modality": modality,
            "original_banks": sorted(item["original_banks"]),
            "positions": ordered, "groups": sorted(set(ordered)),
        })
    return sorted(completos, key=lambda x: (
        x["date"], x["time"], x["modality"], x["source"]
    ))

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
    """Concorrência interativa por dia, horário/banca, modalidade e fonte; sempre pareada."""
    eventos = eventos_coocorrencia(st)
    if not eventos:
        return sec("Coocorrência entre bichos · comparação pareada",
                   "<p>Não há sorteios completos e válidos suficientes para esta análise.</p>")
    payload = json.dumps(eventos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    opts = "".join(f'<option value="{g}">{g:02d} · {E(B[g-1])}</option>' for g in range(1, 26))
    horarios = sorted({ev["bank"] for ev in eventos})
    apuracoes = sorted({ev["apuracao"] for ev in eventos})
    modalidades = sorted({ev["modality"] for ev in eventos})
    fontes = sorted({ev["source"] for ev in eventos})
    weekday_names = ["domingo", "segunda-feira", "terça-feira", "quarta-feira",
                     "quinta-feira", "sexta-feira", "sábado"]
    monthday_opts = "".join(f'<option value="{i}">{i:02d}</option>' for i in range(1, 32))
    def options(values):
        return "".join(f'<option value="{E(x)}">{E(x)}</option>' for x in values)
    body = f"""
      <p class=n>Escolha um grupo A; cada linha compara A com somente um grupo B. PT-RIO é a identificação de origem/sistema do registro quando informada; o campo observations.banca pode estar vazio. Apuração é a extração identificada pelo nome e horário; modalidade PT/PTN e site coletor são dimensões independentes. A banca original vazia é preservada. O fim da janela é móvel, da direita para a esquerda. Fontes concordantes são deduplicadas; divergências são retiradas da associação consolidada.</p>
      <div class="g co-controls"><div class=orbit-filter-set><h3>Referência e período</h3><div class=orbit-filter-grid>
        <label>Grupo A (referência)<select id=co-a>{opts}</select></label>
        <label>Histórico utilizado · 0% a 100%
          <input id=co-pct type=range min=0 max=100 step=1 value=100>
          <output id=co-pct-value>100%</output></label>
        <label>Fim da janela · direita → esquerda
          <input id=co-fim type=range min=1 max={len(eventos)} value={len(eventos)}>
          <output id=co-fim-value>Último evento · {E(eventos[-1]["date"])} {E(eventos[-1]["time"])}</output></label>
        <label>De <input id=co-de type=date></label>
        <label>Até <input id=co-ate type=date></label>
        </div></div><div class=orbit-filter-set><h3>Apuração e universo</h3><div class=orbit-filter-grid>
        <label>Apuração / horário (vazio = todas)>
          <select id=co-apuracoes multiple size=4>{options(apuracoes)}</select></label>
        <label>Modalidade PT/PTN (vazio = todas)
          <select id=co-modalidades multiple size=3>{options(modalidades)}</select></label>
        <label>Origem do registro (vazio = todas)
          <select id=co-fontes multiple size=3>{options(fontes)}</select></label>
        <label>Dias da semana (vazio = todos)
          <select id=co-semana multiple size=3>{options(weekday_names)}</select></label>
        <label>Dias do mês (vazio = todos)
          <select id=co-mes multiple size=4>{monthday_opts}</select></label>
        </div></div>
      </div>
      <div id=co-resumo class=g aria-live=polite></div>
      <div id=co-tabela style="overflow-x:auto;margin-top:10px"></div>
      <p class=n id=co-nota>Associação histórica não é previsão de resultado.</p>
      <style>
        .co-controls{{grid-template-columns:1fr;gap:10px}}
        .co-controls label{{display:flex;flex-direction:column;gap:6px;min-width:0}}
        .co-controls select,.co-controls input{{width:100%;min-width:0}}
        .co-controls select[multiple]{{min-height:78px}}
        .co-controls output{{font-size:11px;font-weight:750;color:var(--accent)}}
        #co-tabela table{{min-width:690px}}#co-tabela th,#co-tabela td{{white-space:nowrap}}
      </style>
      <script>
      (function(){{
        const DATA={payload},$=id=>document.getElementById(id);
        const A=$("co-a"),PCT=$("co-pct"),PCTVAL=$("co-pct-value"),END=$("co-fim"),ENDVAL=$("co-fim-value");
        const APURACOES=$("co-apuracoes"),MODS=$("co-modalidades"),SOURCES=$("co-fontes"),WEEK=$("co-semana"),MONTH=$("co-mes");
        const FROM=$("co-de"),TO=$("co-ate"),SUMMARY=$("co-resumo"),TABLE=$("co-tabela"),NOTE=$("co-nota");
        const NAMES={json.dumps(B,ensure_ascii=False)};
        const pct=x=>x===null||x===undefined?"—":(100*x).toFixed(1)+"%";
        const pp=x=>x===null||x===undefined?"—":(100*x).toFixed(1)+" p.p.";
        const selected=s=>Array.from(s.selectedOptions).map(o=>o.value);
        const weekday=e=>{{const [y,m,d]=e.date.split("-").map(Number);return new Date(y,m-1,d).getDay();}};
        function scoped(){{
          const apuracoes=selected(APURACOES),mods=selected(MODS),sources=selected(SOURCES),weeks=selected(WEEK),months=selected(MONTH);
          const raw=DATA.filter(e=>(!apuracoes.length||apuracoes.includes(e.apuracao))&&
            (!mods.length||mods.includes(e.modality))&&(!sources.length||sources.includes(e.source))&&
            (!weeks.length||weeks.includes(["domingo","segunda-feira","terça-feira","quarta-feira","quinta-feira","sexta-feira","sábado"][weekday(e)]))&&
            (!months.length||months.includes(String(Number(e.date.slice(8,10)))))&&
            (!FROM.value||e.date>=FROM.value)&&(!TO.value||e.date<=TO.value));
          const map=new Map();
          raw.forEach(e=>{{
            const key=[e.date,e.time,e.modality].join("|"),sig=JSON.stringify(e.positions);
            if(!map.has(key))map.set(key,{{...e,sources:[e.source],conflict:false}});
            else{{const x=map.get(key);if(JSON.stringify(x.positions)!==sig)x.conflict=true;x.sources.push(e.source);}}
          }});
          return Array.from(map.values()).filter(e=>!e.conflict).sort((a,b)=>(a.date+a.time).localeCompare(b.date+b.time));
        }}
        function render(reset=false){{
          const list=scoped();
          END.max=String(Math.max(1,list.length));
          if(reset||!END.dataset.ready)END.value=String(list.length||1);
          END.value=String(Math.max(1,Math.min(list.length||1,Number(END.value)||1)));
          END.disabled=list.length===0;END.dataset.ready="1";
          const end=Number(END.value)||0,cut=list.slice(0,end);
          const percent=Number(PCT.value)||0,used=Math.max(1,Math.ceil(cut.length*percent/100));
          const sample=cut.slice(-Math.min(cut.length,used)),a=Number(A.value);
          PCTVAL.textContent=percent+"% · "+sample.length+" de "+cut.length;
          ENDVAL.textContent=end&&list[end-1]?end+"/"+list.length+" · "+list[end-1].date+" "+list[end-1].time:"Sem eventos";
          if(!sample.length){{
            SUMMARY.innerHTML='<div class=k><span>Sorteios analisados</span><b>0</b><span>Altere os filtros.</span></div>';
            TABLE.innerHTML="";NOTE.textContent="Nenhum sorteio completo atende aos filtros selecionados.";return;
          }}
          const aCount=sample.filter(x=>x.groups.includes(a)).length,rows=[];
          for(let b=1;b<=25;b++){{
            if(b===a)continue;
            const bCount=sample.filter(x=>x.groups.includes(b)).length;
            const both=sample.filter(x=>x.groups.includes(a)&&x.groups.includes(b)).length;
            const noA=sample.length-aCount,condA=aCount?both/aCount:null,condNot=noA?(bCount-both)/noA:null;
            const delta=condA===null||condNot===null?null:condA-condNot;
            const expected=sample.length?aCount*bCount/sample.length:0,lift=expected?both/expected:null;
            rows.push({{id:b,name:NAMES[b-1],count:bCount,both,condA,condNot,delta,lift}});
          }}
          rows.sort((x,y)=>y.both-x.both||(y.condA===null?-1:y.condA)-(x.condA===null?-1:x.condA)||
            (y.delta===null?-2:y.delta)-(x.delta===null?-2:x.delta)||x.id-y.id);
          const first=sample[0],last=sample[sample.length-1];
          const empty=sample.filter(x=>x.original_banks.includes("[VAZIA]")).length;
          SUMMARY.innerHTML=[
            '<div class=k><span>Sorteios analisados</span><b>'+sample.length+'</b><span>'+percent+'% da janela até o corte</span></div>',
            '<div class=k><span>'+String(a).padStart(2,"0")+' '+NAMES[a-1]+' apareceu</span><b>'+aCount+'</b><span>'+pct(aCount/sample.length)+' dos sorteios</span></div>',
            '<div class=k><span>Período</span><b style="font-size:14px">'+first.date+'</b><span>até '+last.date+'</span></div>',
            '<div class=k><span>Banca original vazia preservada</span><b>'+empty+'</b><span>eventos; não excluídos</span></div>'
          ].join("");
          TABLE.innerHTML='<table><thead><tr><th>Bicho B</th><th>B apareceu</th><th>A e B juntos</th><th>P(B | A)</th><th>P(B | não A)</th><th>Diferença</th><th>Lift</th></tr></thead><tbody>'+
            rows.map(r=>'<tr><td>'+String(r.id).padStart(2,"0")+' '+r.name+'</td><td>'+r.count+'/'+sample.length+'</td><td><b>'+r.both+'</b></td><td>'+pct(r.condA)+'</td><td>'+pct(r.condNot)+'</td><td class="'+(r.delta===null?"":r.delta<0?"no":"ok")+'">'+pp(r.delta)+'</td><td>'+(r.lift===null?"—":r.lift.toFixed(2)+"×")+'</td></tr>').join("")+
            '</tbody></table>';
          NOTE.textContent="Par analisado: "+String(a).padStart(2,"0")+" "+NAMES[a-1]+". Cada linha é um par independente; nunca há comparação simultânea de três bichos. Origem do registro e modalidade são filtros separados. Fontes concordantes são deduplicadas; conflitos entre fontes ficam fora da associação consolidada. Amostra: "+first.date+" "+first.time+" até "+last.date+" "+last.time+". Associação histórica não é previsão.";
        }}
        [A,PCT,MODS,SOURCES,WEEK,MONTH,FROM,TO].forEach(el=>el.addEventListener("change",()=>render(true)));
        APURACOES.addEventListener("change",()=>render(true));
        END.addEventListener("input",()=>render(false));PCT.addEventListener("input",()=>render(false));
        render(true);
      }})();
      </script>"""
    return sec("Concorrência entre bichos · filtros integrados e comparação pareada", body)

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


def secao_documentos():
    """Links de evidências e exportações dentro do painel único; não cria painéis concorrentes."""
    items = [
        ("Crítica técnica", "Revisão dos dados, hipóteses e alertas.", "critica.html"),
        ("Auditoria forense", "Rastreabilidade, divergências e quarentena.", "forense.html"),
        ("PDF do sistema", "Documento consolidado do sistema.", "ptrio_sistema.pdf"),
        ("Relatório estatístico", "Relatório e gráficos estatísticos.", "relatorio.pdf"),
        ("Pacote documental", "ZIP com relatórios, planilhas, gráficos e manifestos.", "ptrio_documentos.zip"),
        ("Manifesto de artefatos", "Inventário e hashes SHA-256.", "manifesto_artefatos.json"),
        ("Gráfico H1", "Evolução da hipótese principal.", "plots/h1.png"),
        ("Gráfico de estratégias", "Desempenho comparado das estratégias.", "plots/strategies.png"),
        ("Mapa de cobertura", "Cobertura por horário.", "plots/heatmap.png"),
        ("Sorteios por dia", "Volume diário de sorteios.", "plots/draws.png"),
    ]
    cards = "".join(
        f'<a class="orbit-module" href="{href}"><b>{E(title)}</b><span>{E(desc)}</span></a>'
        for title, desc, href in items
    )
    body = ('<div class="orbit-module-grid">' + cards + '</div>'
            + '<p class=n>Os relatórios e arquivos são evidências/exportações do mesmo painel e da mesma execução; não são interfaces alternativas.</p>')
    return sec("Documentos e evidências", body)


def secao_previsoes(lab):
    """Apuração unificada: LIVE pré-registrado e BACKTEST histórico, sempre identificados."""
    rows = []
    query = (
        "SELECT p.mode,p.draw_date,p.draw_slot,p.predictor,p.target,p.k,p.picks,o.hit,o.actual "
        "FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id "
        "WHERE p.mode IN ('LIVE','BACKTEST') "
        "ORDER BY p.draw_date DESC,p.draw_slot DESC,p.mode,p.predictor,"
        "CASE p.target WHEN 'G1' THEN 1 WHEN 'G2' THEN 2 WHEN 'G3' THEN 3 "
        "WHEN 'G4' THEN 4 WHEN 'G5' THEN 5 ELSE 6 END"
    )
    for mode, d, slot, predictor, target, k, picks, hit, actual in lab.execute(query):
        try:
            dia = date.fromisoformat(str(d))
            groups = sorted({int(x) for x in json.loads(picks) if 1 <= int(x) <= 25})
            actual_groups = sorted({int(x) for x in json.loads(actual or "[]") if 1 <= int(x) <= 25})
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        if mode not in ("LIVE", "BACKTEST") or target not in ("G1", "G2", "G3", "G4", "G5", "TODOS") or not groups:
            continue
        rows.append({
            "mode": str(mode), "date": str(d), "slot": str(slot), "apuracao": classificar_apuracao(d, slot), "day": dia.day,
            "weekday": (dia.weekday() + 1) % 7, "strategy": str(predictor),
            "target": str(target), "k": int(k), "picks": groups,
            "actual": actual_groups, "hit": None if hit is None else int(hit),
        })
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
    body = """
      <p class=n>Esta tabela reúne o histórico e o acompanhamento atual, mas nunca mistura os significados:
      <b>BACKTEST</b> é uma reconstrução histórica walk-forward, calculada com dados anteriores a cada sorteio;
      não significa que o palpite tenha sido registrado ao vivo naquela época. <b>LIVE</b> é uma previsão
      registrada antes do horário-alvo. Resultado real e situação aparecem em colunas próprias.</p>
      <div class="prediction-filters">
        <fieldset><legend>Modo de evidência</legend><div id=pf-modo class=prediction-options></div></fieldset>
        <fieldset><legend>Apuração / horário</legend><div id=pf-apuracao class=prediction-options></div></fieldset>
        <fieldset><legend>Dia do mês</legend><div id=pf-dia class=prediction-options></div></fieldset>
        <fieldset><legend>Dia da semana</legend><div id=pf-semana class=prediction-options></div></fieldset>
        <fieldset><legend>Prêmio / alvo</legend><div id=pf-premio class=prediction-options></div></fieldset>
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
        .prediction-hit td{background:color-mix(in srgb,var(--ok) 10%,var(--surface))}
        .prediction-miss td{background:color-mix(in srgb,var(--danger) 7%,var(--surface))}
        .prediction-pending td{background:color-mix(in srgb,var(--warn) 7%,var(--surface))}
        .prediction-mode{font-size:10px;font-weight:750;white-space:nowrap}
      </style>
      <script>
      (function(){
        const DATA=__DATA__, DAYS=__DAYS__, NAMES=__NAMES__;
        const $=id=>document.getElementById(id);
        const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
        const targets={"G1":"1º prêmio · G1","G2":"2º prêmio · G2","G3":"3º prêmio · G3","G4":"4º prêmio · G4","G5":"5º prêmio · G5","TODOS":"Todos os prêmios · 1º ao 5º"};
        const modes={"LIVE":"LIVE · pré-registrada","BACKTEST":"BACKTEST · histórico"};
        const specs=[
          ["pf-modo","mode",x=>modes[x]||x],
          ["pf-apuracao","apuracao",x=>x],
          ["pf-dia","day",x=>String(x).padStart(2,"0")],
          ["pf-semana","weekday",x=>DAYS[Number(x)]],
          ["pf-premio","target",x=>targets[x]||x],
          ["pf-estrategia","strategy",x=>NAMES[x]||x]
        ];
        function values(key){
          if(key==="day")return Array.from({length:31},(_,i)=>i+1);
          if(key==="weekday")return [0,1,2,3,4,5,6];
          if(key==="target")return ["G1","G2","G3","G4","G5","TODOS"];
          if(key==="mode")return ["LIVE","BACKTEST"];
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
          const live=rows.filter(r=>r.mode==="LIVE").length, bt=rows.length-live;
          $("pf-status").textContent=rows.length+" registros: "+live+" LIVE e "+bt+" BACKTEST. Ordenados do mais recente para o mais antigo.";
          if(!rows.length){$("pf-tabela").innerHTML='<p class=n>Nenhum registro corresponde aos filtros. Não são criadas previsões retroativas.</p>';return;}
          $("pf-tabela").innerHTML='<table><thead><tr><th>Data</th><th>Apuração / horário</th><th>Modo</th><th>Dia</th><th>Estratégia</th><th>Prêmio / alvo</th><th>Previsto</th><th>Resultado real</th><th>Apuração</th></tr></thead><tbody>'+
            rows.map(r=>{
              const cls=r.hit===1?"prediction-hit":(r.hit===0?"prediction-miss":"prediction-pending");
              const status=r.hit===1?"ACERTOU":(r.hit===0?"NÃO ACERTOU":"AGUARDANDO");
              const actual=r.actual.length?r.actual.map(g=>String(g).padStart(2,"0")).join(" · "):"—";
              return '<tr class="'+cls+'"><td>'+r.date.split("-").reverse().join("/")+'</td><td>'+esc(r.apuracao)+'</td><td class=prediction-mode>'+esc(modes[r.mode])+'</td><td>'+DAYS[r.weekday]+'</td><td>'+esc(NAMES[r.strategy]||r.strategy)+'</td><td>'+esc(targets[r.target]||r.target)+'</td><td><b>'+r.picks.map(g=>String(g).padStart(2,"0")).join(" · ")+'</b></td><td>'+actual+'</td><td><b>'+status+'</b></td></tr>';
            }).join("")+
            '</tbody></table>';
        }
        $("pf-todos").addEventListener("click",()=>{specs.forEach(([id])=>$(id).querySelectorAll("input").forEach(x=>x.checked=true));if(!window.__ORBIT_FILTER_STAGING)render();});
        $("pf-limpar").addEventListener("click",()=>{specs.forEach(([id])=>$(id).querySelectorAll("input").forEach(x=>x.checked=false));if(!window.__ORBIT_FILTER_STAGING)render();});
        render();
      })();
      </script>""".replace("__DATA__", payload).replace("__DAYS__", json.dumps(weekdays, ensure_ascii=False)).replace("__NAMES__", json.dumps(strategies, ensure_ascii=False))
    return sec("Previsões e apuração · histórico + ao vivo", body,
               "BACKTEST = simulação histórica walk-forward; LIVE = previsão registrada antes do evento. G1–G5 são posições individuais; TODOS é o agregado dos cinco prêmios. Cada linha exibe alvo, grupos previstos, resultado real e situação.")

def secao_filtros_calendario(lab):
    """Filtros de calendario e analise descritiva integrados ao painel institucional."""
    rows = []
    query = (
        "SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.mode,p.picks,o.actual,o.hit "
        "FROM preds p JOIN outcomes o ON o.pred_id=p.id "
        "ORDER BY p.draw_date,p.draw_slot,p.predictor,p.target,p.mode"
    )
    for d, slot, predictor, target, mode, picks, actual, hit in lab.execute(query):
        try:
            numeros = sorted({int(x) for x in json.loads(picks) if 1 <= int(x) <= 25})
            grupos_reais = [int(x) for x in json.loads(actual) if 1 <= int(x) <= 25]
            dia = date.fromisoformat(str(d))
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        if not numeros or not grupos_reais or target not in ("G1", "G2", "G3", "G4", "G5", "TODOS") or hit not in (0, 1):
            continue
        k = len(numeros)
        exposicao = len(grupos_reais) if target == "TODOS" else 1
        chance = 1 - (1 - k / 25) ** exposicao if target == "TODOS" else k / 25
        ultimo_dia = (date(dia.year + (dia.month == 12), 1 if dia.month == 12 else dia.month + 1, 1)
                      - date.resolution).day
        rows.append({
            "date": dia.isoformat(), "slot": str(slot), "apuracao": classificar_apuracao(d, slot), "strategy": str(predictor) + " " + str(target),
            "target": str(target), "mode": str(mode), "hit": int(hit),
            "chance": round(chance, 8), "weekday": (dia.weekday() + 1) % 7,
            "week": (dia.day - 1) // 7 + 1,
            "last_week": dia.day + 7 > ultimo_dia, "day": dia.day,
        })
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    body = r"""
      <p class=n>Análise dos palpites pontuados, com filtros combináveis de calendário. Os resultados são históricos e descritivos; não representam previsão.</p>
      <div class="g calendar-filters">
        <label>Estratégia<select id=cal-estrategia></select></label>
        <label>Modo<select id=cal-modo><option value="">LIVE + BACKTEST</option><option value="LIVE">LIVE</option><option value="BACKTEST">BACKTEST</option></select></label>
        <label>Apuração / horário<select id=cal-horario></select></label>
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
        addOptions($("cal-horario"),unique("apuracao"),"Todas");
        addOptions($("cal-semana"),[0,1,2,3,4,5,6].map(i=>DAYS[i]),"Todos");
        $("cal-semana").querySelectorAll("option").forEach((o,i)=>{if(i)o.value=String(i-1);});
        addOptions($("cal-semana-mes"),["1","2","3","4","5","ultima"],"Todas");
        addOptions($("cal-dia-mes"),Array.from({length:31},(_,i)=>i+1),"Todos");
        const strategies=unique("strategy");$("cal-estrategia").value=strategies.includes("gap_v1 G1")?"gap_v1 G1":(strategies[0]||"");
        const selected=()=>({strategy:$("cal-estrategia").value,mode:$("cal-modo").value,apuracao:$("cal-horario").value,
          weekday:$("cal-semana").value,week:$("cal-semana-mes").value,day:$("cal-dia-mes").value});
        const filter=(f,source=DATA)=>source.filter(x=>(!f.strategy||x.strategy===f.strategy)&&(!f.mode||x.mode===f.mode)&&
          (!f.apuracao||x.apuracao===f.apuracao)&&(f.weekday===""||String(x.weekday)===f.weekday)&&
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



def secao_tentativas_atualizacao(raiz, hoje, sorteios, agora=None):
    """Mostra tentativas de consulta e o estado das apurações sem inventar resultados."""
    log_path = os.path.join(raiz, "data", "raw_in", "COLETA_AUTOMATICA", "COLETA_LOG.jsonl")
    latest = {}
    if os.path.isfile(log_path):
        try:
            with open(log_path, encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    try:
                        rec = json.loads(line)
                    except (TypeError, ValueError):
                        continue
                    if rec.get("data") != hoje or not rec.get("site"):
                        continue
                    site = str(rec["site"])
                    if site not in latest or str(rec.get("ts", "")) > str(latest[site].get("ts", "")):
                        latest[site] = rec
        except OSError:
            pass
    def local_time(rec):
        try:
            return datetime.fromisoformat(str(rec.get("ts", "")).replace("Z", "+00:00")).astimezone(ZoneInfo("America/Sao_Paulo"))
        except (TypeError, ValueError):
            return None
    fontes = []
    for site in ("PIXNOBICHO", "OJOGODOBICHO", "RESULTADO_FACIL"):
        rec = latest.get(site)
        if not rec:
            fontes.append([site, "—", "Sem tentativa registrada nesta data"])
            continue
        dt = local_time(rec)
        momento = dt.strftime("%H:%M:%S") if dt else "hora indisponível"
        retorno = str(rec.get("resultado", "sem status"))
        if retorno == "salvo":
            retorno = "Página capturada · " + str(rec.get("bytes", "?")) + " bytes"
        elif "robots.txt" in retorno.lower():
            retorno = "Bloqueado: robots.txt indisponível; fonte não consultada"
        elif "bloqueado" in retorno.lower():
            retorno = "Bloqueado pela política da fonte"
        fontes.append([site, momento, E(retorno)])
    pix = latest.get("PIXNOBICHO", {})
    captura = local_time(pix) if pix else None
    nome = os.path.basename(str(pix.get("arquivo", ""))) if pix else ""
    caminho = os.path.join(raiz, "data", "raw_in", "COLETA_AUTOMATICA", "PIXNOBICHO", hoje, nome) if nome else ""
    html = ""
    if pix.get("resultado") == "salvo" and caminho and os.path.isfile(caminho):
        try:
            with open(caminho, encoding="utf-8", errors="replace") as fh:
                html = fh.read()
        except OSError:
            pass
    grade, atualizado = [], ""
    if html:
        m = re.search(r"sorteia\s+às\s+([^.<]+)", html, re.I | re.S)
        tempos = re.findall(r"\b(\d{1,2}:\d{2})\b", m.group(1)) if m else []
        up = re.search(r"atualizado\s+às\s+(\d{1,2}:\d{2})", html, re.I)
        atualizado = up.group(1) if up else ""
        for divulgado in tempos:
            hh, mm = [int(x) for x in divulgado.split(":")]
            slot = f"{hh:02d}:{mm:02d}"
            qtd = len(sorteios.get((hoje, slot), {}))
            if qtd == 5:
                status = "Resultado completo confirmado no banco"
            elif qtd:
                status = f"Resultado parcial · {qtd}/5 posições"
            else:
                try:
                    zona = ZoneInfo("America/Sao_Paulo")
                    if agora is None:
                        momento = datetime.now(zona)
                    elif getattr(agora, "tzinfo", None) is None:
                        momento = agora.replace(tzinfo=zona)
                    else:
                        momento = agora.astimezone(zona)
                except (AttributeError, ValueError):
                    momento = datetime.now(ZoneInfo("America/Sao_Paulo"))
                horario_min = hh * 60 + mm
                agora_min = momento.hour * 60 + momento.minute
                captura_min = captura.hour * 60 + captura.minute if captura else None
                if horario_min > agora_min:
                    status = "Horário futuro · aguardando apuração"
                elif captura_min is not None and captura_min < horario_min:
                    status = "Horário já passou; última captura foi antes dele · falta consulta posterior"
                elif captura_min is not None:
                    status = "Consulta posterior ao horário · resultado ainda não identificado"
                else:
                    status = "Horário já passou · sem captura da fonte para confirmar resultado"
            grade.append([classificar_apuracao(hoje, slot), divulgado, status])
    if not grade:
        grade = [["Grade não identificada", "—", "A captura não permitiu extrair horários; nenhum horário foi presumido."]]
    cap = captura.strftime("%H:%M:%S") if captura else "sem captura PixNoBicho"
    up = f" · página informava atualização às {E(atualizado)}" if atualizado else ""
    body = (
        "<p class=n>Uma página salva comprova a tentativa de consulta, não comprova que houve sorteio ou publicação do resultado.</p>"
        f"<p><b>Última captura PixNoBicho:</b> {E(cap)}{up} · horário de Brasília.</p>"
        + "<h3>Consultas às fontes</h3>" + tab(["Fonte", "Última tentativa", "Retorno"], fontes)
        + "<h3>Grade divulgada e situação no banco</h3>" + tab(["Apuração", "Horário divulgado", "Situação"], grade)
    )
    return sec("Atualização e tentativas por apuração", body,
               "Ausência de resultado permanece visível como pendência. Não se criam resultados, não se pontuam previsões e não se contornam bloqueios de robots.txt.")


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
    series, acertos, dia, proximos = {}, [], [], []
    for d, s, pr, tg, picks, actual, hit in lab.execute("""SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.picks,o.actual,o.hit
        FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' ORDER BY p.draw_date,p.draw_slot,p.predictor,p.target"""):
        esc = json.loads(picks)
        if d >= hoje or (hit is None and d < hoje):
            slot = normalizar_horario(s)
            try:
                try:
                    alvo = datetime.strptime(str(d) + " " + slot, "%Y-%m-%d %H:%M")
                except ValueError:
                    alvo = datetime.strptime(str(d) + " " + slot, "%Y-%m-%d %H:%M:%S")
                alvo = alvo.replace(tzinfo=D["generated"].tzinfo)
            except (TypeError, ValueError):
                alvo = None
            if hit is not None:
                estado = "<span class=ok>resultado confirmado · acertou</span>" if hit else "<span class=no>resultado confirmado · não acertou</span>"
            elif d < hoje:
                estado = "<span class=tag danger>ATRASADO · sem resultado vinculado</span>"
            elif alvo is not None and alvo > D["generated"]:
                proximos.append((alvo, slot))
                estado = "<span class=tag warn>FUTURO · não sorteado</span>"
            elif alvo is not None:
                estado = "<span class=tag muted>AGUARDANDO resultado</span>"
            else:
                estado = "<span class=tag muted>HORÁRIO NÃO IDENTIFICADO</span>"
            dia.append((slot or str(s), E(pr), tg, grupos_curto(esc), estado))
        if hit is None:
            continue
        series.setdefault((pr, tg), []).append(hit)
        if hit:
            a = json.loads(actual)
            # outcomes.actual ja contém somente o alvo posicional; em TODOS contém até cinco grupos.
            grupos_reais = a
            acertos.append((f"{d[8:]}/{d[5:7]} {s}", E(pr), tg, nomes(sorted(set(esc) & set(grupos_reais)))))
    linhas, floresta, curvas, ic_rows, acima = [], [], [], [], 0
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
    # Comparação walk-forward por posição: cada alvo é avaliado contra o próprio resultado.
    # A maior taxa é mostrada como líder observado; só recebe base mínima a partir de n=30.
    method_labels = {
        "freq_all_v1": "Frequência histórica",
        "freq_recent20_v1": "Frequência · últimos 20",
        "gap_v1": "Maior intervalo (gap)",
        "random_v1": "Aleatório · controle",
        "repeat_prev_v1": "Repetição + frequência",
    }
    bt_cards, bt_rows = [], []
    for target in ("G1", "G2", "G3", "G4", "G5", "TODOS"):
        candidates = [
            x for x in D["strategies"]
            if x["target"] == target and x["k"] == 3 and x.get("bt_n", 0) > 0
        ]
        candidates.sort(key=lambda x: (-x["bt_rate"], -x["bt_n"], x["predictor"]))
        if candidates:
            best = candidates[0]
            label = (
                "Maior taxa · acima do acaso após ajuste" if best["bt_n"] >= 30 and best.get("bt_pa") is not None and best["bt_pa"] < 0.05
                else "Maior taxa observada · sem evidência de superioridade" if best["bt_n"] >= 30
                else "Líder provisório · n<30"
            )
            bt_cards.append(
                f'<div class="k"><span>{E(target)} · 3 grupos</span>'
                f'<b>{100*best["bt_rate"]:.1f}%</b>'
                f'<span>{E(method_labels.get(best["predictor"], best["predictor"]))} · '
                f'{best["bt_hits"]}/{best["bt_n"]} · {label}</span></div>'
            )
            for rank, item in enumerate(candidates):
                lo, hi = wilson(item["bt_hits"], item["bt_n"])
                delta = (item["bt_rate"] - item["bt_p0"]) if item.get("bt_p0") is not None else None
                mark = "MAIOR TAXA" if rank == 0 else ""
                bt_rows.append((
                    E(target), E(method_labels.get(item["predictor"], item["predictor"])),
                    item["bt_n"], item["bt_hits"], f'{100*item["bt_rate"]:.1f}%',
                    f'{100*lo:.1f}–{100*hi:.1f}%',
                    f'{100*item["bt_p0"]:.1f}%' if item.get("bt_p0") is not None else "—",
                    f'{100*delta:+.1f} p.p.' if delta is not None else "—",
                    f'{item["bt_pa"]:.4f}' if item.get("bt_pa") is not None else "—", mark,
                ))
        else:
            bt_cards.append(
                f'<div class="k"><span>{E(target)} · 3 grupos</span><b>—</b>'
                '<span>Sem backtest pontuado disponível para este alvo.</span></div>'
            )
    backtest_html = (
        '<div class="g">' + "".join(bt_cards) + '</div>'
        + tab(
            ["Alvo", "Estratégia", "n backtest", "Acertos", "Taxa de acerto",
             "IC 95%", "Chance-base", "Diferença", "p ajustado", "Destaque"],
            bt_rows,
        )
        + '<p class=n>Comparação walk-forward: cada palpite usa somente informação anterior ao sorteio avaliado. '
          'A taxa é específica de G1, G2, G3, G4, G5 ou TODOS; não se mistura uma posição com outra. '
          '“Maior taxa” é o melhor resultado histórico observado entre os métodos com 3 grupos, não uma garantia. '
          'Abaixo de n=30, o líder é apenas provisório. p ajustado usa Bonferroni para 30 combinações (5 métodos × 6 alvos). '
          'O painel mede acerto, não lucro líquido: sem tabela de premiação, custo e valor apostado não é possível afirmar rentabilidade financeira.</p>'
    )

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
                else "Nenhuma estratégia demonstrou superar o acaso até agora.")
    kpis = [("Amostra H1", f"{h1['n']} / {h1['goal']}", f"{100 * h1['n'] / h1['goal']:.0f}% da meta"),
            ("Taxa H1", f"{100 * h1['hits'] / h1['n']:.1f}%" if h1["n"] else "-", f"{h1['hits']} acertos; acaso 12%"),
            ("Efeito detectável", mde, "com a amostra atual"), ("Último sorteio", ultimo, f"{len(comp)} completos"),
            ("Divergências", au["div"], f"{au['quar']} em quarentena"), ("Aguardando hoje", sum(1 for row in dia if "AGUARDANDO" in row[4]), "horário passado, sem outcome"),
            ("Futuros", sum(1 for row in dia if "FUTURO" in row[4]), "horários ainda não sorteados"),
            ("Atrasados", sum(1 for row in dia if "ATRASADO" in row[4]), "dias anteriores sem outcome")]
    nav = '<nav aria-label="Navegação do painel"><a href="#hoje">Visão geral</a><a href="#rankings">Prêmios</a><a href="#previsoes-apuracao">Previsões</a><a href="#comparador">Comparador</a><a href="#coocorrencia">Coocorrência</a><a href="#estrategias">Estratégias</a><a href="#auditoria">Auditoria</a></nav>'
    palpites_hoje_secao = (
        sec("Palpites LIVE · futuros, aguardando e atrasados",
            tab(["Horário-alvo", "Estratégia", "Alvo", "Grupos", "Situação"], dia),
            "Futuros = horário ainda não ocorrido; aguardando = horário de hoje já passado sem resultado vinculado; atrasado = data anterior sem resultado vinculado. Resultado confirmado aparece separado. Nenhum resultado é inferido.")
        .replace("<section>", '<section class="orbit-pinned-today">', 1)
    )
    hoje_secao = (
        sec("Resultados de hoje · grupos 01–25", hoje_table,
            "Somente resultados observados e limpos do dia. Parcial significa que nem todas as cinco posições foram observadas.")
        + secao_tentativas_atualizacao(raiz, hoje, sorteios, D["generated"])
        + detalhe("Frequência histórica recente · descritiva",
            resumo_freq50,
            "Indicador dos últimos até 50 sorteios completos; frequência passada e atraso não tornam um grupo mais provável no próximo sorteio.")
    )
    proximo_label = (proximos[0][0].strftime("%d/%m/%Y %H:%M") if proximos else "não identificado nas previsões LIVE")
    qualidade = "REVISAR" if (not ok or au["div"] > 0) else "OK"
    partes = [f"<header><h1>PT-RIO ORBIT</h1><p class=sub>Central de monitoramento e inteligência · posição em {D['generated'].strftime('%d/%m/%Y %H:%M')} (Brasília)</p>"
              f"<p><span class=tag>PAINEL PUBLICADO</span> <span class=tag>H1 em avaliação · {h1['n']}/{h1['goal']}</span> <span class=tag>Qualidade dos dados: {qualidade}</span></p>"
              f"<p><b>Conclusão:</b> {E(veredito)}</p><p><b>Próximo sorteio:</b> {E(proximo_label)} · <b>Alertas:</b> {len(D['alerts'])} · <b>Integridade:</b> {'OK' if ok else 'REVISAR'}</p></header>",
        nav,
        '<div class="g">' + "".join(f'<div class=k><span>{a}</span><b>{b}</b><span>{c}</span></div>' for a, b, c in kpis) + '</div>',
        palpites_hoje_secao,
        '<div id="hoje"></div>' + hoje_secao,
        '<div id="h1"></div>' + sec("H1 · estratégia Gap · G1 · 3 grupos por palpite", g_h1,
            "Azul: taxa acumulada de acertos. Vermelho tracejado: -log10(p). Referência cinza: acaso; linha vermelha: p=0,05. Meta planejada: n=250. O gráfico não representa três grupos comparados."),
        '<div id="estrategias"></div>' + sec("Estratégias por prêmio · comparação histórica (BACKTEST)", backtest_html,
            "Cada posição é avaliada separadamente. O destaque indica a maior taxa observada para o mesmo alvo e a mesma quantidade de grupos."),
        sec("Desempenho das estratégias ao vivo", tab(["Combinação", "n LIVE", "Acertos", "Esperado", "Taxa LIVE", "IC 95%", "Acaso", "Dif. p.p.", "Taxa BACKTEST", "p", "p ajustado", "Leitura"], linhas),
            "LIVE mostra previsões pré-registradas já pontuadas. BACKTEST é exibido separadamente; a amostra e a taxa do backtest aparecem no quadro comparativo acima. Amostras pequenas não permitem escolher um vencedor confiável."),
        detalhe("Intervalo de confiança versus acaso", tab(["Combinação", "n", "Acertos", "Taxa observada", "IC95% Wilson", "Taxa de acaso", "Acertos esperados", "Diferença"], ic_rows),
            "Barra azul: IC95%; ponto: taxa observada; marca vermelha: taxa de acaso."),
        '<div id="rankings"></div>' + secao_frequencia_posicional(st, 107),
        '<div id="coocorrencia"></div>' + secao_coocorrencia(st),
        '<div id="comparador"></div>' + secao_comparador(st),

        '<div id="previsoes-apuracao"></div>' + secao_previsoes(lab),
        '<div id="calendario"></div>' + secao_filtros_calendario(lab),
        '<div id="propagacao"></div>' + secao_mapa_propagacao(lab),
        '<div id="operacao"></div>' + dobra("Últimos resultados · grupos 01–25", tab(["Sorteio", "1º", "2º", "3º", "4º", "5º"], res)),
        dobra("Sorteios por dia", g_dias),
        sec("Cobertura por hora", calor(sorteios), "Cada célula representa posições observadas no sorteio; 5 = completo."),
        dobra("Fontes e cobertura independente", tab(["Fonte", "Páginas", "Registros", "De", "Até", "Sozinha"], [(E(k), *[E(str(v)) for v in t], au["unica"].get(k, 0)) for k, t in D["sources"].items()]),
            "Fonte única indica ausência de confirmação independente, não divergência por si só."),
        dobra("Palpites pendentes · diagnóstico de horário", tab(["Data", "Hora", "Quantidade", "Situação"], pend_status),
            "O calendário contém exceções conhecidas, não uma grade completa. Slot sem bloqueio não confirma que houve sorteio. Nenhum palpite é realocado ou pontuado automaticamente."),
        '<div id="auditoria"></div>' + sec("Alertas e auditoria", "<ol>" + "".join(f"<li>{E(a)}</li>" for a in D["alerts"]) + "</ol>"),
        '<div id="documentos"></div>' + secao_documentos(),
        sec("Auditoria forense detalhada", '<iframe title="Auditoria forense detalhada" src="forense.html" loading="lazy" style="width:100%;min-height:1050px;border:1px solid var(--line);border-radius:12px;background:var(--surface)"></iframe>',
            "Conteúdo gerado pela mesma execução e incorporado nesta interface; a página não cria um painel concorrente."),
        dobra("Perguntas para revisão técnica", "<ol>" + "".join(f"<li>{E(q)}</li>" for q in D["questions"]) + "</ol>"),
        '<div id="ajuda"></div>' + sec("Ajuda · como interpretar os indicadores",
            "<ul><li><b>H1:</b> hipótese principal pré-registrada para Gap/G1 com três grupos por palpite. A meta n=250 é o tamanho planejado da amostra; antes disso, o resultado permanece em avaliação.</li><li><b>p ajustado:</b> valor de p corrigido para várias comparações (Bonferroni). A correção reduz falsos alarmes quando muitos métodos e alvos são testados; não transforma associação em previsão.</li><li><b>IC 95%:</b> intervalo de confiança de Wilson para a taxa observada. Ele mostra a incerteza da estimativa, não promete que 95% dos próximos resultados ficarão dentro do intervalo.</li><li><b>LIVE:</b> palpite registrado antes do horário-alvo. <b>BACKTEST:</b> reconstrução histórica walk-forward usando somente dados anteriores ao evento testado. BACKTEST não é registro ao vivo do passado.</li></ul><p>Frequência, tendências e comparações descrevem o histórico. Nenhum indicador garante resultado futuro.</p>") ,
        "<footer>PT-RIO ORBIT · leitura humana, pesquisa e revisão · não é recomendação de aposta</footer>"]
    import pacote_0048
    partes.append('<div id="dados-auditoria"></div>' + pacote_0048.render(raiz, D))
    import painel_estudo
    partes.append(painel_estudo.render(raiz, D))
    import estudo_desvios
    partes.append(estudo_desvios.render(st, lab))
    sidebar = (
        '<aside class="orbit-sidebar"><div class="orbit-brand"><span class="orbit-brand-mark">O</span>'
        '<div><b>PT-RIO ORBIT</b><small>PAINEL INTEGRADO</small></div></div>'
        '<nav class="orbit-menu" aria-label="Menu principal">'
        '<a href="#hoje">Abrir sistema</a>'
        '<span class="menu-label">Análise por prêmio</span>'
        '<a href="#premio-1">1º prêmio · G1</a><a href="#premio-2">2º prêmio · G2</a>'
        '<a href="#premio-3">3º prêmio · G3</a><a href="#premio-4">4º prêmio · G4</a>'
        '<a href="#premio-5">5º prêmio · G5</a><a href="#premio-todos">Todos · 1º ao 5º</a>'
        '<span class="menu-label">Investigação</span>'
        '<a href="#previsoes-apuracao">Previsões e apuração</a><a href="#calendario">Calendário e filtros</a><a href="#comparador">Comparador de dois grupos</a>'
        '<a href="#coocorrencia">Coocorrência</a><a href="#propagacao">Propagação</a>'
        '<a href="#estrategias">Desempenho das estratégias</a><a href="#auditoria">Auditoria e alertas</a>'
        '<a href="#operacao">Operação e histórico</a><a href="#documentos">Documentos e evidências</a></nav>'
        '<div class="orbit-sidebar-note">Uma única interface. G1 a G5 são posições separadas. TODOS é somente o agregado dos cinco prêmios.</div></aside>'
    )
    return ("<!doctype html><html lang=pt-BR><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            f"<title>PT-RIO ORBIT - Sistema integrado</title><style>{CSS}</style></head><body>"
            f'<main class="orbit-layout">{sidebar}<div class="orbit-content">{"".join(partes)}</div></main>'
            '<script>(function(){document.querySelectorAll(".orbit-menu a[href^=\'#premio-\']").forEach(function(a){'
            'a.addEventListener("click",function(){var d=document.getElementById(a.getAttribute("href").slice(1));'
            'if(d&&d.tagName.toLowerCase()==="details")d.open=true;});});})();</script></body></html>')
