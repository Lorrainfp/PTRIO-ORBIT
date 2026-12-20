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
    if not data.startswith("dl:"):
        send_text(cid, f"Acao desconhecida: {data}")
        return
    nome = data[3:]
    _do_baixar(cid, nome)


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
    cmd = txt.split()[0].split("@")[0].lower()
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
        elif cmd == "/pdf":
            send_text(cid, "PDF nao e gerado na nuvem (sem fpdf2). Use /baixar estado, /painel ou /critica. "
                           "Para PDF, rode no Termux: bash ~/pdf_sistema.sh")
        elif cmd in ("/start", "/ajuda", "/help", "/menu"):
            send_text(cid,
                "PT-RIO ORBIT - comandos:\n"
                "/status - ESTADO.md (com botoes para baixar)\n"
                "/hoje - sorteios de hoje\n"
                "/baixar [nome] - baixar arquivo\n"
                "  nomes: " + ", ".join(sorted(ALLOWED_FILES.keys())) + "\n"
                "/estado - atalho /baixar estado\n"
                "/painel - atalho /baixar painel\n"
                "/critica - atalho /baixar critica\n"
                "/fontes - auditoria das fontes (texto)\n"
                "/pdf - explicacao (PDF so no Termux)")
        else:
            send_text(cid, f"Comando desconhecido: {cmd}. Envie /ajuda para a lista.")
    except Exception:
        pass

if max_upd != offset:
    state["tg_offset"] = max_upd
    save_state(state)
