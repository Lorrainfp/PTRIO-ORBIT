"""Documento atual do sistema em um HTML. Envia ao Telegram so em execucao manual na nuvem."""
import glob, html, json, os, sqlite3, sys, time, urllib.request, uuid
from datetime import datetime, timedelta, timezone
os.chdir(sys.argv[1])
E = html.escape
agora = datetime.now(timezone(timedelta(hours=-3))).strftime("%d/%m/%Y %H:%M")
def ler(p):
    return open(p, encoding="utf-8", errors="replace").read() if os.path.isfile(p) else "(ausente)"
def tabela(cab, linhas):
    return ("<div class=r><table><tr>" + "".join(f"<th>{E(c)}</th>" for c in cab) + "</tr>" +
            "".join("<tr>" + "".join(f"<td>{E(str(c))}</td>" for c in l) + "</tr>" for l in linhas) + "</table></div>")
con = sqlite3.connect("file:data/lab/lab.db?mode=ro", uri=True)
series, bichos = {}, []
for d, s, pr, tg, picks, actual, hit in con.execute("""SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.picks,o.actual,o.hit
    FROM preds p JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' ORDER BY p.draw_date,p.draw_slot"""):
    series.setdefault((pr, tg), []).append(hit)
    a = json.loads(actual)
    g = sorted(set(json.loads(picks)) & set(a[:1] if tg == "G1" else a) & {24, 25})
    if hit and g:
        bichos.append((d, s, pr, tg, "/".join("Veado" if x == 24 else "Vaca" for x in g)))
pend = con.execute("""SELECT p.draw_date,p.draw_slot,COUNT(*) FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id
    WHERE p.mode='LIVE' AND o.pred_id IS NULL GROUP BY 1,2 ORDER BY 1,2""").fetchall()
resumo, curvas = [], []
for (pr, tg), h in sorted(series.items()):
    acaso = 12.0 if tg == "G1" else 100 * (1 - (1 - 3 / 25) ** 5)
    n, soma, pts = len(h), 0, []
    for i, x in enumerate(h):
        soma += x
        pts.append(f"{300 * i / max(n - 1, 1):.1f},{100 - 100 * soma / (i + 1):.1f}")
    resumo.append((pr, tg, n, soma, f"{100 * soma / n:.1f}%", f"{acaso:.1f}%"))
    curvas.append(f"<h3>{E(pr)} {tg}: {100 * soma / n:.1f}% (acaso {acaso:.1f}%)</h3>"
                  f"<svg viewBox='0 -2 300 104'><line x1=0 x2=300 y1={100 - acaso:.1f} y2={100 - acaso:.1f} stroke=gray stroke-dasharray=4 />"
                  f"<polyline fill=none stroke='#2563eb' stroke-width=2 points='{' '.join(pts)}' /></svg>")
fontes = sorted(f for p in ("runtime/*", "orbit/*", ".github/workflows/*") for f in glob.glob(p)
                if f.endswith((".py", ".sh", ".yml")) or f.endswith("SHA256SUMS"))
corpo = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
    "<title>PT-RIO ORBIT</title><style>body{font:15px system-ui,sans-serif;margin:12px;max-width:800px}"
    ".r{overflow-x:auto}td,th{border:1px solid #ccc;padding:3px 6px;font-size:13px}table{border-collapse:collapse}"
    "svg{width:100%;height:auto;border:1px solid #ddd}pre{white-space:pre-wrap;font-size:11px}</style>"
    f"<h1>PT-RIO ORBIT - documento atual</h1><p>Gerado {agora}. TESTE / NAO HOMOLOGADO.</p>"
    f"<h2>Estado</h2><pre>{E(ler('ESTADO.md'))}</pre>"
    "<h2>Estrategias ao vivo</h2>" + tabela(["estrategia", "alvo", "n", "acertos", "taxa", "acaso"], resumo) +
    "<h2>Taxa acumulada (linha tracejada = acaso)</h2>" + "".join(curvas) +
    f"<h2>Acertos com Veado ou Vaca: {len(bichos)}</h2>" + tabela(["data", "hora", "estrategia", "alvo", "bicho"], bichos) +
    "<h2>Palpites sem resultado</h2>" + tabela(["data", "hora", "palpites"], pend) +
    f"<h2>Pendencias</h2><pre>{E(ler('PENDENCIAS.md'))}</pre><h2>Mudancas</h2><pre>{E(ler('CHANGELOG.md'))}</pre>"
    "<h2>Codigo atual</h2>" + "".join(f"<details><summary>{E(f)}</summary><pre>{E(ler(f))}</pre></details>" for f in fontes))
os.makedirs("site", exist_ok=True)
open("site/documento.html", "w", encoding="utf-8").write(corpo)
print(f"documento: site/documento.html ({len(corpo) // 1024} KB, {len(bichos)} acertos Veado/Vaca)")
tok, chats = os.environ.get("TG_TOKEN"), os.environ.get("TG_CHAT", "")
if tok and os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch" and not os.environ.get("TG_CMD"):
    for chat in filter(None, (c.strip() for c in chats.split(","))):
        b = uuid.uuid4().hex
        data = (f"--{b}\r\nContent-Disposition: form-data; name=\"chat_id\"\r\n\r\n{chat}\r\n"
                f"--{b}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\nPT-RIO documento atual | {agora}\r\n"
                f"--{b}\r\nContent-Disposition: form-data; name=\"document\"; filename=\"ptrio_{time.strftime('%Y%m%d_%H%M')}.html\"\r\n"
                "Content-Type: text/html\r\n\r\n").encode() + corpo.encode() + f"\r\n--{b}--\r\n".encode()
        try:
            urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendDocument", data=data,
                headers={"Content-Type": f"multipart/form-data; boundary={b}"}), timeout=60).read()
            print("documento enviado")
        except Exception as e:
            print("AVISO: documento nao enviado:", type(e).__name__)
