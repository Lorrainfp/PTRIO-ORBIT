"""Telegram do PT-RIO: so ENVIA mensagens (nao recebe comandos).
Uso: ptrio_telegram.py configurar | descobrir | teste | enviar [TEXTO]"""
import getpass, json, os, sys, urllib.request
sys.dont_write_bytecode = True
API = os.environ.get("PTRIO_TG_API", "https://api.telegram.org")
DIR = os.environ.get("PTRIO_SEGREDOS", os.path.expanduser("~/.ptrio_segredos"))
ARQ = os.path.join(DIR, "telegram.json")


def ler():
    try:
        with open(ARQ) as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def gravar(d):
    os.makedirs(DIR, mode=0o700, exist_ok=True)
    fd = os.open(ARQ, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(d, f)


def chamar(token, metodo, dados=None):
    req = urllib.request.Request(
        f"{API}/bot{token}/{metodo}", data=json.dumps(dados or {}).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    except Exception as e:
        return {"ok": False, "description": type(e).__name__}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    cfg = ler()
    if cmd == "configurar":
        tok = getpass.getpass("Cole o token (nao aparece na tela): ").strip()
        r = chamar(tok, "getMe")
        if not r.get("ok"):
            print("Token recusado:", r.get("description")); return 1
        gravar({"token": tok})
        print("Token valido. Bot: @" + r["result"]["username"])
        print("Agora abra o bot, envie /start e rode: descobrir"); return 0
    if "token" not in cfg:
        print("Falta configurar. Rode: configurar"); return 1
    if cmd == "descobrir":
        r = chamar(cfg["token"], "getUpdates")
        msgs = [u["message"] for u in r.get("result", [])
                if u.get("message", {}).get("chat", {}).get("type") == "private"]
        if not msgs:
            print("Nenhuma mensagem. Abra o bot, envie /start e rode de novo."); return 1
        c = msgs[-1]["chat"]
        cfg["chat_id"] = c["id"]; gravar(cfg)
        print("Chat salvo:", c.get("first_name", "?"), "(so este chat recebe)"); return 0
    if "chat_id" not in cfg:
        print("Falta o chat. Rode: descobrir"); return 1
    if cmd in ("teste", "enviar"):
        if cmd == "teste":
            txt = "PT-RIO: conexao com o Telegram OK."
        else:
            txt = sys.argv[2] if len(sys.argv) > 2 else sys.stdin.read()
        r = chamar(cfg["token"], "sendMessage",
                   {"chat_id": cfg["chat_id"], "text": txt[:4000]})
        print("Enviado." if r.get("ok") else "Falhou: " + str(r.get("description")))
        return 0 if r.get("ok") else 1
    print(__doc__); return 1


sys.exit(main())
