#!/usr/bin/env python3
"""
orbit/poller_local.py - poller local no Termux.
- Responde instantaneamente comandos de leitura.
- Encaminha comandos pesados/mutaveis para GitHub Actions via gh workflow run -f tg_cmd=...
- --set-owner local|cloud atualiza data/state.json e faz push.
"""
import os
import sys
import json
import time
import subprocess
import urllib.request
import urllib.error

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.join(RAIZ, "orbit") not in sys.path:
    sys.path.insert(0, os.path.join(RAIZ, "orbit"))
try:
    import agent as AG
except Exception as e:
    print("agent import falhou:", e)
    AG = None

OFF_PATH = os.path.expanduser("~/.ptrio_poller_offset.json")
STOP_RUNNING = False
TOKEN = ""
TG_CHAT = ""
LAST_PULL = 0.0

MENU_KB = {
    "inline_keyboard": [
        [{"text": "Grafico H1", "callback_data": "act:h1"},
         {"text": "Estrategias", "callback_data": "act:strat"}],
        [{"text": "PDF completo", "callback_data": "act:pdf"},
         {"text": "Critica", "callback_data": "act:critica"}],
        [{"text": "Estado", "callback_data": "act:estado"},
         {"text": "Fontes", "callback_data": "act:fontes"}],
        [{"text": "Painel HTML", "callback_data": "act:painel"},
         {"text": "Pacote ZIP", "callback_data": "act:pacote"}],
        [{"text": "Hoje", "callback_data": "act:hoje"},
         {"text": "Atualizar", "callback_data": "act:refresh"}],
        [{"text": "Versao", "callback_data": "act:versao"},
         {"text": "Saude", "callback_data": "act:saude"}],
        [{"text": "Diagnostico", "callback_data": "act:diag"},
         {"text": "Logs", "callback_data": "act:logs"}],
        [{"text": "Auditoria", "callback_data": "act:audit"},
         {"text": "Testes", "callback_data": "act:testes"}],
        [{"text": "Integridade", "callback_data": "act:integridade"},
         {"text": "Backup", "callback_data": "act:backup"}],
        [{"text": "Comparar", "callback_data": "act:comparar"},
         {"text": "Historico", "callback_data": "act:historico"}],
        [{"text": "Analisar", "callback_data": "act:analisar"},
         {"text": "Corrigir PR", "callback_data": "act:corrigir"}],
        [{"text": "Atualizar PR", "callback_data": "act:atualizar"},
         {"text": "Deploy", "callback_data": "act:deploy"}],
        [{"text": "Agenda", "callback_data": "act:agenda"},
         {"text": "Ajuda", "callback_data": "act:ajuda"}],
    ]
}

AJUDA = (
    "PT-RIO ORBIT - comandos (poller local ativo):\n"
    "/menu - menu interativo\n"
    "/status - ESTADO.md instantaneo\n"
    "/hoje - sorteios de hoje (local)\n"
    "/versao /saude /diagnostico /integridade /testes /logs /historico\n"
    "/analisar /auditoria /fontes /agenda\n"
    "/agendar <nome> diario HH:MM <acao>\n"
    "/agendar <nome> cada <N> min <acao>\n"
    "/cancelar <nome> /agenda /owner cloud\n"
    "Pesados encaminhados a nuvem:\n"
    "/grafico /h1 /estrategias /heatmap /pdf /relatorio /pacote /backup\n"
    "/corrigir /atualizar /deploy /baixar /estado /painel /critica\n"
    "Comandos locais respondem na hora; pesados chegam quando o run executar."
)


def load_env():
    env = {}
    p = os.path.expanduser("~/.ptrio_tg.env")
    if os.path.isfile(p):
        for line in open(p, "r", encoding="utf-8"):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    for k in ("TG_TOKEN", "TG_CHAT"):
        if os.environ.get(k):
            env[k] = os.environ[k].strip()
    return env


def tg_api(method, payload=None, timeout=40):
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"
    data = json.dumps(payload or {}).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def send_msg(cid, text, kb=None):
    payload = {"chat_id": cid, "text": str(text)[:4000]}
    if kb:
        payload["reply_markup"] = kb
    try:
        return tg_api("sendMessage", payload)
    except Exception as e:
        print("send_msg erro:", e, flush=True)
        return None


def save_offset(off):
    try:
        with open(OFF_PATH, "w", encoding="utf-8") as f:
            json.dump({"offset": int(off)}, f)
    except Exception:
        pass


