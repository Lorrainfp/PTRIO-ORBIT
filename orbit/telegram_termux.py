#!/usr/bin/env python3
"""Gera e envia os artefatos do PT-RIO ao Telegram pelo Termux, um a um.

Uso:
  python3 orbit/telegram_termux.py . tree
  python3 orbit/telegram_termux.py . build
  python3 orbit/telegram_termux.py . send
  python3 orbit/telegram_termux.py . all

Credenciais: ~/.ptrio_tg.env ou ~/.ptrio_segredos/telegram.json.
Também aceita TG_TOKEN e TG_CHAT no ambiente. Nunca imprime o token.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
MODE = sys.argv[2] if len(sys.argv) > 2 else "tree"
sys.path.insert(0, str(ROOT / "orbit"))
from catalogo_comandos import (
    MENUS, ARQUIVOS, ARQUIVO_PATHS, ARQUIVO_TIPOS,
    ENTREGAS_INDIVIDUAIS, ROTULOS_ARQUIVOS,
)

API = os.environ.get("PTRIO_TG_API", "https://api.telegram.org").rstrip("/")

def credentials():
    token = os.environ.get("TG_TOKEN", "").strip()
    chats = [x.strip() for x in os.environ.get("TG_CHAT", "").split(",") if x.strip()]
    env_path = Path.home() / ".ptrio_tg.env"
    if env_path.is_file():
        for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "TG_TOKEN" and not token:
                token = v.strip().strip('"').strip("'")
            if k.strip() == "TG_CHAT" and not chats:
                chats = [x.strip() for x in v.strip().strip('"').strip("'").split(",") if x.strip()]
    secret_dir = Path(os.environ.get("PTRIO_SEGREDOS", str(Path.home() / ".ptrio_segredos")))
    secret_file = secret_dir / "telegram.json"
    if secret_file.is_file():
        try:
            data = json.loads(secret_file.read_text(encoding="utf-8"))
            token = token or str(data.get("token", "")).strip()
            if not chats and data.get("chat_id") is not None:
                chats = [str(data["chat_id"]).strip()]
        except (OSError, ValueError):
            pass
    if not token or not chats:
        raise RuntimeError("Credenciais ausentes. Configure ~/.ptrio_tg.env ou ~/.ptrio_segredos/telegram.json.")
    return token, chats

def api_upload(token, chat, path, kind, caption):
    method = "sendPhoto" if kind == "photo" and path.stat().st_size <= 10 * 1024 * 1024 else "sendDocument"
    field = "photo" if method == "sendPhoto" else "document"
    boundary = uuid.uuid4().hex
    chunks = []
    def part(name, value):
        chunks.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n").encode())
    part("chat_id", chat)
    part("caption", caption[:900])
    mime = "image/png" if method == "sendPhoto" else (
        "application/pdf" if path.suffix.lower() == ".pdf" else
        "text/html" if path.suffix.lower() == ".html" else
        "application/octet-stream")
    chunks.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{path.name}\"\r\nContent-Type: {mime}\r\n\r\n").encode())
    chunks.append(path.read_bytes())
    chunks.append(f"\r\n--{boundary}--\r\n".encode())
    req = urllib.request.Request(
        f"{API}/bot{token}/{method}", data=b"".join(chunks),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=90) as response:
        result = json.loads(response.read().decode("utf-8"))
    return bool(result.get("ok")), result.get("description", "")

def build():
    cmd = [sys.executable, str(ROOT / "orbit/artefatos_telegram.py"), str(ROOT), "build"]
    subprocess.run(cmd, cwd=ROOT, check=True)
    subprocess.run([sys.executable, str(ROOT / "orbit/artefatos_telegram.py"), str(ROOT), "check"],
                   cwd=ROOT, check=True)

def show_tree():
    print("PT-RIO ORBIT — CENTRAL ÚNICA")
    print("/orbit")
    for menu in MENUS.values():
        print("  " + menu["titulo"])
        for label, action, _desc in menu["acoes"]:
            print("    - " + label + " [" + action + "]")
    print("  ARQUIVOS")
    for label, key in ARQUIVOS:
        print("    - " + label + " [" + key + "] -> " + ARQUIVO_PATHS[key])
    print("ORDEM DA ENTREGA COMPLETA")
    for index, key in enumerate(ENTREGAS_INDIVIDUAIS, 1):
        print(f"  {index:02d}. {key} -> {ARQUIVO_PATHS[key]} ({ARQUIVO_TIPOS[key]})")
    print("ENTREGA COMPLETA: arquivos individuais; sem ZIP.")

def send_all():
    token, chats = credentials()
    labels = {key: label for label, key in ROTULOS_ARQUIVOS}
    ok = fail = 0
    for key in ENTREGAS_INDIVIDUAIS:
        path = ROOT / ARQUIVO_PATHS[key]
        if not path.is_file() or path.stat().st_size == 0:
            print("AUSENTE:", ARQUIVO_PATHS[key])
            fail += len(chats)
            continue
        kind = ARQUIVO_TIPOS[key]
        caption = "PT-RIO — " + labels.get(key, key) + " | arquivo individual"
        for chat in chats:
            try:
                sent, reason = api_upload(token, chat, path, kind, caption)
                if sent:
                    ok += 1
                    print("ENVIADO:", ARQUIVO_PATHS[key], "->", chat)
                else:
                    fail += 1
                    print("FALHA:", ARQUIVO_PATHS[key], reason)
            except Exception as exc:
                fail += 1
                print("FALHA:", ARQUIVO_PATHS[key], type(exc).__name__, str(exc)[:180])
            time.sleep(1.05)
    print(f"RESULTADO: {ok} envios confirmados; {fail} falhas.")
    return 0 if fail == 0 else 1

def main():
    if MODE == "tree":
        show_tree()
        return 0
    if MODE == "build":
        build()
        return 0
    if MODE == "send":
        subprocess.run([sys.executable, str(ROOT / "orbit/artefatos_telegram.py"), str(ROOT), "check"],
                       cwd=ROOT, check=True)
        return send_all()
    if MODE == "all":
        build()
        return send_all()
    print(__doc__)
    return 2

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print("ERRO TELEGRAM TERMUX:", type(exc).__name__, str(exc)[:400], file=sys.stderr)
        raise SystemExit(1)
