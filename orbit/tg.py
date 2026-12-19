"""Telegram do ORBIT 1.1. Uso: tg.py msg TEXTO | painel ARQUIVO LEGENDA ESTADO NOVIDADE | quem
Le TG_TOKEN e TG_CHAT (IDs separados por virgula) do ambiente. Nunca imprime o token."""
import json, os, sys, time, urllib.error, urllib.request, uuid
sys.dont_write_bytecode = True
API = os.environ.get("PTRIO_TG_API", "https://api.telegram.org")
TOK = os.environ.get("TG_TOKEN", "")
CHATS = [c.strip() for c in os.environ.get("TG_CHAT", "").split(",") if c.strip()]


def chamar(metodo, dados=None, arq=None):
    url = f"{API}/bot{TOK}/{metodo}"
    try:
        if arq is None:
            req = urllib.request.Request(url, data=json.dumps(dados or {}).encode(), headers={"Content-Type": "application/json"})
        else:
            b = uuid.uuid4().hex
            corpo = b""
            for k, v in (dados or {}).items():
                corpo += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
            campo, nome, conteudo = arq
            corpo += (f'--{b}\r\nContent-Disposition: form-data; name="{campo}"; filename="{nome}"\r\n'
                      'Content-Type: text/html\r\n\r\n').encode() + conteudo + f"\r\n--{b}--\r\n".encode()
            req = urllib.request.Request(url, data=corpo, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.load(e)
        except Exception:
            return {"ok": False, "description": f"HTTP {e.code}"}
    except Exception as e:
        return {"ok": False, "description": type(e).__name__}


def msg(texto):
    ok = bool(CHATS)
    for c in CHATS:
        r = chamar("sendMessage", {"chat_id": c, "text": texto[:4000]})
        print("Enviado." if r.get("ok") else "Falhou: " + str(r.get("description")))
        ok = ok and bool(r.get("ok"))
    return 0 if ok else 1


def painel(arq, leg, estado, novidade):
    try:
        st = json.load(open(estado))
    except Exception:
        st = {}
    msgs, hoje = st.get("painel_msg", {}), time.strftime("%Y-%m-%d")
    if novidade != "1" and st.get("painel_dia") == hoje and all(c in msgs for c in CHATS):
        print("painel: sem novidade")
        return 0
    conteudo, ok = open(arq, "rb").read(), True
    for c in CHATS:
        if msgs.get(c):
            media = json.dumps({"type": "document", "media": "attach://doc", "caption": leg[:900]})
            r = chamar("editMessageMedia", {"chat_id": c, "message_id": msgs[c], "media": media}, ("doc", "painel_ptrio.html", conteudo))
            if r.get("ok") or "not modified" in str(r.get("description", "")):
                continue
        r = chamar("sendDocument", {"chat_id": c, "caption": leg[:900]}, ("document", "painel_ptrio.html", conteudo))
        if r.get("ok"):
            msgs[c] = r["result"]["message_id"]
        else:
            ok = False
            print("Falhou:", r.get("description"))
    st["painel_msg"], st["painel_dia"] = msgs, hoje
    with open(estado, "w") as f:
        json.dump(st, f)
    print("painel atualizado" if ok else "painel: falha parcial")
    return 0 if ok else 1


def quem():
    vistos = {}
    for u in chamar("getUpdates", {"timeout": 0}).get("result", []):
        c = (u.get("message") or {}).get("chat") or {}
        if c.get("type") == "private" and str(c.get("id")) not in CHATS:
            vistos[c["id"]] = c.get("first_name", "?")
    for cid, nm in vistos.items():
        print(f"ID de chat de {nm}: {cid}")
        chamar("sendMessage", {"chat_id": cid, "text": f"Seu ID de chat e {cid}. Envie este numero ao responsavel pelo projeto para autorizar o recebimento dos avisos."})
    if not vistos:
        print("ninguem novo escreveu ao bot")
    return 0


if __name__ == "__main__":
    c, a = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    sys.exit(msg(a[0]) if c == "msg" else painel(*a) if c == "painel" else quem() if c == "quem" else 2)
