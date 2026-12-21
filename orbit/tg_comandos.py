"""Responde /status e /hoje no Telegram para chats autorizados.
V2 (rodada 0008):
- Le TG_TOKEN/TG_CHAT do ambiente (fallback telegram.json).
- Offset em data/state.json (chave tg_offset), preservando as demais chaves.
- So responde a chats em TG_CHAT; avanca o offset mesmo para mensagens nao autorizadas.
- Warmup: se nao existe tg_offset, descarta os updates pendentes antigos SEM responder
  (evita repetir respostas da versao 0002); comandos novos sao processados na chamada seguinte.
"""
import json, os, sqlite3, sys, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

sys.dont_write_bytecode = True
raiz = sys.argv[1] if len(sys.argv) > 1 else "."
API = os.environ.get("PTRIO_TG_API", "https://api.telegram.org")


def load_secrets():
    tok = os.environ.get("TG_TOKEN", "").strip()
    chats = [c.strip() for c in os.environ.get("TG_CHAT", "").split(",") if c.strip()]
    if tok and chats:
        return tok, chats
    for d in (os.environ.get("PTRIO_SEGREDOS", ""), os.path.expanduser("~/.ptrio_segredos")):
        if not d:
            continue
        p = os.path.join(d, "telegram.json")
        if not os.path.exists(p):
            continue
        try:
            cfg = json.load(open(p, encoding="utf-8"))
            tok = tok or str(cfg.get("token", "")).strip()
            if not chats:
                chats = [x.strip() for x in str(cfg.get("chat_id", "")).split(",") if x.strip()]
        except Exception:
            pass
    return tok, chats


TOKEN, CHATS = load_secrets()
if not TOKEN or not CHATS:
    sys.exit(0)

state_path = os.path.join(raiz, "data", "state.json")


def load_state():
    try:
        with open(state_path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def save_state(d):
    os.makedirs(os.path.dirname(state_path) or ".", exist_ok=True)
    tmp = state_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f)
    os.replace(tmp, state_path)


state = load_state()
warmup = "tg_offset" not in state
offset = int(state.get("tg_offset", 0) or 0)


def api_call(method, params=None):
    url = f"{API}/bot{TOKEN}/{method}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send_text(chat_id, texto):
    data = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": texto[:4000],
        "disable_web_page_preview": "true",
    }).encode("utf-8")
    req = urllib.request.Request(f"{API}/bot{TOKEN}/sendMessage", data=data)
    urllib.request.urlopen(req, timeout=20).read()


ALLOWED_FILES = {
    "estado": "ESTADO.md",
    "leiame": "LEIAME.md",
    "changelog": "CHANGELOG.md",
    "pendencias": "PENDENCIAS.md",
    "protocolo": "PROTOCOLO.md",
    "passagem": "PASSAGEM.md",
    "externo": "EXTERNO.md",
    "desvios": "DESVIOS.md",
    "relatorio": "RELATORIO_H1_N250.md",
    "painel": "site/index.html",
    "critica": "site/critica.html",
    "state": "data/state.json",
}