def load_offset():
    if os.path.isfile(OFF_PATH):
        try:
            return int(json.load(open(OFF_PATH, "r", encoding="utf-8")).get("offset", 0))
        except Exception:
            return 0
    sp = os.path.join(RAIZ, "data", "state.json")
    if os.path.isfile(sp):
        try:
            return int(json.load(open(sp, "r", encoding="utf-8")).get("tg_offset", 0) or 0)
        except Exception:
            return 0
    return 0


def set_owner_git(raiz, owner):
    try:
        subprocess.run(["git", "pull", "--rebase", "--autostash", "-q"], cwd=raiz, timeout=60)
    except Exception:
        pass
    AG.set_owner_file(raiz, owner)
    subprocess.run(["git", "add", "data/state.json"], cwd=raiz)
    chk = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=raiz)
    if chk.returncode != 0:
        c = subprocess.run(
            ["git", "-c", "user.name=ptrio-orbit", "-c", "user.email=ptrio-orbit@users.noreply.github.com",
             "commit", "-m", f"poller: tg_mode={owner}"],
            cwd=raiz, capture_output=True, text=True, timeout=60,
        )
        ok_push = False
        for _ in range(3):
            pr = subprocess.run(["git", "push"], cwd=raiz, capture_output=True, text=True, timeout=60)
            if pr.returncode == 0:
                ok_push = True
                break
            subprocess.run(["git", "pull", "--rebase", "--autostash", "-q"], cwd=raiz, timeout=60)
            time.sleep(2)
        if not ok_push:
            return False, f"tg_mode={owner} salvo local, mas push falhou; rode git push manualmente"
    return True, f"tg_mode={owner} ativo"


def forward_cloud(cid, raw):
    try:
        r = subprocess.run(
            ["gh", "workflow", "run", "orbit.yml", "-f", "modo=auto", "-f", f"tg_cmd={raw}", "--ref", "main"],
            cwd=RAIZ, capture_output=True, text=True, timeout=40,
        )
        if r.returncode == 0:
            send_msg(cid, f"Enviado para nuvem: {raw[:100]}\nA entrega ocorre no run do GitHub Actions.")
        else:
            send_msg(cid, f"Falha ao acionar nuvem: {(r.stderr or r.stdout).strip()[:300]}")
    except Exception as e:
        send_msg(cid, f"Erro ao acionar nuvem: {type(e).__name__}: {e}")


def maybe_pull():
    global LAST_PULL
    if time.time() - LAST_PULL < 600:
        return
    LAST_PULL = time.time()
    try:
        subprocess.run(["git", "pull", "--rebase", "--autostash", "-q"], cwd=RAIZ, timeout=30)
    except Exception:
        pass


