"""Painel limpo e resumos do Telegram. SOMENTE LEITURA (abre os bancos em modo ro).
Uso: ptrio_painel.py LAB_DB STORE_DB CICLO_TXT SAIDA_HTML MODO   (MODO: html | manha | noite)"""
import html as H, json, math, os, sqlite3, sys, time
from datetime import date, datetime
sys.dont_write_bytecode = True
lab_db, store_db, ciclo, saida, modo = sys.argv[1:6]
B = ("Avestruz Aguia Burro Borboleta Cachorro Cabra Carneiro Camelo Cobra Coelho Cavalo Elefante Galo "
     "Gato Jacare Leao Macaco Porco Pavao Peru Touro Tigre Urso Veado Vaca").split()
DIAS = ["segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo"]
def grupo(m):
    d = int(m[-2:]); return 25 if d == 0 else (d - 1) // 4 + 1
def nome(g): return f"{g:02d}-{B[g - 1]}"
def pf(x): return f"{100 * x:.1f}".replace(".", ",") + "%"
def wilson(h, n, z=1.96):
    if n == 0: return 0.0, 1.0
    p = h / n; d = 1 + z * z / n; c = p + z * z / (2 * n)
    a = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return (c - a) / d, (c + a) / d
def sf(x, n, p):
    if x <= 0: return 1.0
    if x > n: return 0.0
    t = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p) + (n - i) * math.log1p(-p) for i in range(x, n + 1)]
    m = max(t); return min(1.0, math.exp(m) * sum(math.exp(v - m) for v in t))
ro = lambda p: sqlite3.connect(f"file:{p}?mode=ro", uri=True)
lab, st = ro(lab_db), ro(store_db)
HOJE = os.environ.get("PTRIO_HOJE") or date.today().isoformat()
dh = date.fromisoformat(HOJE); rot = f"{DIAS[dh.weekday()]} {dh:%d/%m}"
N_MIN, P0 = 250, 3 / 25
AC = lambda x: "acerto" if x == 1 else "acertos"
r = lab.execute("SELECT event_time FROM lab_log WHERE event='HIPOTESE' ORDER BY id LIMIT 1").fetchone()
n = h = pend = 0
if r:
    q = "FROM preds p {j} outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' AND p.predictor='gap_v1' AND p.target='G1' AND p.k=3 AND p.created_at>?"
    n, h = lab.execute("SELECT COUNT(*), COALESCE(SUM(o.hit),0) " + q.format(j="JOIN"), (r[0],)).fetchone()
    pend = lab.execute("SELECT COUNT(*) " + q.format(j="LEFT JOIN") + " AND o.pred_id IS NULL", (r[0],)).fetchone()[0]
lo, hi = wilson(h, n); pv = sf(h, n, P0) if n else 1.0
by = {}
for d, t, pos, m in st.execute("SELECT draw_date, draw_time, position, milhar FROM v_clean_results ORDER BY draw_date, draw_time, position, id"):
    by.setdefault((d, t), {})[pos] = m
comp = {k: [v[i] for i in (1, 2, 3, 4, 5)] for k, v in by.items() if sorted(v) == [1, 2, 3, 4, 5]}
ult = max(comp) if comp else None
dados = f"{ult[0][8:10]}/{ult[0][5:7]} {ult[1]}" if ult else "sem dados"
slots = []
for s, pk, hit in lab.execute("SELECT p.draw_slot, p.picks, o.hit FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' "
        "AND p.predictor='gap_v1' AND p.target='G1' AND p.k=3 AND p.draw_date=? ORDER BY p.draw_slot", (HOJE,)):
    x = comp.get((HOJE, s)); g = grupo(x[0]) if x else None
    slots.append((s, [int(v) for v in json.loads(pk)], x[0] if x else None, g, hit))
def picks_txt(p): return " ".join(nome(g) for g in p)
def estado(sl):
    s, p, m, g, hit = sl
    if m is None: return "aguardando"
    return f"1o premio {m} ({nome(g)}) " + ("ACERTOU" if hit else "errou")
def agrupar():
    out = {}
    for sl in slots: out.setdefault(tuple(sl[1]), []).append(sl[0])
    return [(" ".join(v), picks_txt(list(k))) for k, v in out.items()]
h1_txt = (f"H1: n={n}/{N_MIN} | {h} {AC(h)} ({pf(h / n) if n else '0,0%'}) | acaso {pf(P0)} | "
          f"p={f'{pv:.3f}'.replace('.', ',')} | em andamento")
if modo == "manha":
    L = [f"PT-RIO | palpites de {rot}", "H1 (gap_v1, G1, 3 grupos):"]
    L += [f"{a} -> {b}" for a, b in agrupar()] or ["nenhum palpite registrado hoje (rode a rotina)"]
    L += [h1_txt, f"Dados ate {dados}. Sem garantia: nenhuma estrategia superou o acaso."]
    print("\n".join(L)); sys.exit(0)