def send_text_kb(chat_id, texto, reply_markup=None):
    payload = {
        "chat_id": chat_id,
        "text": texto[:4000],
        "disable_web_page_preview": "true",
    }
    if reply_markup is not None:
        payload["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)
    data = urllib.parse.urlencode(payload).encode("utf-8")
    req = urllib.request.Request(f"{API}/bot{TOKEN}/sendMessage", data=data)
    urllib.request.urlopen(req, timeout=20).read()


def answer_callback(cb_id):
    try:
        api_call("answerCallbackQuery", {"callback_query_id": cb_id})
    except Exception:
        pass


def send_document(chat_id, file_path, caption=""):
    import uuid
    if not os.path.isfile(file_path):
        send_text(chat_id, f"Arquivo nao encontrado: {os.path.basename(file_path)}")
        return False
    try:
        boundary = uuid.uuid4().hex
        def campo(nome, valor):
            return (f'--{boundary}\r\n'
                    f'Content-Disposition: form-data; name="{nome}"\r\n\r\n'
                    f'{valor}\r\n').encode("utf-8")
        corpo = campo("chat_id", chat_id)
        if caption:
            corpo += campo("caption", caption[:900])
        nome = os.path.basename(file_path)
        corpo += (f'--{boundary}\r\n'
                  f'Content-Disposition: form-data; name="document"; filename="{nome}"\r\n'
                  'Content-Type: application/octet-stream\r\n\r\n').encode("utf-8")
        with open(file_path, "rb") as fh:
            corpo += fh.read()
        corpo += f"\r\n--{boundary}--\r\n".encode("utf-8")
        req = urllib.request.Request(
            f"{API}/bot{TOKEN}/sendDocument",
            data=corpo,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8")).get("ok", False)
    except Exception as exc:
        print(f'send_document falhou: {type(exc).__name__}: {exc}', flush=True)
        return False


def send_photo(chat_id, file_path, caption=""):
    import uuid
    if not os.path.isfile(file_path):
        send_text(chat_id, f"Imagem nao encontrada: {os.path.basename(file_path)}")
        return False
    try:
        boundary = uuid.uuid4().hex
        def campo(nome, valor):
            return (f'--{boundary}\r\n'
                    f'Content-Disposition: form-data; name="{nome}"\r\n\r\n'
                    f'{valor}\r\n').encode("utf-8")
        corpo = campo("chat_id", chat_id)
        if caption:
            corpo += campo("caption", caption[:900])
        nome = os.path.basename(file_path)
        corpo += (f'--{boundary}\r\n'
                  f'Content-Disposition: form-data; name="photo"; filename="{nome}"\r\n'
                  'Content-Type: image/png\r\n\r\n').encode("utf-8")
        with open(file_path, "rb") as fh:
            corpo += fh.read()
        corpo += f"\r\n--{boundary}--\r\n".encode("utf-8")
        req = urllib.request.Request(
            f"{API}/bot{TOKEN}/sendPhoto",
            data=corpo,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8")).get("ok", False)
    except Exception as exc:
        print(f"send_photo falhou: {type(exc).__name__}: {exc}", flush=True)
        return False


def _pack_all():
    import zipfile
    zp = os.path.join(raiz, "site", "pacote.zip")
    os.makedirs(os.path.dirname(zp), exist_ok=True)
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in ["ESTADO.md", "CHANGELOG.md", "PENDENCIAS.md",
                    "site/index.html", "site/critica.html", "site/relatorio.pdf"]:
            p = os.path.join(raiz, rel)
            if os.path.isfile(p):
                z.write(p, rel)
        plot_dir = os.path.join(raiz, "site", "plots")
        if os.path.isdir(plot_dir):
            for fn in sorted(os.listdir(plot_dir)):
                p = os.path.join(plot_dir, fn)
                if os.path.isfile(p) and fn.endswith(".png"):
                    z.write(p, f"site/plots/{fn}")
    return zp


MAIN_MENU = {
    "inline_keyboard": [
        [{"text": "\U0001F4CA Grafico H1", "callback_data": "act:h1"},
         {"text": "\U0001F3AF Estrategias", "callback_data": "act:strat"}],
        [{"text": "\U0001F4C4 PDF completo", "callback_data": "act:pdf"},
         {"text": "\U0001F50D Critica", "callback_data": "act:critica"}],
        [{"text": "\U0001F4CB Estado", "callback_data": "act:estado"},
         {"text": "\U0001F4DA Fontes", "callback_data": "act:fontes"}],
        [{"text": "\U0001F5BC Painel HTML", "callback_data": "act:painel"},
         {"text": "\U0001F4E6 Pacote ZIP", "callback_data": "act:pacote"}],
        [{"text": "\U0001F551 Hoje", "callback_data": "act:hoje"},
         {"text": "\U0001F504 Atualizar", "callback_data": "act:refresh"}],
        [{"text": "\U0001F4CC Versao", "callback_data": "act:versao"},
         {"text": "\U0001F493 Saude", "callback_data": "act:saude"}],
        [{"text": "\U0001FA7A Diagnostico", "callback_data": "act:diag"},
         {"text": "\U0001F4DC Logs", "callback_data": "act:logs"}],
        [{"text": "\U0001F50E Auditoria", "callback_data": "act:audit"},
         {"text": "\U0001F9EA Testes", "callback_data": "act:testes"}],
        [{"text": "\U0001F512 Integridade", "callback_data": "act:integridade"},
         {"text": "\U0001F4BE Backup", "callback_data": "act:backup"}],
        [{"text": "\U0001F500 Comparar", "callback_data": "act:comparar"},
         {"text": "\U0001F4DA Historico", "callback_data": "act:historico"}],
    ]
}



def _sh(args, timeout=30):
    import subprocess
    try:
        return subprocess.check_output(
            args, text=True, stderr=subprocess.STDOUT, timeout=timeout, cwd=raiz
        ).strip()
    except Exception as e:
        return f"ERRO: {type(e).__name__}: {e}"


def cmd_versao():
    rev = _sh(["git", "rev-parse", "--short", "HEAD"])
    br = _sh(["git", "rev-parse", "--abbrev-ref", "HEAD"])
    log = _sh(["git", "log", "-1", "--format=%h %ci %s"])
    return f"PT-RIO ORBIT\nbranch: {br}\ncommit: {rev}\n{log}\npython: {sys.version.split()[0]}"


def cmd_logs():
    p = os.path.join(raiz, "data", "runs.jsonl")
    linhas = []
    if os.path.isfile(p):
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            for line in f.readlines()[-10:]:
                linhas.append(line.strip()[:300])
    hist = _sh(["git", "log", "-8", "--oneline"])
    return "ULTIMOS RUNS:\n" + ("\n".join(linhas) or "(sem runs.jsonl)") + "\n\nGIT:\n" + hist


def cmd_historico():
    commits = _sh(["git", "log", "-15", "--oneline"])
    return "HISTORICO (15 commits):\n" + commits


def cmd_saude():
    itens = []
    for rel in [
        "ESTADO.md", "CHANGELOG.md", "PENDENCIAS.md",
        "data/state.json", "data/lab/lab.db", "data/store/data.db",
        "site/index.html", "site/relatorio.pdf", "site/plots/h1.png",
    ]:
        fp = os.path.join(raiz, rel)
        if os.path.isfile(fp):
            itens.append(f"OK  {rel} ({os.path.getsize(fp)} bytes)")
        else:
            itens.append(f"FALTA {rel}")
    return "SAUDE:\n" + "\n".join(itens)


def cmd_integridade():
    import sqlite3
    out = []
    for rel in ["data/lab/lab.db", "data/store/data.db"]:
        fp = os.path.join(raiz, rel)
        if not os.path.isfile(fp):
            out.append(f"{rel}: ausente")
            continue
        try:
            con = sqlite3.connect(f"file:{fp}?mode=ro", uri=True)
            res = con.execute("PRAGMA integrity_check").fetchone()[0]
            con.close()
            out.append(f"{rel}: {res}")
        except Exception as e:
            out.append(f"{rel}: ERRO {type(e).__name__}: {e}")
    return "INTEGRIDADE:\n" + "\n".join(out)


def cmd_diagnostico():
    return "=== SAUDE ===\n" + cmd_saude() + "\n\n=== INTEGRIDADE ===\n" + cmd_integridade() + "\n\n=== VERSAO ===\n" + cmd_versao()


def cmd_auditoria():
    return _sh([sys.executable, os.path.join(raiz, "orbit", "revisao.py"), raiz, "auditoria"], timeout=60)[:3800]


def cmd_testes():
    import ast
    out = []
    base = os.path.join(raiz, "orbit")
    if os.path.isdir(base):
        for fn in sorted(os.listdir(base)):
            if fn.endswith(".py"):
                fp = os.path.join(base, fn)
                try:
                    ast.parse(open(fp, "r", encoding="utf-8").read())
                    out.append(f"OK sintaxe: orbit/{fn}")
                except Exception as e:
                    out.append(f"FALHA orbit/{fn}: {type(e).__name__}: {e}")
    return "TESTES DE SINTAXE:\n" + "\n".join(out)


def cmd_backup():
    import zipfile
    from datetime import datetime
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    zp = os.path.join("/tmp", f"ptrio_backup_{ts}.zip")
    alvos = [
        "ESTADO.md", "CHANGELOG.md", "PENDENCIAS.md",
        "data/state.json", "site/index.html", "site/relatorio.pdf",
    ]
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in alvos:
            fp = os.path.join(raiz, rel)
            if os.path.isfile(fp):
                z.write(fp, rel)
        pdir = os.path.join(raiz, "site", "plots")
        if os.path.isdir(pdir):
            for fn in sorted(os.listdir(pdir)):
                fp = os.path.join(pdir, fn)
                if os.path.isfile(fp) and fn.endswith(".png"):
                    z.write(fp, f"site/plots/{fn}")
    return zp


def cmd_comparar():
    diff = _sh(["git", "diff", "HEAD~1", "--stat"])
    return "COMPARAR HEAD~1..HEAD:\n" + (diff or "(sem diff)") + "\n\n" + cmd_saude()



def _do_action(cid, act):
    act = (act or "").strip().lower()
    if act in ("menu", "start", ""):
        send_text_kb(cid, "PT-RIO ORBIT - escolha uma acao:", MAIN_MENU)
        return
    if act in ("versao", "version"):
        send_text(cid, cmd_versao()); return
    if act in ("saude", "health"):
        send_text(cid, cmd_saude()); return
    if act in ("integridade", "integrity"):
        send_text(cid, cmd_integridade()); return
    if act in ("diag", "diagnostico"):
        send_text(cid, cmd_diagnostico()[:4000]); return
    if act in ("audit", "auditoria"):
        send_text(cid, cmd_auditoria()); return
    if act in ("testes", "test"):
        send_text(cid, cmd_testes()[:4000]); return
    if act in ("logs", "log"):
        send_text(cid, cmd_logs()[:4000]); return
    if act in ("historico", "history"):
        send_text(cid, cmd_historico()[:4000]); return
    if act == "comparar":
        send_text(cid, cmd_comparar()[:4000]); return
    if act == "backup":
        try:
            zp = cmd_backup()
            send_document(cid, zp, "PT-RIO backup rapido")
        except Exception as e:
            send_text(cid, f"falha no backup: {type(e).__name__}: {e}")
        return
    if act in ("h1", "grafico"):
        p = os.path.join(raiz, "site", "plots", "h1.png")
        if os.path.isfile(p):
            send_photo(cid, p, "H1 - progresso (taxa x p-valor)")
        else:
            send_text(cid, "Grafico H1 ainda nao gerado. Aguarde o proximo ciclo.")
        return
    if act in ("strat", "estrategias"):
        p = os.path.join(raiz, "site", "plots", "strategies.png")
        if os.path.isfile(p):
            send_photo(cid, p, "Estrategias ao vivo x acaso")
        else:
            send_text(cid, "Grafico de estrategias ainda nao gerado.")
        return
    if act == "heatmap":
        p = os.path.join(raiz, "site", "plots", "heatmap.png")
        if os.path.isfile(p):
            send_photo(cid, p, "Cobertura hora x dia")
        else:
            send_text(cid, "Heatmap ainda nao gerado.")
        return
    if act == "pdf":
        p = os.path.join(raiz, "site", "relatorio.pdf")
        if os.path.isfile(p):
            send_document(cid, p, "PT-RIO - relatorio completo")
        else:
            send_text(cid, "PDF ainda nao gerado. Aguarde o proximo ciclo.")
        return
    if act == "pacote":
        try:
            zp = _pack_all()
            send_document(cid, zp, "PT-RIO - pacote completo (estado + PDF + HTML + PNGs)")
        except Exception as exc:
            send_text(cid, f"Falha ao montar pacote: {type(exc).__name__}")
        return
    if act == "critica":
        _do_baixar(cid, "critica")
        return
    if act == "painel":
        _do_baixar(cid, "painel")
        return
    if act == "estado":
        _do_baixar(cid, "estado")
        return
    if act == "hoje":
        try:
            send_text(cid, cmd_hoje())
        except Exception:
            pass
        return
    if act == "refresh":
        send_text(cid, "Proximo ciclo roda em ate 20 min. Use /status para ver o estado atual.")
        return
    if act == "fontes":
        try:
            import subprocess
            out = subprocess.check_output(
                [sys.executable, os.path.join(raiz, "orbit", "revisao.py"), raiz, "auditoria"],
                text=True, stderr=subprocess.STDOUT, timeout=60, cwd=raiz)
            send_text(cid, out[:4000])
        except Exception as e:
            send_text(cid, f"erro em /fontes: {type(e).__name__}")
        return
    send_text(cid, f"Acao desconhecida: {act}")


def cmd_baixar(arg):
    nome = (arg or "estado").strip().lower()
    alvo = ALLOWED_FILES.get(nome)
    if not alvo:
        return None, nome, sorted(ALLOWED_FILES.keys())
    return os.path.join(raiz, alvo), nome, None


def _do_baixar(cid, nome):
    caminho, nome, disponiveis = cmd_baixar(nome)
    if caminho is None:
        send_text(cid, "Nome invalido. Use: " + ", ".join(disponiveis))
        return
    if not os.path.isfile(caminho):
        send_text(cid, f"Arquivo ainda nao gerado: {os.path.basename(caminho)}. Tente depois da proxima rodada.")
        return
    legenda = f"PT-RIO {nome} | {datetime.now(ZoneInfo('America/Sao_Paulo')).strftime('%d/%m %H:%M')}"
    send_document(cid, caminho, legenda)


STATUS_KB = {
    "inline_keyboard": [
        [
            {"text": "Baixar ESTADO.md", "callback_data": "dl:estado"},
            {"text": "Painel HTML", "callback_data": "dl:painel"},
        ],
        [
            {"text": "Critica", "callback_data": "dl:critica"},
            {"text": "PENDENCIAS", "callback_data": "dl:pendencias"},
        ],
    ]
}


def handle_callback(cid, data):
    if data.startswith("dl:"):
        _do_baixar(cid, data[3:])
    elif data.startswith("act:"):
        _do_action(cid, data[4:])
    else:
        send_text(cid, f"Acao desconhecida: {data}")


def cmd_status():
    p = os.path.join(raiz, "ESTADO.md")
    if not os.path.exists(p):
        return "ESTADO.md ausente"
    return open(p, encoding="utf-8", errors="replace").read().strip()


def cmd_hoje():
    hoje = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%F")
    st_p = os.path.join(raiz, "data", "store", "data.db")
    linhas = []
    if os.path.exists(st_p):
        try:
            con = sqlite3.connect(f"file:{st_p}?mode=ro", uri=True)
            linhas = [f"{r[0]} ({r[1]})" for r in con.execute(
                "SELECT draw_time, GROUP_CONCAT(position || ':' || milhar, ', ') "
                "FROM v_clean_results WHERE draw_date = ? GROUP BY draw_time ORDER BY draw_time",
                (hoje,),
            ).fetchall()]
            con.close()
        except Exception as e:
            linhas = [f"erro ao ler data.db: {type(e).__name__}"]
    corpo = f"PT-RIO /hoje ({hoje})\n" + ("\n".join(linhas) if linhas else "Nenhum sorteio registrado hoje ainda.")
    return corpo


try:
    res = api_call("getUpdates", {"offset": offset, "timeout": 0})
except Exception:
    sys.exit(0)
if not res.get("ok"):
    sys.exit(0)

resultado = res.get("result", []) or []
max_upd = offset
for upd in resultado:
    uid = int(upd.get("update_id", 0))
    if uid >= max_upd:
        max_upd = uid + 1

if warmup:
    batches = 1
    while len(resultado) >= 100 and batches < 10:
        try:
            res2 = api_call("getUpdates", {"offset": max_upd, "timeout": 0})
        except Exception:
            break
        if not res2.get("ok"):
            break
        resultado = res2.get("result", []) or []
        for upd in resultado:
            uid = int(upd.get("update_id", 0))
            if uid >= max_upd:
                max_upd = uid + 1
        batches += 1
    state["tg_offset"] = max_upd
    save_state(state)
    print("tg_comandos: warmup (batches=", batches, "tg_offset=", max_upd, ")")
    sys.exit(0)

for upd in resultado:
    cb = upd.get("callback_query")
    if cb:
        try:
            cid = str((cb.get("message") or {}).get("chat", {}).get("id", ""))
            if cid in CHATS:
                answer_callback(cb.get("id", ""))
                handle_callback(cid, cb.get("data", ""))
        except Exception:
            pass
        continue
    msg = upd.get("message") or upd.get("edited_message") or {}
    cid = str((msg.get("chat") or {}).get("id", ""))
    txt = (msg.get("text") or "").strip()
    if not txt or cid not in CHATS:
        continue
    cmd = ""
    if str(txt.split()[0].split("@")[0].lower()).strip().startswith('/'):
        cmd = str(txt.split()[0].split("@")[0].lower()).strip().split()[0].split('@')[0].lower()

    try:
        if cmd == "/status":
            send_text_kb(cid, cmd_status(), STATUS_KB)
        elif cmd == "/hoje":
            send_text(cid, cmd_hoje())
        elif cmd in ("/baixar", "/download"):
            args = txt.split()
            alvo = args[1] if len(args) > 1 else "estado"
            _do_baixar(cid, alvo)
        elif cmd == "/estado":
            _do_baixar(cid, "estado")
        elif cmd == "/painel":
            _do_baixar(cid, "painel")
        elif cmd == "/critica":
            _do_baixar(cid, "critica")
        elif cmd == "/arquivo":
            args = txt.split()
            if len(args) < 2:
                send_text(cid, "Uso: /arquivo <nome>. Disponiveis: " + ", ".join(sorted(ALLOWED_FILES.keys())))
            else:
                _do_baixar(cid, args[1])
        elif cmd == "/fontes":
            try:
                import subprocess
                out = subprocess.check_output(
                    [sys.executable, os.path.join(raiz, "orbit", "revisao.py"), raiz, "auditoria"],
                    text=True, stderr=subprocess.STDOUT, timeout=60, cwd=raiz)
                send_text(cid, out[:4000])
            except Exception as e:
                send_text(cid, f"erro em /fontes: {type(e).__name__}")
        elif cmd in ("/pdf", "/relatorio"):
            _do_action(cid, "pdf")
        elif cmd in ("/grafico", "/h1"):
            _do_action(cid, "h1")
        elif cmd in ("/estrategias", "/strat"):
            _do_action(cid, "strat")
        elif cmd in ("/heatmap",):
            _do_action(cid, "heatmap")
        elif cmd in ("/pacote", "/zip", "/tudo"):
            _do_action(cid, "pacote")
        elif cmd == "/menu":
            send_text_kb(cid, "PT-RIO ORBIT - escolha uma acao:", MAIN_MENU)
        elif cmd in ("/start", "/ajuda", "/help", "/menu"):
            send_text(cid,
                "PT-RIO ORBIT - comandos:\n"
                "/menu - menu interativo (botoes)\n"
                "/status - ESTADO.md (com botoes)\n"
                "/hoje - sorteios de hoje\n"
                "/grafico ou /h1 - grafico H1 (PNG)\n"
                "/estrategias - grafico de estrategias (PNG)\n"
                "/heatmap - heatmap hora x dia (PNG)\n"
                "/pdf ou /relatorio - PDF completo\n"
                "/pacote - ZIP com tudo\n"
                "/baixar [nome] - baixar arquivo\n"
                "  nomes: " + ", ".join(sorted(ALLOWED_FILES.keys())) + "\n"
                "/estado /painel /critica - atalhos\n"
                "/fontes - auditoria das fontes (texto)")
        elif cmd == "/versao":
            send_text(cid, cmd_versao())
        elif cmd in ("/logs", "/log"):
            send_text(cid, cmd_logs()[:4000])
        elif cmd in ("/historico", "/history"):
            send_text(cid, cmd_historico()[:4000])
        elif cmd in ("/saude", "/health"):
            send_text(cid, cmd_saude()[:4000])
        elif cmd in ("/diagnostico", "/diag"):
            send_text(cid, cmd_diagnostico()[:4000])
        elif cmd in ("/auditoria", "/audit"):
            send_text(cid, cmd_auditoria())
        elif cmd in ("/testes", "/test"):
            send_text(cid, cmd_testes()[:4000])
        elif cmd in ("/integridade", "/integrity"):
            send_text(cid, cmd_integridade()[:4000])
        elif cmd in ("/comparar", "/compare"):
            send_text(cid, cmd_comparar()[:4000])
        elif cmd == "/backup":
            _do_action(cid, "backup")
        else:
            if cmd:
                send_text(cid, f"Comando desconhecido: {cmd}. Envie /ajuda para a lista.")
    except Exception:
        pass

if max_upd != offset:
    state["tg_offset"] = max_upd
    save_state(state)