def handle_local_text(cid, txt):
    global STOP_RUNNING
    s = (txt or "").strip()
    if not s:
        return True
    if not s.startswith("/"):
        return True
    parts = s.split(maxsplit=1)
    cmd = parts[0].split("@")[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if cmd in ("/menu", "/start", "/ajuda", "/help"):
        send_msg(cid, AJUDA, MENU_KB)
        return True
    if cmd == "/status":
        p = os.path.join(RAIZ, "ESTADO.md")
        body = open(p, "r", encoding="utf-8", errors="replace").read()[:3500] if os.path.isfile(p) else "ESTADO.md ausente"
        send_msg(cid, "ESTADO.md (local instantaneo):\n" + body)
        return True
    if cmd == "/hoje":
        send_msg(cid, AG.hoje(RAIZ) if AG else "agent.py ausente")
        return True
    if cmd == "/versao":
        send_msg(cid, AG.versao(RAIZ) if AG else "agent.py ausente")
        return True
    if cmd in ("/saude", "/health"):
        send_msg(cid, AG.saude(RAIZ)[:4000] if AG else "agent.py ausente")
        return True
    if cmd in ("/diagnostico", "/diag"):
        send_msg(cid, AG.diagnostico(RAIZ)[:4000] if AG else "agent.py ausente")
        return True
    if cmd in ("/integridade", "/integrity"):
        send_msg(cid, AG.integridade(RAIZ)[:4000] if AG else "agent.py ausente")
        return True
    if cmd in ("/testes", "/test"):
        send_msg(cid, AG.testes(RAIZ)[:4000] if AG else "agent.py ausente")
        return True
    if cmd in ("/logs", "/log"):
        send_msg(cid, AG.logs(RAIZ)[:4000] if AG else "agent.py ausente")
        return True
    if cmd in ("/historico", "/history"):
        send_msg(cid, AG.historico(RAIZ)[:4000] if AG else "agent.py ausente")
        return True
    if cmd in ("/analisar", "/analise"):
        send_msg(cid, AG.analisar(RAIZ)[:4000] if AG else "agent.py ausente")
        return True
    if cmd in ("/auditoria", "/audit"):
        send_msg(cid, AG.auditoria(RAIZ) if AG else "agent.py ausente")
        return True
    if cmd == "/fontes":
        send_msg(cid, AG.auditoria(RAIZ) if AG else "agent.py ausente")
        return True
    if cmd == "/agenda":
        send_msg(cid, AG.listar_agenda(RAIZ)[:4000] if AG else "agent.py ausente")
        return True
    if cmd == "/owner":
        ow = arg.strip().lower()
        if ow not in ("local", "cloud"):
            send_msg(cid, "Uso: /owner local | /owner cloud")
            return True
        ok, msg = set_owner_git(RAIZ, ow)
        send_msg(cid, msg)
        if ow == "cloud":
            STOP_RUNNING = True
        return True
    return False


def handle_local_callback(cid, cb_id, data):
    try:
        tg_api("answerCallbackQuery", {"callback_query_id": cb_id})
    except Exception:
        pass
    if data.startswith("act:"):
        act = data[4:]
        if act == "versao":
            send_msg(cid, AG.versao(RAIZ)); return True
        if act == "saude":
            send_msg(cid, AG.saude(RAIZ)[:4000]); return True
        if act in ("diag", "diagnostico"):
            send_msg(cid, AG.diagnostico(RAIZ)[:4000]); return True
        if act in ("audit", "auditoria"):
            send_msg(cid, AG.auditoria(RAIZ)); return True
        if act == "testes":
            send_msg(cid, AG.testes(RAIZ)[:4000]); return True
        if act in ("logs", "log"):
            send_msg(cid, AG.logs(RAIZ)[:4000]); return True
        if act in ("historico", "history"):
            send_msg(cid, AG.historico(RAIZ)[:4000]); return True
        if act in ("analisar", "analise"):
            send_msg(cid, AG.analisar(RAIZ)[:4000]); return True
        if act == "agenda":
            send_msg(cid, AG.listar_agenda(RAIZ)[:4000]); return True
        if act == "ajuda":
            send_msg(cid, AJUDA, MENU_KB); return True
    return False


def main():
    global TOKEN, TG_CHAT, STOP_RUNNING
    if "--set-owner" in sys.argv:
        idx = sys.argv.index("--set-owner")
        owner = sys.argv[idx + 1] if len(sys.argv) > idx + 1 else "cloud"
        if owner not in ("local", "cloud"):
            print("owner invalido (local|cloud)")
            return 1
        if not AG:
            print("agent.py ausente")
            return 1
        ok, msg = set_owner_git(RAIZ, owner)
        print(msg)
        return 0 if ok else 1

    env = load_env()
    TOKEN = env.get("TG_TOKEN", "")
    TG_CHAT = env.get("TG_CHAT", "")
    if not TOKEN:
        print("TG_TOKEN ausente. Crie ~/.ptrio_tg.env com:")
        print("TG_TOKEN=seu_token")
        print("TG_CHAT=seu_chat_id")
        return 1

    offset = load_offset()
    print(f"poller local iniciado (chat={TG_CHAT or 'qualquer'}, offset={offset})", flush=True)
    while not STOP_RUNNING:
        maybe_pull()
        try:
            res = tg_api("getUpdates", {"offset": offset, "timeout": 25, "limit": 20}, timeout=45)
        except urllib.error.HTTPError as e:
            try:
                body = e.read().decode("utf-8", errors="replace")
            except Exception:
                body = ""
            print("getUpdates HTTPError:", e.code, body[:200], flush=True)
            time.sleep(3)
            continue
        except Exception as e:
            print("getUpdates erro:", type(e).__name__, e, flush=True)
            time.sleep(3)
            continue

        if not res.get("ok"):
            print("getUpdates nao-ok:", str(res)[:200], flush=True)
            time.sleep(3)
            continue

        for upd in res.get("result", []):
            offset = max(offset, int(upd["update_id"]) + 1)
            save_offset(offset)
            if "message" in upd and upd["message"]:
                m = upd["message"]
                cid = m.get("chat", {}).get("id")
                txt = m.get("text", "") or ""
                if TG_CHAT and str(cid) != str(TG_CHAT):
                    continue
                if not txt.strip().startswith("/"):
                    continue
                if not handle_local_text(cid, txt):
                    forward_cloud(cid, txt.strip())
            elif "callback_query" in upd and upd["callback_query"]:
                cq = upd["callback_query"]
                data = cq.get("data", "") or ""
                cb_id = cq.get("id")
                cid = cq.get("message", {}).get("chat", {}).get("id")
                if TG_CHAT and str(cid) != str(TG_CHAT):
                    continue
                if not handle_local_callback(cid, cb_id, data):
                    forward_cloud(cid, data)
    print("poller local encerrado.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
