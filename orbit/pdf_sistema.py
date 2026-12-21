"""PDF de passagem de servico: guia, inventario, dados e todos os arquivos versionados. Uso: pdf_sistema.py SAIDA.pdf"""
import glob, hashlib, json, os, re, sqlite3, subprocess, sys, time
from html.parser import HTMLParser
from textwrap import wrap
H = os.path.expanduser("~")
linhas, ocultar = [], []

def segredos():
    for f in (H + "/.ptrio_segredos/telegram.json", H + "/.ptrio_tg.env"):
        if os.path.isfile(f):
            t = open(f, errors="replace").read()
            ocultar.extend(re.findall(r"\d{8,12}:[\w-]{30,}", t))
            ocultar.extend(re.findall(r"(?i)(?:chat_id|TG_CHAT)[\"'\s:=]+(-?\d{5,})", t))

    ocultar.extend(x.strip() for k in ("TG_CHAT", "TG_TOKEN") for x in os.environ.get(k, "").split(",") if len(x.strip()) > 4)

def limpo(l):
    for v in ocultar:
        l = l.replace(v, "[OCULTO]")
    return re.sub(r"\d{8,12}:[\w-]{30,}|gh[a-z]_\w{20,}|github_pat_\w{20,}|https://hc-ping\.com/[\w/-]+", "[OCULTO]", l)

def add(texto=""):
    for l in str(texto).split("\n"):
        l = limpo(l.expandtabs(4).rstrip("\r"))
        l = l.encode("cp1252", "backslashreplace").decode("cp1252")
        linhas.append(l[:105])
        for i in range(105, len(l), 104):
            linhas.append("\u00bb" + l[i:i + 104])

def titulo(t):
    add("\n" + "=" * 100 + "\n" + t + "\n" + "=" * 100)

def texto(f):
    b = open(f, "rb").read()
    if b"\0" in b or len(b) > 300_000:
        return None
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return None

def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()

def banco(f):
    return sqlite3.connect(f"file:{f}?mode=ro", uri=True)

def secao(nome, funcao):
    titulo(nome)
    try:
        funcao()
    except Exception as e:
        add(f"NAO FOI POSSIVEL GERAR ESTA SECAO: {type(e).__name__}: {e}")

def esquema():
    for f in ("data/lab/lab.db", "data/store/data.db"):
        c = banco(f)
        add(f"\n## {f}")
        for tipo, nome, sql in c.execute("SELECT type,name,sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY type,name"):
            n = f"  -- {c.execute(f'SELECT COUNT(*) FROM {nome}').fetchone()[0]} linhas" if tipo == "table" else ""
            add(sql + ";" + n)

def previsoes():
    add("data|hora|estrategia|alvo|grupos|resultado|acerto (vazio = pendente)")
    for r in banco("data/lab/lab.db").execute("""SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.picks,o.actual,o.hit
            FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' ORDER BY 1,2,3,4"""):
        add("|".join("" if x is None else str(x) for x in r))

def resultados():
    d = {}
    for dia, hora, pos, m in banco("data/store/data.db").execute(
            "SELECT DISTINCT draw_date,draw_time,position,milhar FROM v_clean_results ORDER BY 1,2,3,4"):
        d.setdefault((dia, hora), {}).setdefault(pos, []).append(m)
    add("data hora | 1o a 5o (a/b = valores diferentes para a mesma posicao)")
    for (dia, hora), v in d.items():
        add(f"{dia} {hora} | " + " ".join("/".join(v.get(i, ["----"])) for i in range(1, 6)))

def pdf(saida, por_pagina=84):
    paginas = [linhas[i:i + por_pagina] for i in range(0, len(linhas), por_pagina)]
    objs = [b"<</Type/Catalog/Pages 2 0 R>>", b"", b"<</Type/Font/Subtype/Type1/BaseFont/Courier/Encoding/WinAnsiEncoding>>"]
    kids = []
    for pag in paginas:
        t = "\n".join("(%s) '" % l.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for l in pag)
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

segredos()
add(f"PT-RIO ORBIT - PASSAGEM DE SERVICO - gerado {time.strftime('%d/%m/%Y %H:%M')}")
add(f"Commit: {git('log', '-1', '--format=%h %ci %s')}")
add("Linha iniciada por \u00bb continua a anterior, sem quebra. Segredos aparecem como [OCULTO]. Simbolos fora do cp1252 aparecem como \\uXXXX.")
for f in ("PASSAGEM_IA.md", "ESTADO.md"):
    titulo(f)
    add(texto(f) if os.path.isfile(f) else "(ausente)")

