"""Responde comandos de leitura /status e /hoje no Telegram para o chat autorizado."""
import json, os, sqlite3, sys, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

sys.dont_write_bytecode = True
raiz = sys.argv[1] if len(sys.argv) > 1 else "."
API = os.environ.get("PTRIO_TG_API", "https://api.telegram.org")
seg_file = os.path.join(os.path.expanduser("~/.ptrio_segredos"), "telegram.json")
if not os.path.exists(seg_file):
    sys.exit(0)

cfg = json.load(open(seg_file, "r", encoding="utf-8"))
token = cfg.get("token", "")
chat_id = str(cfg.get("chat_id", ""))
if not token or not chat_id:
    sys.exit(0)

offset_file = "/tmp/ptrio_tg_offset.txt"
offset = 0
if os.path.exists(offset_file):
    try:
        offset = int(open(offset_file).read().strip())
    except Exception:
        offset = 0

def api_call(method, params=None):
    url = f"{API}/bot{token}/{method}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))

def responder(texto):
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": texto[:4000]}).encode("utf-8")
    req = urllib.request.Request(f"{API}/bot{token}/sendMessage", data=data)
    urllib.request.urlopen(req, timeout=20).read()

try:
    res = api_call("getUpdates", {"offset": offset, "timeout": 0})
except Exception:
    sys.exit(0)

if not res.get("ok"):
    sys.exit(0)

hoje_sp = datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%F")
max_upd = offset

for upd in res.get("result", []):
    uid = upd.get("update_id", 0)
    if uid >= max_upd:
        max_upd = uid + 1
    msg = upd.get("message") or upd.get("edited_message") or {}
    m_chat = str((msg.get("chat") or {}).get("id", ""))
    txt = (msg.get("text") or "").strip()
    if m_chat != chat_id or not txt:
        continue
    cmd = txt.split()[0].split("@")[0].lower()
    if cmd == "/status":
        est_p = os.path.join(raiz, "ESTADO.md")
        est = open(est_p, "r", encoding="utf-8", errors="replace").read().strip() if os.path.exists(est_p) else "ESTADO.md ausente"
        responder(est)
    elif cmd == "/hoje":
        st_p = os.path.join(raiz, "data", "store", "data.db")
        sorteios = []
        if os.path.exists(st_p):
            try:
                con = sqlite3.connect(f"file:{st_p}?mode=ro", uri=True)
                sorteios = [f"{r[0]} ({r[1]})" for r in con.execute(
                    "SELECT draw_time, GROUP_CONCAT(position || ':' || milhar, ', ') FROM v_clean_results WHERE draw_date = ? GROUP BY draw_time ORDER BY draw_time",
                    (hoje_sp,)
                ).fetchall()]
                con.close()
            except Exception as e:
                sorteios = [f"erro ao ler data.db: {type(e).__name__}"]
        corpo = f"PT-RIO /hoje ({hoje_sp})\n" + ("\n".join(sorteios) if sorteios else "Nenhum sorteio registrado hoje ainda.")
        responder(corpo)

with open(offset_file, "w") as fh:
    fh.write(str(max_upd))
