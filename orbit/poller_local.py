#!/usr/bin/env python3
"""
orbit/poller_local.py - poller local no Termux (0038).
- Entrega direta no Telegram via curl (preferido) + urllib (fallback) com retries.
- Se falhar local, encaminha para a nuvem para garantir entrega.
"""
import os
import sys
import json
import time
import hashlib
import shutil
import zipfile
import subprocess
import threading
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

from catalogo_comandos import ajuda_texto, inline_keyboard

MENU_KB = inline_keyboard()
AJUDA = ajuda_texto()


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
    last = None
    for tent in range(3):
        try:
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            last = e
            print(f"tg_api {method} tent {tent+1} erro:", repr(e), flush=True)
            time.sleep(2 * (tent + 1))
    raise last


def send_msg(cid, text, kb=None):
    payload = {"chat_id": cid, "text": str(text)[:4000]}
    if kb:
        payload["reply_markup"] = kb
    try:
        return tg_api("sendMessage", payload)
    except Exception as e:
        print("send_msg erro:", repr(e), flush=True)
        return None


def _curl_send(cid, file_path, caption, kind):
    curl = shutil.which("curl")
    if not curl:
        return None
    field = "document" if kind == "document" else "photo"
    api_method = "sendDocument" if kind == "document" else "sendPhoto"
    cmd = [
        curl, "-sS",
        "--retry", "3", "--retry-delay", "2", "--retry-all-errors",
        "--connect-timeout", "20", "--max-time", "120",
        "-F", f"chat_id={cid}",
        "-F", f"{field}=@{file_path}",
    ]
    if caption:
        cmd += ["-F", f"caption={caption[:900]}"]
    cmd.append(f"https://api.telegram.org/bot{TOKEN}/{api_method}")
    try:
        out = subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT, timeout=140)
        print(f"curl {api_method} resp:", out[:300], flush=True)
        try:
            data = json.loads(out)
            return bool(data.get("ok"))
        except Exception:
            return False
    except Exception as e:
        print(f"curl {api_method} erro:", type(e).__name__, flush=True)
        return None


def _urllib_send(cid, file_path, caption, kind):
    import uuid
    field = "document" if kind == "document" else "photo"
    api_method = "sendDocument" if kind == "document" else "sendPhoto"
    last = None
    for tent in range(3):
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
            ctype = "application/pdf" if file_path.lower().endswith(".pdf") else (
                "image/png" if file_path.lower().endswith(".png") else "application/octet-stream"
            )
            corpo += (f'--{boundary}\r\n'
                      f'Content-Disposition: form-data; name="{field}"; filename="{nome}"\r\n'
                      f'Content-Type: {ctype}\r\n\r\n').encode("utf-8")
            with open(file_path, "rb") as fh:
                corpo += fh.read()
            corpo += f"\r\n--{boundary}--\r\n".encode("utf-8")
            req = urllib.request.Request(
                f"https://api.telegram.org/bot{TOKEN}/{api_method}",
                data=corpo,
                headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            )
            with urllib.request.urlopen(req, timeout=90) as r:
                data = json.loads(r.read().decode("utf-8"))
                return bool(data.get("ok"))
        except Exception as e:
            last = e
            print(f"urllib {api_method} tent {tent+1} erro:", repr(e), flush=True)
            time.sleep(2 * (tent + 1))
    print(f"urllib {api_method} falhou definitivamente:", repr(last), flush=True)
    return False


