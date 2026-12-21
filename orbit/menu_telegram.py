#!/usr/bin/env python3
"""
Registra o comando /orbit no menu do Telegram.
Falhas transitorias de rede sao repetidas; o token nunca e exibido.
"""
import json
import os
import time
import urllib.error
import urllib.request

from catalogo_comandos import COMANDOS


def register_commands(token, commands=COMANDOS, opener=None, sleep_fn=None):
    opener = opener or urllib.request.urlopen
    sleep_fn = sleep_fn or time.sleep
    payload = {"commands": [
        {"command": command, "description": description[:100]}
        for command, description in commands
    ]}
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/setMyCommands",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )

    for attempt in range(5):
        try:
            with opener(request, timeout=30) as response:
                result = json.loads(response.read().decode("utf-8"))
            if result.get("ok"):
                print(f"menu_telegram: {len(commands)} comandos registrados no menu do Telegram")
                return 0
            print("menu_telegram: Telegram recusou setMyCommands")
            return 1
        except urllib.error.HTTPError as exc:
            retryable = exc.code == 429 or 500 <= exc.code <= 599
            if not retryable:
                print(f"menu_telegram: erro HTTP nao recuperavel ({exc.code})")
                return 1
            retry_after = exc.headers.get("Retry-After", "") if exc.headers else ""
            try:
                delay = min(60, max(1, int(retry_after)))
            except (TypeError, ValueError):
                delay = min(16, 2 ** (attempt + 1))
            error_name = f"HTTP {exc.code}"
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            delay = min(16, 2 ** (attempt + 1))
            error_name = type(exc).__name__
        except (ValueError, json.JSONDecodeError) as exc:
            print(f"menu_telegram: resposta invalida ({type(exc).__name__})")
            return 1

        if attempt == 4:
            print(f"menu_telegram: falha apos 5 tentativas ({error_name})")
            return 1
        print(f"menu_telegram: {error_name}; nova tentativa em {delay}s ({attempt + 1}/5)")
        sleep_fn(delay)
    return 1


def main():
    token = os.environ.get("TG_TOKEN", "").strip()
    if not token:
        print("menu_telegram: TG_TOKEN ausente; pulando setMyCommands")
        return 0
    return register_commands(token)


if __name__ == "__main__":
    raise SystemExit(main())
