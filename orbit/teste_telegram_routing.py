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

# Acesso público: uma central no Telegram; comandos operacionais internos
# continuam utilizáveis pelo Termux via workflow_dispatch/TG_CMD.
public_dispatch = cloud[cloud.rfind("for upd in resultado:"):]
assert 'if cmd in ("/orbit", "/menu", "/start", "/ajuda", "/help"):' in public_dispatch
assert 'Comandos operacionais avançados podem ser disparados pelo menu do Termux.' in public_dispatch
assert 'if CHAT_ENV and TG_CMD_ENV:' in cloud
assert '_run_command_text(CHAT_ENV, TG_CMD_ENV, force=True)' in cloud
assert 'callback_data": "act:owner_local"' in cloud
assert 'callback_data": "act:owner_cloud"' in cloud

termux = (ROOT / "orbit" / "menu.sh").read_text(encoding="utf-8")
assert 'modo=telegram -f tg_cmd="$cmd"' in termux
assert 'Enviar comando ao sistema (resposta no Telegram)' in termux
assert 'Painel no navegador' not in termux and 'termux-open' not in termux
assert 'painel_navegador' not in termux
print("telegram central + Termux: OK (entrada única, TG_CMD interno e sem navegador)")


# O resumo local/Telegram usa a chave d["pend"] produzida por carregar().
# Este caso mínimo reproduz uma base vazia e impede regressao KeyError: pending.
import datetime
import painel2
dados_vazios = {
    "perf": [], "pend": [], "conf": [], "livro": 0,
    "npreds": 0, "sorteios": [],
}
resumo = painel2.blocos_texto(dados_vazios, datetime.datetime(2026, 12, 21, 12, 0))
assert any("Palpites pendentes: 0" in bloco for bloco in resumo)
assert any("Sorteios completos registrados: 0" in bloco for bloco in resumo)

# O menu principal concentra as três apresentações em um único submenu.
assert 'echo " 2) Consultas e painel"' in termux
assert 'consultas_painel() {' in termux
assert 'python3 orbit/tela.py; pausa' in termux
assert 'python3 orbit/tela.py --vivo 5' in termux
assert 'painel_navegador; pausa' in termux
assert 'echo " 1) Palpites no Termux"' in termux
assert 'echo " 2) Tela ao vivo (atualiza a cada 5 minutos)"' in termux
assert 'echo " 3) Painel completo no navegador"' in termux
assert 'git merge --ff-only origin/main' in termux
assert 'branches locais e origin/main divergiram' in termux.lower() or 'divergiram' in termux.lower()
assert 'git pull -q --ff-only origin main' not in termux
print("consultas Termux + painel + resumo sem KeyError + atualização segura: OK")
