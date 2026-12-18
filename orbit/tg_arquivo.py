"""Envia um arquivo ao Telegram (sendDocument). Uso: tg_arquivo.py ARQUIVO [LEGENDA]. Nunca imprime o token."""
import json, os, sys, urllib.request, uuid
sys.dont_write_bytecode = True
API = os.environ.get("PTRIO_TG_API", "https://api.telegram.org")
DIR = os.environ.get("PTRIO_SEGREDOS", os.path.expanduser("~/.ptrio_segredos"))
try:
    cfg = json.load(open(os.path.join(DIR, "telegram.json")))
    arq, leg = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
    b = uuid.uuid4().hex
    def campo(n, v):
        return f'--{b}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode()
    corpo = campo("chat_id", cfg["chat_id"]) + campo("caption", leg[:200])
    corpo += (f'--{b}\r\nContent-Disposition: form-data; name="document"; filename="{os.path.basename(arq)}"\r\n'
              'Content-Type: text/html\r\n\r\n').encode() + open(arq, "rb").read() + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(f"{API}/bot{cfg['token']}/sendDocument", data=corpo,
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        j = json.load(r)
    print("Arquivo enviado." if j.get("ok") else "Falhou: " + str(j.get("description")))
except Exception as e:
    print("Falhou:", type(e).__name__)
