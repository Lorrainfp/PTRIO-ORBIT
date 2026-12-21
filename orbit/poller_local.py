#!/usr/bin/env python3
"""
orbit/poller_local.py - poller local no Termux.
- Responde instantaneamente comandos de leitura.
- Gera artefatos localmente (painel, critica, PDF, graficos) e entrega direto no Telegram.
- Encaminha para GitHub Actions somente acoes mutaveis (corrigir/atualizar/deploy).
"""
import os
import sys
import json
import time
import shutil
import zipfile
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
OUT_DIR = os.path.expanduser("~/.ptrio_out/site")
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
    "PT-RIO ORBIT - comandos (entrega direta local):\n"
    "/menu - menu interativo\n"
    "/status - ESTADO.md\n"
    "/hoje - sorteios de hoje\n"
    "/versao /saude /diagnostico /integridade /testes /logs /historico\n"
    "/analisar /auditoria /fontes /agenda\n"
    "/painel - index.html\n"
    "/critica - critica.html\n"
    "/pdf ou /relatorio - relatorio.pdf\n"
    "/h1 ou /grafico - h1.png\n"
    "/estrategias - strategies.png\n"
    "/heatmap - heatmap.png\n"
    "/pacote - ZIP com tudo\n"
    "/backup - ZIP rapido\n"
    "/agendar <nome> diario HH:MM <acao>\n"
    "/agendar <nome> cada <N> min <acao>\n"
    "/cancelar <nome> /owner cloud\n"
    "Mutaveis (nuvem): /corrigir /atualizar /deploy"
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


def tg_send_document(cid, file_path, caption=""):
    import uuid
    if not os.path.isfile(file_path):
        send_msg(cid, f"Arquivo nao encontrado: {os.path.basename(file_path)}")
        return False
    try:
        boundary = uuid.uuid4().hex
        def campo(nome, valor):
            return (f'--{boundary}\r\n'
                    f'Content-Disposition: form-data; name="{nome}"\r\n\r\n'
                    f'{valor}\r\n').encode("utf-8")
        corpo = campo("chat_id", str(cid))
        if caption:
            corpo += campo("caption", caption[:900])
        nome = os.path.basename(file_path)
        corpo += (f'--{boundary}\r\n'
                  f'Content-Disposition: form-data; name="document"; filename="{nome}"\r\n'
                  f'Content-Type: application/octet-stream\r\n\r\n').encode("utf-8")
        with open(file_path, "rb") as fh:
            corpo += fh.read()
        corpo += f"\r\n--{boundary}--\r\n".encode("utf-8")
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{TOKEN}/sendDocument",
            data=corpo,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8")).get("ok", False)
    except Exception as e:
        print("send_document erro:", e, flush=True)
        send_msg(cid, f"Falha ao enviar documento: {type(e).__name__}")
        return False


def tg_send_photo(cid, file_path, caption=""):
    import uuid
    if not os.path.isfile(file_path):
        send_msg(cid, f"Imagem nao encontrada: {os.path.basename(file_path)}")
        return False
    try:
        boundary = uuid.uuid4().hex
        def campo(nome, valor):
            return (f'--{boundary}\r\n'
                    f'Content-Disposition: form-data; name="{nome}"\r\n\r\n'
                    f'{valor}\r\n').encode("utf-8")
        corpo = campo("chat_id", str(cid))
        if caption:
            corpo += campo("caption", caption[:900])
        nome = os.path.basename(file_path)
        corpo += (f'--{boundary}\r\n'
                  f'Content-Disposition: form-data; name="photo"; filename="{nome}"\r\n'
                  'Content-Type: image/png\r\n\r\n').encode("utf-8")
        with open(file_path, "rb") as fh:
            corpo += fh.read()
        corpo += f"\r\n--{boundary}--\r\n".encode("utf-8")
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{TOKEN}/sendPhoto",
            data=corpo,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8")).get("ok", False)
    except Exception as e:
        print("send_photo erro:", e, flush=True)
        send_msg(cid, f"Falha ao enviar imagem: {type(e).__name__}")
        return False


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


def pull_now():
    try:
        subprocess.run(["git", "pull", "--rebase", "--autostash", "-q"], cwd=RAIZ, timeout=30)
    except Exception:
        pass