def send_file(cid, file_path, caption, kind="document"):
    if not os.path.isfile(file_path) or os.path.getsize(file_path) == 0:
        send_msg(cid, f"Arquivo ausente ou vazio: {os.path.basename(file_path)}")
        return False
    res = _curl_send(cid, file_path, caption, kind)
    if res is True:
        return True
    res2 = _urllib_send(cid, file_path, caption, kind)
    return bool(res2)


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
    """Sincroniza o código antes de gerar artefatos; nunca oculta falha."""
    try:
        r = subprocess.run(
            ["git", "pull", "--rebase", "--autostash", "-q"],
            cwd=RAIZ, capture_output=True, text=True, timeout=45,
        )
        if r.returncode != 0:
            detalhe = (r.stderr or r.stdout or "git pull retornou erro").strip()
            print("git pull falhou; geracao local bloqueada:", detalhe[-700:], flush=True)
            return False
        return True
    except Exception as e:
        print("git pull excecao; geracao local bloqueada:", repr(e), flush=True)
        return False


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
        branch = subprocess.run(
            ["git", "branch", "--show-current"], cwd=RAIZ,
            capture_output=True, text=True, timeout=10,
        )
        ref = branch.stdout.strip()
        if branch.returncode != 0 or not ref:
            raise RuntimeError("nao foi possivel identificar a branch do codigo local")
        r = subprocess.run(
            ["gh", "workflow", "run", "orbit.yml", "-f", "modo=telegram",
             "-f", f"tg_cmd={raw}", "--ref", ref],
            cwd=RAIZ, capture_output=True, text=True, timeout=40,
        )
        if r.returncode == 0:
            send_msg(cid, f"Comando enviado ao GitHub Actions.\nBranch: {ref}\nCommit local: "
                           + subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ,
                                            capture_output=True, text=True, timeout=10).stdout.strip()
                           + f"\nComando: {raw[:100]}")
        else:
            send_msg(cid, f"Falha ao acionar nuvem ({ref}): {(r.stderr or r.stdout).strip()[:300]}")
    except Exception as e:
        send_msg(cid, f"Erro ao acionar nuvem: {type(e).__name__}: {e}")


def maybe_pull():
    global LAST_PULL
    if time.time() - LAST_PULL < 300:
        return
    LAST_PULL = time.time()
    pull_now()


def _site_dir():
    os.makedirs(OUT_DIR, exist_ok=True)
    return OUT_DIR


def _run_gen(cmd, dst):
    if os.path.isfile(dst):
        try:
            os.remove(dst)
        except Exception:
            pass
    try:
        r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            print("gen erro:", cmd, "rc=", r.returncode,
                  (r.stderr or r.stdout)[-700:], flush=True)
            return None
        if r.stderr.strip():
            print("gen stderr:", r.stderr[-300:], flush=True)
    except Exception as e:
        print("gen exc:", cmd, repr(e), flush=True)
        return None
    if os.path.isfile(dst) and os.path.getsize(dst) > 0:
        return dst
    print("gen erro: arquivo ausente ou vazio:", dst, flush=True)
    return None


def gen_painel():
    # Evita enviar um HTML antigo quando o checkout nao conseguiu atualizar.
    if not pull_now():
        return None
    out = _site_dir()
    dst = os.path.join(out, "index.html")
    painel = _run_gen(
        [sys.executable, os.path.join(RAIZ, "orbit/dashboard.py"), RAIZ, out], dst
    )
    if not painel:
        return None
    try:
        with open(painel, "r", encoding="utf-8") as f:
            html = f.read()
        obrigatorios = (
            'name="ptrio-panel-engine" content="painel_inst"',
            'id="modulos-integrados"',
        )
        faltantes = [x for x in obrigatorios if x not in html]
        if "<html" not in html.lower() or faltantes:
            print("painel rejeitado: HTML legado/incompleto; marcadores ausentes:",
                  ", ".join(faltantes or ["<html"]), flush=True)
            return None
        digest = hashlib.sha256(open(painel, "rb").read()).hexdigest()
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ,
            capture_output=True, text=True, timeout=10,
        )
        print(
            f"painel validado: engine=painel_inst commit={commit.stdout.strip() or 'indisponivel'} "
            f"bytes={os.path.getsize(painel)} sha256={digest}",
            flush=True,
        )
    except Exception as e:
        print("painel rejeitado durante validacao:", repr(e), flush=True)
        return None
    gen_plots(pull=False)
    return painel


def gen_critica():
    pull_now()
    out = _site_dir()
    tmp = os.path.join(RAIZ, "site/critica.html")
    _run_gen([sys.executable, os.path.join(RAIZ, "orbit/revisao.py"), RAIZ, "critica"], tmp)
    if not os.path.isfile(tmp):
        alt = os.path.join(RAIZ, "critica.html")
        tmp = alt if os.path.isfile(alt) else None
    if not tmp:
        return None
    dst = os.path.join(out, "critica.html")
    shutil.copy2(tmp, dst)
    return dst


def gen_pdf():
    pull_now()
    out = _site_dir()
    dst = os.path.join(out, "relatorio.pdf")
    return _run_gen([sys.executable, os.path.join(RAIZ, "orbit/relatorio.py"), RAIZ, dst], dst)