if modo == "noite":
    L = [f"PT-RIO | resultados de {rot}"]
    L += [f"{sl[0]} | {estado(sl)}" for sl in slots] or ["sem palpites registrados hoje"]
    L += [h1_txt, f"Dados ate {dados}."]
    print("\n".join(L)); sys.exit(0)
E = H.escape
cards = "".join(f"<tr><td class=t>{E(sl[0])}</td><td>{E(picks_txt(sl[1]))}</td><td class='{'ok' if sl[4] else 'no' if sl[4] == 0 else 'wa'}'>{E(estado(sl))}</td></tr>" for sl in slots) \
    or "<tr><td>Nenhum palpite registrado hoje.</td></tr>"
rec = "".join(f"<tr><td class=t>{k[0][8:10]}/{k[0][5:7]} {E(k[1])}</td><td>" + " ".join(f"{m}" for m in comp[k]) + f"</td><td>{E(nome(grupo(comp[k][0])))}</td></tr>" for k in sorted(comp)[-10:][::-1])
saude = ""
if os.path.isfile(ciclo):
    saude = "".join(f"<li>{E(l[:200])}</li>" for l in open(ciclo, encoding="utf-8", errors="replace").read().splitlines() if l.startswith(("coleta:", "dados:", "store:")))
pct = min(100, 100 * n / N_MIN)
page = f"""<!doctype html><html lang=pt-BR><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>PT-RIO</title><style>
:root{{--bg:#f6f7f9;--cd:#fff;--tx:#14181f;--mu:#667085;--ln:#e4e7ec;--ac:#2563eb;--ok:#067647;--no:#b42318;--wa:#b54708}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0e1116;--cd:#171b22;--tx:#e8ebf0;--mu:#98a2b3;--ln:#2a313c;--ac:#6ea0ff;--ok:#47cd89;--no:#f97066;--wa:#fdb022}}}}
body{{margin:0;background:var(--bg);color:var(--tx);font:15px/1.45 system-ui,sans-serif}}main{{max-width:640px;margin:0 auto;padding:16px}}
h1{{font-size:20px;margin:0}}h2{{font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--mu);margin:0 0 10px}}
.c{{background:var(--cd);border:1px solid var(--ln);border-radius:14px;padding:14px;margin:12px 0;overflow-x:auto}}
.m{{color:var(--mu);font-size:13px}}.chip{{display:inline-block;border:1px solid var(--wa);color:var(--wa);border-radius:99px;padding:1px 8px;font-size:12px}}
table{{border-collapse:collapse;width:100%}}td{{padding:6px 4px;border-top:1px solid var(--ln);vertical-align:top}}.t{{white-space:nowrap;font-weight:600}}
.ok{{color:var(--ok)}}.no{{color:var(--no)}}.wa{{color:var(--mu)}}.bar{{height:8px;background:var(--ln);border-radius:9px;overflow:hidden}}.bar i{{display:block;height:100%;width:{pct:.1f}%;background:var(--ac)}}
.big{{font-size:26px;font-weight:700}}ul{{margin:0;padding-left:18px}}</style></head><body><main>
<h1>PT-RIO - laboratorio</h1><p class=m><span class=chip>TESTE - NAO HOMOLOGADO</span> Atualizado {time.strftime('%d/%m %H:%M')} | dados ate {E(dados)}</p>
<div class=c><h2>Hoje - {E(rot)} (estrategia da H1: gap_v1, G1)</h2><table>{cards}</table>
<p class=m>Horario = hora cheia do sorteio (o real costuma ser :20). Palpites registrados antes do sorteio.</p></div>
<div class=c><h2>Hipotese H1</h2><div class=big>{n} <span class=m>de {N_MIN} palpites pontuados</span></div><div class=bar><i></i></div>
<p>{h} {AC(h)} = <b>{pf(h / n) if n else '0,0%'}</b> (IC95% {pf(lo)} a {pf(hi)}). Acaso: {pf(P0)}. p = {f'{pv:.3f}'.replace('.', ',')}.<br>
<span class=m>Em andamento: so decidir com n={N_MIN}. {pend} aguardando resultado. Nenhuma estrategia superou o acaso ate agora.</span></p></div>
<div class=c><h2>Ultimos sorteios (5 premios, 1o a 5o)</h2><table>{rec}</table></div>
<div class=c><h2>Saude da ultima rotina</h2><ul>{saude or '<li>sem registro</li>'}</ul></div></main></body></html>"""
open(saida, "w", encoding="utf-8").write(page)
print("painel:", saida)
