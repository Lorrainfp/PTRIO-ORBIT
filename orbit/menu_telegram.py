#!/usr/bin/env python3
"""
orbit/menu_telegram.py - registra comandos no menu / do Telegram via setMyCommands.
Nao envia mensagens no chat (evita spam). Le TG_TOKEN do ambiente.
"""
import os
import json
import urllib.request

from catalogo_comandos import COMANDOS

def main():
    token = os.environ.get("TG_TOKEN", "").strip()
    if not token:
        print("menu_telegram: TG_TOKEN ausente; pulando setMyCommands")
        return 0
    payload = {
        "commands": [{"command": c, "description": d[:100]} for c, d in COMANDOS]
    }
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/setMyCommands",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
        if data.get("ok"):
            print(f"menu_telegram: {len(COMANDOS)} comandos registrados no menu do Telegram")
            return 0
        print(f"menu_telegram: setMyCommands respondeu {data}")
        return 1
    except Exception as e:
        print(f"menu_telegram: falha {type(e).__name__}: {e}")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