def set_owner_git(raiz, owner):
    pull_now()
    AG.set_owner_file(raiz, owner)
    subprocess.run(["git", "add", "data/state.json"], cwd=raiz)
    chk = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=raiz)
    if chk.returncode != 0:
        subprocess.run(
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
            pull_now()
            time.sleep(2)
        if not ok_push:
            return False, f"tg_mode={owner} salvo local, mas push falhou"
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
    if time.time() - LAST_PULL < 300:
        return
    LAST_PULL = time.time()
    pull_now()


# ---------------- geracao local ----------------
def _site_dir():
    os.makedirs(OUT_DIR, exist_ok=True)
    return OUT_DIR


def gen_painel():
    pull_now()
    out = _site_dir()
    subprocess.run([sys.executable, os.path.join(RAIZ, "orbit/dashboard.py"), RAIZ, out],
                   cwd=RAIZ, capture_output=True, text=True, timeout=90)
    p = os.path.join(out, "index.html")
    return p if os.path.isfile(p) else None


def gen_critica():
    pull_now()
    out = _site_dir()
    subprocess.run([sys.executable, os.path.join(RAIZ, "orbit/revisao.py"), RAIZ, "critica"],
                   cwd=RAIZ, capture_output=True, text=True, timeout=90)
    cands = [
        os.path.join(RAIZ, "site/critica.html"),
        os.path.join(RAIZ, "critica.html"),
    ]
    src = next((c for c in cands if os.path.isfile(c)), None)
    if not src:
        return None
    dst = os.path.join(out, "critica.html")
    shutil.copy2(src, dst)
    return dst


def gen_pdf():
    pull_now()
    out = _site_dir()
    dst = os.path.join(out, "relatorio.pdf")
    subprocess.run([sys.executable, os.path.join(RAIZ, "orbit/relatorio.py"), RAIZ, dst],
                   cwd=RAIZ, capture_output=True, text=True, timeout=120)
    return dst if os.path.isfile(dst) else None


def gen_plots():
    pull_now()
    out = _site_dir()
    pdir = os.path.join(out, "plots")
    os.makedirs(pdir, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(RAIZ, "orbit/plots.py"), RAIZ, pdir],
                   cwd=RAIZ, capture_output=True, text=True, timeout=120)
    return pdir


def pack_zip():
    pull_now()
    out = _site_dir()
    zp = os.path.join(os.path.expanduser("~"), f"ptrio_pacote_{int(time.time())}.zip")
    alvos = ["ESTADO.md", "CHANGELOG.md", "PENDENCIAS.md", "LEIAME.md", "PROTOCOLO.md", "data/state.json"]
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in alvos:
            fp = os.path.join(RAIZ, rel)
            if os.path.isfile(fp):
                z.write(fp, rel)
        for fn in ("index.html", "critica.html", "relatorio.pdf"):
            fp = os.path.join(out, fn)
            if os.path.isfile(fp):
                z.write(fp, f"site/{fn}")
        pdir = os.path.join(out, "plots")
        if os.path.isdir(pdir):
            for fn in sorted(os.listdir(pdir)):
                fp = os.path.join(pdir, fn)
                if os.path.isfile(fp) and fn.endswith(".png"):
                    z.write(fp, f"site/plots/{fn}")
    return zp


# ---------------- handlers ----------------
def deliver(kind, cid):
    if kind in ("painel", "html"):
        p = gen_painel()
        if p:
            tg_send_document(cid, p, "PT-RIO painel (HTML)")
        else:
            send_msg(cid, "Falha ao gerar o painel HTML.")
        return True
    if kind == "critica":
        p = gen_critica()
        if p:
            tg_send_document(cid, p, "PT-RIO critica (HTML)")
        else:
            send_msg(cid, "Falha ao gerar a critica HTML.")
        return True
    if kind in ("pdf", "relatorio"):
        p = gen_pdf()
        if p:
            tg_send_document(cid, p, "PT-RIO relatorio completo (PDF)")
        else:
            send_msg(cid, "Falha ao gerar o PDF (verifique fpdf2 no Termux).")
        return True
    if kind in ("h1", "grafico"):
        pdir = gen_plots()
        p = os.path.join(pdir, "h1.png")
        if os.path.isfile(p):
            tg_send_photo(cid, p, "H1 - progresso (taxa x p-valor)")
        else:
            send_msg(cid, "Grafico H1 nao gerado (matplotlib ausente ou sem dados).")
        return True
    if kind in ("strat", "estrategias"):
        pdir = gen_plots()
        p = os.path.join(pdir, "strategies.png")
        if os.path.isfile(p):
            tg_send_photo(cid, p, "Estrategias ao vivo x acaso")
        else:
            send_msg(cid, "Grafico de estrategias nao gerado.")
        return True
    if kind == "heatmap":
        pdir = gen_plots()
        p = os.path.join(pdir, "heatmap.png")
        if os.path.isfile(p):
            tg_send_photo(cid, p, "Cobertura hora x dia")
        else:
            send_msg(cid, "Heatmap nao gerado.")
        return True
    if kind == "estado":
        p = os.path.join(RAIZ, "ESTADO.md")
        if os.path.isfile(p):
            tg_send_document(cid, p, "PT-RIO estado")
        else:
            send_msg(cid, "ESTADO.md ausente.")
        return True
    if kind == "pacote":
        gen_painel(); gen_critica(); gen_pdf(); gen_plots()
        zp = pack_zip()
        tg_send_document(cid, zp, "PT-RIO pacote completo (estado + PDF + HTML + PNGs)")
        return True
    if kind == "backup":
        zp = pack_zip()
        tg_send_document(cid, zp, "PT-RIO backup rapido")
        return True
    return False


