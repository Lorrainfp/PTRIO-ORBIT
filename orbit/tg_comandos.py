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
    msg = upd.get("message") or upd.get("edited_message") or {}
    cid = str((msg.get("chat") or {}).get("id", ""))
    txt = (msg.get("text") or "").strip()
    if not txt or cid not in CHATS:
        continue
    cmd = txt.split()[0].split("@")[0].lower()
    try:
        if cmd == "/status":
            send_text(cid, cmd_status())
        elif cmd == "/hoje":
            send_text(cid, cmd_hoje())
    except Exception:
        pass

if max_upd != offset:
    state["tg_offset"] = max_upd
    save_state(state)
