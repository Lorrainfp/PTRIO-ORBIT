"""PDF do sistema atual (estado, desempenho, pendencias e codigo). Sem bibliotecas externas."""
import glob, os, sqlite3, sys, textwrap, time
linhas = [f"PT-RIO ORBIT - SISTEMA ATUAL - gerado {time.strftime('%d/%m/%Y %H:%M')}", "TESTE / NAO HOMOLOGADO", ""]
def arquivo(f):
    linhas.extend(["", "=" * 100, f, "=" * 100])
    if os.path.isfile(f):
        for l in open(f, encoding="utf-8", errors="replace").read().splitlines():
            linhas.extend(textwrap.wrap(l.expandtabs(4), 105, drop_whitespace=False, replace_whitespace=False) or [""])
linhas.extend(["GUIA DE ACESSOS (sem senhas nem tokens)",
    "Repositorio: github.com/Lorrainfp/PTRIO-ORBIT (privado)   Conta: Lorrainfp",
    "Termux -> GitHub: gh auth status | novo login: gh auth login -h github.com -p https -w",
    "Telegram (bot): @ApolloOmegaRobo2026_bot",
    "Token do bot no celular: ~/.ptrio_segredos/telegram.json | trocar: BotFather /revoke",
    "Nuvem: GitHub > Settings > Secrets > Actions: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID",
    "Depois de trocar o token: atualizar o arquivo do celular e o segredo da nuvem.",
    "Outra pessoa: convidar em Settings > Collaborators, com a conta dela.", ""])
arquivo("ESTADO.md")
linhas.extend(["", "DESEMPENHO AO VIVO", f"{'estrategia':20}{'alvo':6}{'n':>5}{'acertos':>9}{'taxa':>8}{'acaso':>8}"])
con = sqlite3.connect("file:data/lab/lab.db?mode=ro", uri=True)
for pr, tg, n, h in con.execute("""SELECT p.predictor,p.target,COUNT(*),SUM(o.hit) FROM preds p JOIN outcomes o ON o.pred_id=p.id
        WHERE p.mode='LIVE' GROUP BY 1,2 ORDER BY 1,2"""):
    acaso = 12.0 if tg == "G1" else 100 * (1 - (22 / 25) ** 5)
    linhas.append(f"{pr:20}{tg:6}{n:5}{h:9}{100 * h / n:7.1f}%{acaso:7.1f}%")
for f in ["PENDENCIAS.md", "CHANGELOG.md", "DESVIOS.md", "PROTOCOLO.md"] + sorted(
        f for p in ("runtime/*", "orbit/*", ".github/workflows/*") for f in glob.glob(p)
        if f.endswith((".py", ".sh", ".yml", "SHA256SUMS"))):
    arquivo(f)

def pdf(linhas, saida, por_pagina=84):
    paginas = [linhas[i:i + por_pagina] for i in range(0, len(linhas), por_pagina)]
    objs = [b"<</Type/Catalog/Pages 2 0 R>>", b"", b"<</Type/Font/Subtype/Type1/BaseFont/Courier/Encoding/WinAnsiEncoding>>"]
    kids = []
    for pag in paginas:
        t = "\n".join("(%s) '" % l.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)").replace("\r", "") for l in pag)
        fluxo = f"BT /F1 8 Tf 9 TL 36 806 Td\n{t}\nET".encode("cp1252", "replace")
        n = len(objs) + 1
        objs.append(f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Resources<</Font<</F1 3 0 R>>>>/Contents {n + 1} 0 R>>".encode())
        objs.append(b"<</Length %d>>\nstream\n" % len(fluxo) + fluxo + b"\nendstream")
        kids.append(f"{n} 0 R")
    objs[1] = f"<</Type/Pages/Count {len(kids)}/Kids[{' '.join(kids)}]>>".encode()
    out, pos = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs, 1):
        pos.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    x = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % p for p in pos)
    out += b"trailer\n<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)
    open(saida, "wb").write(out)
    print(f"pdf: {saida} ({len(paginas)} paginas, {len(out) // 1024} KB)")

pdf(linhas, sys.argv[1])