versionados = git("ls-files").split("\n")
codigo, omitidos = [], []
titulo("INVENTARIO (arquivos versionados fora de data/ e site/)")
for f in versionados:
    if f.startswith(("data/", "site/")) or not os.path.isfile(f):
        continue
    t = texto(f)
    (codigo if t is not None else omitidos).append(f)
    add(f"{hashlib.sha256(open(f, 'rb').read()).hexdigest()[:16]}  {f}" + ("" if t is not None else "  (OMITIDO: binario ou grande)"))
add(f"Total incluido: {len(codigo)} | omitido: {len(omitidos)} | arquivos em data/: {sum(f.startswith('data/') for f in versionados)}")

secao("HISTORICO GIT (40 ultimos)", lambda: add(git("log", "-40", "--format=%h %ci %an | %s")))
secao("ESQUEMA DOS BANCOS", esquema)
secao("PREVISOES AO VIVO (todas)", previsoes)
secao("RESULTADOS LIMPOS (todos)", resultados)

def auditoria_forense():
    from forense import audit
    r = audit(".")
    s = r["summary"]
    for k in ("observations", "events", "divergent_events", "same_source_conflicts", "repeated_observations",
              "raw_files", "raw_missing_files", "raw_symlink_files", "raw_unreferenced_files",
              "raw_without_parse_run", "raw_parsed_zero_rows", "parse_rows_rejected",
              "hash_mismatch_files", "milhar_not_found_observations", "group_mismatch_observations"):
        add(f"{k}: {s[k]}")
    add("Fontes: " + ", ".join(s["sources"]))
    for e in r["events"]:
        if e["distinct_value_count"] > 1:
            valores = []
            for v in e["distinct_values"]:
                valores.append(v + " [" + ", ".join(e["sources_by_value"][v]) + "]")
            add("DIVERGENCIA " + e["banca"] + " " + e["draw_date"] + " " + e["draw_time"] + " pos=" + str(e["position"]) + ": " + " | ".join(valores))

secao("AUDITORIA FORENSE DOS HTMLS ORIGINAIS (somente leitura)", auditoria_forense)

class TextoHTML(HTMLParser):
    """Extrai texto legivel do HTML sem executar scripts, estilos ou links."""
    IGNORAR = {"script", "style", "noscript", "svg"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.partes = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() in self.IGNORAR:
            self.skip += 1
        elif tag.lower() in {"p", "div", "section", "article", "h1", "h2", "h3",
                             "li", "tr", "table", "br", "header", "footer"}:
            self.partes.append("\\n")
    def handle_endtag(self, tag):
        if tag.lower() in self.IGNORAR and self.skip:
            self.skip -= 1
        elif tag.lower() in {"p", "div", "section", "article", "h1", "h2", "h3",
                             "li", "tr", "table", "header", "footer"}:
            self.partes.append("\\n")
    def handle_data(self, data):
        if not self.skip and data.strip():
            self.partes.append(data.strip())

def html_no_pdf():
    for rel, titulo_html in (
        ("site/index.html", "PAINEL OFICIAL"),
        ("site/critica.html", "CRITICA"),
        ("site/forense.html", "AUDITORIA FORENSE"),
    ):
        titulo("DOCUMENTO HTML INCORPORADO — " + titulo_html)
        if not os.path.isfile(rel):
            add("HTML ainda nao gerado: " + rel)
            continue
        parser = TextoHTML()
        try:
            parser.feed(open(rel, encoding="utf-8", errors="replace").read())
            bruto = re.sub(r"[ \\t]+", " ", "".join(parser.partes))
            blocos = [x.strip() for x in bruto.splitlines() if x.strip()]
            for bloco in blocos:
                for pedaco in wrap(bloco, width=100, break_long_words=True,
                                   break_on_hyphens=False) or [""]:
                    add(pedaco)
        except Exception as exc:
            add("Falha ao extrair " + rel + ": " + type(exc).__name__)

secao("CONTEUDO DOS HTMLS GERADOS (painel, critica e forense)", html_no_pdf)
for f in ("data/state.json", "data/agenda.json", "data/deploy_log.json", "data/runs.jsonl"):
    if os.path.isfile(f):
        titulo(f + " (ultimas 40 linhas)")
        add("\n".join(open(f, errors="replace").read().splitlines()[-40:]))

prefixo = os.environ.get("PREFIX", "")
locais = [prefixo + "/bin/" + n for n in ("sistema", "painel", "ptrio")] if prefixo else []
locais += [H + "/.ptrio_envia_pdf.py", ".git/hooks/pre-push"]
for f in locais:
    titulo("SO NO CELULAR: " + f.replace(H, "~"))
    add((texto(f) if os.path.isfile(f) else None) or "(ausente ou binario)")

resto = [f for f in codigo if f not in ("PASSAGEM_IA.md", "ESTADO.md")]
for f in sorted(resto, key=lambda f: (not f.endswith(".md"), f)):
    titulo(f)
    add(texto(f))
pdf(sys.argv[1])