def gen_plots(pull=True):
    if pull:
        pull_now()
    out = _site_dir()
    pdir = os.path.join(out, "plots")
    os.makedirs(pdir, exist_ok=True)
    for f in ("h1.png", "strategies.png", "heatmap.png", "draws.png"):
        fp = os.path.join(pdir, f)
        if os.path.isfile(fp):
            try:
                os.remove(fp)
            except Exception:
                pass
    try:
        r = subprocess.run([sys.executable, os.path.join(RAIZ, "orbit/plots.py"), RAIZ, pdir],
                           cwd=RAIZ, capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            print("plots rc=", r.returncode, r.stderr[-400:], flush=True)
    except Exception as e:
        print("plots exc:", repr(e), flush=True)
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


def _deliver_documentos_sync(cid):
    cmd = [sys.executable, os.path.join(RAIZ, "orbit/artefatos_telegram.py"), RAIZ, "build"]
    try:
        r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            send_msg(cid, "Falha ao gerar/validar documentos.\n" + (r.stderr or r.stdout)[-2500:])
            return True
        send_msg(cid, "GERACAO E VALIDACAO CONCLUIDAS. Todos os artefatos foram regenerados e validados; o ZIP contem HTML, JSON, resumos, PDFs, PNGs e documentos de referencia.")
        enviados = 0
        # Entrega curta: o ZIP contem todos os HTMLs, JSONs, PDFs, PNGs,
        # documentos de governanca e manifestos. O PDF consolidado incorpora
        # o texto do painel, critica e auditoria forense.
        documentos = [
            ("site/ptrio_documentos.zip", "Pacote integral — HTMLs, PDFs, PNGs, JSON, governanca e hashes"),
            ("site/ptrio_sistema.pdf", "PDF consolidado — sistema + painel + critica + forense"),
            ("site/index.html", "Painel HTML oficial (painel_inst)"),
        ]
        for rel, legenda in documentos:
            if send_file(cid, os.path.join(RAIZ, rel), legenda, "document"):
                enviados += 1
            else:
                send_msg(cid, "Falha no envio de " + rel + ". O arquivo validado permanece no Termux e no ZIP.")
        send_msg(cid, f"Entrega Telegram: {enviados}/{len(documentos)} arquivos principais. O ZIP contem os quatro PNGs e todos os demais artefatos.")
    except Exception as e:
        send_msg(cid, f"Erro em /documentos: {type(e).__name__}: {e}")
    return True


_DOC_BUILD_LOCK = threading.Lock()

def deliver_documentos(cid):
    """Confirma imediatamente e gera o pacote fora do loop de recebimento."""
    if _DOC_BUILD_LOCK.locked():
        send_msg(cid, "Ja existe uma geracao de documentos em andamento. Aguarde a entrega atual.")
        return True
    send_msg(cid, "Pedido recebido. Estou gerando e validando o pacote integrado; voce pode continuar usando os comandos de consulta.")
    def worker():
        if not _DOC_BUILD_LOCK.acquire(blocking=False):
            send_msg(cid, "Outra geracao iniciou primeiro; este pedido foi colocado em espera? Reenvie /documentos ao terminar.")
            return
        try:
            _deliver_documentos_sync(cid)
        finally:
            _DOC_BUILD_LOCK.release()
    threading.Thread(target=worker, name="ptrio-documentos", daemon=True).start()
    return True


def verificar_documentos(cid):
    cmd = [sys.executable, os.path.join(RAIZ, "orbit/artefatos_telegram.py"), RAIZ, "check"]
    try:
        r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, timeout=120)
        saida = (r.stdout or "") + (r.stderr or "")
        send_msg(cid, ("VERIFICACAO OK\n" if r.returncode == 0 else "VERIFICACAO REPROVADA\n") + saida[-3500:])
    except Exception as e:
        send_msg(cid, f"Erro em /verificar: {type(e).__name__}: {e}")
    return True