def handle_local_text(cid, txt):
    global STOP_RUNNING
    s = (txt or "").strip()
    if not s or not s.startswith("/"):
        return True
    parts = s.split(maxsplit=1)
    cmd = parts[0].split("@")[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if cmd in ("/menu", "/start", "/ajuda", "/help"):
        send_msg(cid, AJUDA, MENU_KB); return True
    if cmd == "/status":
        p = os.path.join(RAIZ, "ESTADO.md")
        body = open(p, "r", encoding="utf-8", errors="replace").read()[:3500] if os.path.isfile(p) else "ESTADO.md ausente"
        send_msg(cid, "ESTADO.md:\n" + body); return True
    if cmd == "/hoje":
        send_msg(cid, AG.hoje(RAIZ) if AG else "agent.py ausente"); return True
    if cmd == "/versao":
        send_msg(cid, AG.versao(RAIZ) if AG else "agent.py ausente"); return True
    if cmd in ("/saude", "/health"):
        send_msg(cid, AG.saude(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if cmd in ("/diagnostico", "/diag"):
        send_msg(cid, AG.diagnostico(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if cmd in ("/integridade", "/integrity"):
        send_msg(cid, AG.integridade(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if cmd in ("/testes", "/test"):
        send_msg(cid, AG.testes(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if cmd in ("/logs", "/log"):
        send_msg(cid, AG.logs(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if cmd in ("/historico", "/history"):
        send_msg(cid, AG.historico(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if cmd in ("/analisar", "/analise"):
        send_msg(cid, AG.analisar(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if cmd in ("/auditoria", "/audit", "/fontes"):
        send_msg(cid, AG.auditoria(RAIZ) if AG else "agent.py ausente"); return True
    if cmd == "/agenda":
        send_msg(cid, AG.listar_agenda(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if cmd == "/owner":
        ow = arg.strip().lower()
        if ow not in ("local", "cloud"):
            send_msg(cid, "Uso: /owner local | /owner cloud"); return True
        ok, msg = set_owner_git(RAIZ, ow)
        send_msg(cid, msg)
        if ow == "cloud":
            STOP_RUNNING = True
        return True
    if cmd in ("/painel",):
        return deliver("painel", cid)
    if cmd in ("/critica",):
        return deliver("critica", cid)
    if cmd in ("/pdf", "/relatorio"):
        return deliver("pdf", cid)
    if cmd in ("/h1", "/grafico"):
        return deliver("h1", cid)
    if cmd in ("/estrategias", "/strat"):
        return deliver("strat", cid)
    if cmd in ("/heatmap",):
        return deliver("heatmap", cid)
    if cmd in ("/estado", "/arquivo"):
        return deliver("estado", cid)
    if cmd in ("/pacote", "/zip", "/tudo"):
        return deliver("pacote", cid)
    if cmd in ("/backup",):
        return deliver("backup", cid)
    if cmd == "/baixar":
        nome = arg.strip().lower()
        mapa = {"painel": "painel", "critica": "critica", "relatorio": "pdf", "estado": "estado"}
        if nome in mapa:
            return deliver(mapa[nome], cid)
        send_msg(cid, "Uso: /baixar painel|critica|relatorio|estado"); return True
    return False


def handle_local_callback(cid, cb_id, data):
    try:
        tg_api("answerCallbackQuery", {"callback_query_id": cb_id})
    except Exception:
        pass
    if not data.startswith("act:"):
        return False
    act = data[4:].strip().lower()
    if deliver(act, cid):
        return True
    if act == "hoje":
        send_msg(cid, AG.hoje(RAIZ) if AG else "agent.py ausente"); return True
    if act in ("versao",):
        send_msg(cid, AG.versao(RAIZ) if AG else "agent.py ausente"); return True
    if act in ("saude",):
        send_msg(cid, AG.saude(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if act in ("diag", "diagnostico"):
        send_msg(cid, AG.diagnostico(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if act in ("audit", "auditoria", "fontes"):
        send_msg(cid, AG.auditoria(RAIZ) if AG else "agent.py ausente"); return True
    if act in ("testes",):
        send_msg(cid, AG.testes(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if act in ("logs", "log"):
        send_msg(cid, AG.logs(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if act in ("historico", "history"):
        send_msg(cid, AG.historico(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if act in ("analisar", "analise"):
        send_msg(cid, AG.analisar(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if act == "integridade":
        send_msg(cid, AG.integridade(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if act == "comparar":
        diff = AG._sh(["git", "diff", "HEAD~1", "--stat"], RAIZ) if AG else "(agent ausente)"
        send_msg(cid, "COMPARAR HEAD~1..HEAD:\n" + diff + "\n\n" + (AG.saude(RAIZ)[:2000] if AG else "")); return True
    if act == "agenda":
        send_msg(cid, AG.listar_agenda(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if act in ("ajuda", "help"):
        send_msg(cid, AJUDA, MENU_KB); return True
    if act == "refresh":
        pull_now()
        send_msg(cid, "Dados atualizados localmente."); return True
    # Mutaveis: forward para nuvem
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
        print("TG_TOKEN ausente. Crie ~/.ptrio_tg.env.")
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
