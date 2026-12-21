#!/usr/bin/env python3
"""Testes de regressao para retry do menu e entrega de arquivos por callback."""
import io
import pathlib
import sys
import urllib.error

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "orbit"))
import menu_telegram


def response(payload):
    return io.BytesIO(payload)


calls = []
delays = []

def flaky_opener(request, timeout):
    calls.append((request.full_url.rsplit("/", 1)[-1], timeout))
    if len(calls) == 1:
        raise urllib.error.URLError("Connection reset by peer")
    return response(b'{"ok":true,"result":true}')


assert menu_telegram.register_commands(
    "test-token", [("orbit", "Central")], opener=flaky_opener,
    sleep_fn=delays.append,
) == 0
assert len(calls) == 2, "menu nao repetiu apos falha transitoria"
assert delays == [2], f"backoff inesperado: {delays}"


nonretry_calls = []
def rejected_opener(request, timeout):
    nonretry_calls.append(1)
    raise urllib.error.HTTPError(request.full_url, 400, "Bad Request", {}, None)

assert menu_telegram.register_commands(
    "test-token", [("orbit", "Central")], opener=rejected_opener,
    sleep_fn=lambda _delay: None,
) == 1
assert len(nonretry_calls) == 1, "erro HTTP 400 nao deveria repetir"

cloud = (ROOT / "orbit" / "tg_comandos.py").read_text(encoding="utf-8")
assert 'if data.startswith("dl:"):' in cloud
callback = cloud[cloud.index("def handle_callback"):cloud.index("\ndef cmd_status")]
assert '_ensure_artifacts()' in callback and 'data[3:]' in callback, (
    "callback dl:painel precisa gerar/validar artefatos antes de enviar"
)
assert 'Erro callback:' in cloud, "falhas de callback precisam ser reportadas no Telegram"

print("telegram routing: OK (retry de rede, erro HTTP definitivo e dl:painel)")

# O painel web local e o Telegram devem usar o mesmo renderer e a mesma branch.
menu = (ROOT / "orbit" / "menu.sh").read_text(encoding="utf-8")
assert "orbit/dashboard.py" in menu and "orbit/painel2.py" not in menu
assert not (ROOT / "orbit" / "painel2.py").exists()
assert "git pull -q --ff-only origin main" not in menu
assert 'gh workflow run orbit.yml -f modo="$1" --ref "$ref"' in menu
poller = (ROOT / "orbit" / "poller_local.py").read_text(encoding="utf-8")
cloud = poller[poller.index("def forward_cloud"):poller.index("\ndef maybe_pull")]
assert '["git", "branch", "--show-current"]' in cloud
assert '"--ref", ref' in cloud and '"--ref", "main"' not in cloud
print("unified panel routing: OK (Termux + Telegram + cloud branch)")