def deliver(kind, cid):
    kind = (kind or "").lower()
    if kind in ("documentos", "docs"):
        return deliver_documentos(cid)
    if kind == "sistema":
        return enviar_sistema(cid)
    if kind in ("verificar", "check"):
        return verificar_documentos(cid)
    if kind in ("painel", "html"):
        p = gen_painel()
        if p:
            digest = hashlib.sha256(open(p, "rb").read()).hexdigest()
            legenda = f"PT-RIO — Painel oficial atualizado (HTML) | painel_inst | SHA256 {digest[:16]}"
            if send_file(cid, p, legenda, "document"):
                return True
        send_msg(cid, "A geracao local do painel nao passou na validacao. Encaminhando o pedido para a rotina oficial na nuvem.")
        forward_cloud(cid, "act:painel")
        return True
    if kind == "forense":
        out = _site_dir()
        p = _run_gen([sys.executable, os.path.join(RAIZ, "orbit/forense.py"), RAIZ, out],
                     os.path.join(out, "forense.html"))
        if p and send_file(cid, p, "PT-RIO auditoria forense (HTML)", "document"):
            return True
        send_msg(cid, "Falha ao gerar a auditoria forense. Verifique os logs do Termux.")
        return True
    if kind == "critica":
        p = gen_critica()
        if p and send_file(cid, p, "PT-RIO critica (HTML)", "document"):
            return True
        forward_cloud(cid, "act:critica"); return True
    if kind in ("pdf", "relatorio"):
        p = gen_pdf()
        if p and send_file(cid, p, "PT-RIO relatorio completo (PDF)", "document"):
            return True
        forward_cloud(cid, "act:pdf"); return True
    if kind in ("h1", "grafico"):
        pdir = gen_plots()
        p = os.path.join(pdir, "h1.png")
        if os.path.isfile(p) and send_file(cid, p, "H1 - progresso", "photo"):
            return True
        forward_cloud(cid, "act:h1"); return True
    if kind in ("strat", "estrategias"):
        pdir = gen_plots()
        p = os.path.join(pdir, "strategies.png")
        if os.path.isfile(p) and send_file(cid, p, "Estrategias ao vivo x acaso", "photo"):
            return True
        forward_cloud(cid, "act:strat"); return True
    if kind == "heatmap":
        pdir = gen_plots()
        p = os.path.join(pdir, "heatmap.png")
        if os.path.isfile(p) and send_file(cid, p, "Cobertura hora x dia", "photo"):
            return True
        forward_cloud(cid, "act:heatmap"); return True
    if kind == "estado":
        p = os.path.join(RAIZ, "ESTADO.md")
        if os.path.isfile(p) and send_file(cid, p, "PT-RIO estado", "document"):
            return True
        forward_cloud(cid, "act:estado"); return True
    if kind == "pacote":
        gen_painel(); gen_critica(); gen_pdf(); gen_plots()
        zp = pack_zip()
        if send_file(cid, zp, "PT-RIO pacote completo", "document"):
            return True
        forward_cloud(cid, "act:pacote"); return True
    if kind == "backup":
        zp = pack_zip()
        if send_file(cid, zp, "PT-RIO backup rapido", "document"):
            return True
        forward_cloud(cid, "act:backup"); return True
    return False


def enviar_sistema(cid):
    pull_now()
    dst = os.path.join(_site_dir(), time.strftime("ptrio_sistema_%Y%m%d_%H%M.pdf"))
    p = _run_gen([sys.executable, os.path.join(RAIZ, "orbit/pdf_sistema.py"), dst], dst)
    if not (p and send_file(cid, p, "PT-RIO sistema atual", "document")):
        send_msg(cid, "Nao consegui enviar o PDF. No Termux, rode: sistema")
    return True


def handle_local_text(cid, txt):
    global STOP_RUNNING
    s = (txt or "").strip()
    if not s or not s.startswith("/"):
        return True
    parts = s.split(maxsplit=1)
    cmd = parts[0].split("@")[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if cmd in ("/documentos", "/docs"):
        return deliver_documentos(cid)
    if cmd in ("/verificar", "/check"):
        return verificar_documentos(cid)
    if cmd in ("/orbit", "/menu", "/start", "/ajuda", "/help"):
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
    if cmd == "/integracao":
        r = subprocess.run([sys.executable, os.path.join(RAIZ, "orbit/integracao.py"), RAIZ], cwd=RAIZ, capture_output=True, text=True, timeout=150)
        send_msg(cid, (r.stdout or r.stderr or "Sem retorno")[-3800:]); return True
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
    if cmd in ("/forense", "/auditoria-html"):
        return deliver("forense", cid)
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
    if cmd == "/sistema":
        return enviar_sistema(cid)
    if cmd == "/baixar":
        nome = arg.strip().lower()
        mapa = {
            "painel": "painel", "critica": "critica", "forense": "forense",
            "relatorio": "pdf", "sistema": "sistema", "estado": "estado",
            "documentos": "documentos", "h1": "h1", "grafico": "h1",
            "estrategias": "strat", "heatmap": "heatmap", "pacote": "pacote",
        }
        if nome in mapa:
            return deliver(mapa[nome], cid)
        send_msg(cid, "Uso: /baixar painel|critica|forense|relatorio|sistema|estado|documentos|h1|estrategias|heatmap|pacote"); return True
    return False


def handle_local_callback(cid, cb_id, data):
    try:
        tg_api("answerCallbackQuery", {"callback_query_id": cb_id})
    except Exception:
        pass
    data = (data or "").strip()
    if data.startswith("dl:"):
        arquivo = data[3:].strip().lower()
        if arquivo in ("painel", "html"):
            return deliver("painel", cid)
        if arquivo in ("critica", "forense", "sistema", "estado", "relatorio_pdf"):
            mapa = {"relatorio_pdf": "pdf"}
            return deliver(mapa.get(arquivo, arquivo), cid)
        forward_cloud(cid, data)
        return True
    if not data.startswith("act:"):
        return False
    act = data[4:].strip().lower()
    if act.startswith("cat:"):
        categoria = act.split(":", 1)[1].strip().lower()
        try:
            from catalogo_comandos import MENUS, inline_keyboard
            titulo = MENUS.get(categoria, {"titulo": "ARQUIVOS AUTORIZADOS" if categoria == "arquivos" else "CENTRAL"})["titulo"]
            send_msg(cid, "PT-RIO ORBIT — " + titulo, inline_keyboard(categoria))
        except Exception as e:
            send_msg(cid, f"Falha ao abrir a categoria {categoria}: {type(e).__name__}")
            print("menu local erro:", repr(e), flush=True)
        return True
    if act == "menu":
        from catalogo_comandos import inline_keyboard
        send_msg(cid, "PT-RIO ORBIT — central única. Escolha uma categoria:", inline_keyboard())
        return True
    if act in ("baixar_menu", "agendar", "cancelar", "owner", "corrigir", "atualizar", "deploy"):
        forward_cloud(cid, data)
        return True
    if act in ("documentos", "docs", "verificar", "check"):
        return deliver(act, cid)
    if act in ("h1", "grafico", "strat", "estrategias", "heatmap", "pdf", "relatorio",
               "critica", "painel", "html", "estado", "pacote", "backup", "forense"):
        return deliver(act, cid)
    if act == "sistema":
        return enviar_sistema(cid)
    if act == "status":
        p = os.path.join(RAIZ, "ESTADO.md")
        body = open(p, "r", encoding="utf-8", errors="replace").read()[:3500] if os.path.isfile(p) else "ESTADO.md ausente"
        send_msg(cid, "ESTADO.md:\\n" + body); return True
    if act == "hoje":
        send_msg(cid, AG.hoje(RAIZ) if AG else "agent.py ausente"); return True
    if act == "versao":
        send_msg(cid, AG.versao(RAIZ) if AG else "agent.py ausente"); return True
    if act == "saude":
        send_msg(cid, AG.saude(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if act == "integracao":
        r = subprocess.run([sys.executable, os.path.join(RAIZ, "orbit/integracao.py"), RAIZ], cwd=RAIZ, capture_output=True, text=True, timeout=150)
        send_msg(cid, (r.stdout or r.stderr or "Sem retorno")[-3800:]); return True
    if act in ("diag", "diagnostico"):
        send_msg(cid, AG.diagnostico(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if act in ("audit", "auditoria", "fontes"):
        send_msg(cid, AG.auditoria(RAIZ) if AG else "agent.py ausente"); return True
    if act == "testes":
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
        send_msg(cid, "COMPARAR HEAD~1..HEAD:\n" + diff); return True
    if act == "agenda":
        send_msg(cid, AG.listar_agenda(RAIZ)[:4000] if AG else "agent.py ausente"); return True
    if act in ("ajuda", "help"):
        send_msg(cid, AJUDA, MENU_KB); return True
    if act == "refresh":
        ok = pull_now()
        send_msg(cid, "Código sincronizado. Os dados não foram coletados neste comando; o painel será regenerado após a próxima rotina de coleta." if ok else "Falha ao sincronizar o código. Nenhuma coleta ou atualização de dados foi executada."); return True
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
        except Exception as e:
            print("getUpdates falhou:", repr(e), flush=True)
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
