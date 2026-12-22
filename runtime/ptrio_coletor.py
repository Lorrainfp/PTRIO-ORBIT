"""PT-RIO coletor de HTML V1 - o UNICO programa que acessa a internet. So GET, sem JavaScript, sem login.
Educado por desenho: respeita robots.txt, 1 pedido a cada ~4 s, no maximo 40 por execucao, para se o site pedir.
Uso: ptrio_coletor.py PASTA_SAIDA [DIAS]   (so roda quando VOCE executa; nada agenda sozinho)"""
import hashlib, json, os, random, sys, time, urllib.error, urllib.request, urllib.robotparser
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from ptrio_parsers import data_pagina_ojogo
sys.dont_write_bytecode = True

UA = "PTRIO-pesquisa-pessoal/1.0 (uso individual; ~1 requisicao a cada 4 s)"
SITES = {
    "RESULTADO_FACIL": (os.environ.get("PTRIO_BASE_RF", "https://www.resultadofacil.com.br"), "/resultados-pt-rio-do-dia-{iso}"),
    "PIXNOBICHO": (os.environ.get("PTRIO_BASE_PIX", "https://www.pixnobicho.com"), "/resultados/deu-no-poste/{br}"),
    "OJOGODOBICHO": (os.environ.get("PTRIO_BASE_OJOGO", "https://www.ojogodobicho.com"), "/deu_no_poste.htm"),
}
MAX_REQ, MAX_BYTES = 40, 5 * 1024 * 1024
PAUSA = float(os.environ.get("PTRIO_PAUSA", "4"))

out_dir = Path(sys.argv[1])
days = max(1, min(int(sys.argv[2]) if len(sys.argv) > 2 else 3, 60))
out_dir.mkdir(parents=True, exist_ok=True)
log_path = out_dir / "COLETA_LOG.jsonl"


def log(rec):
    rec["ts"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def robots(base):
    rp = urllib.robotparser.RobotFileParser()
    try:
        req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            rp.parse(r.read(200000).decode("utf-8", "replace").splitlines())
    except urllib.error.HTTPError as e:
        if e.code != 404:
            return None
        rp.parse([])
    except Exception:
        return None
    return rp


today = date.today()
rps, st = {}, {"salvos": 0, "pulados": 0, "sem_pagina": 0, "bloqueados": 0, "erros": 0}
n_req = consec = 0
stop = False
for i in range(days):
    d = today - timedelta(days=i)
    for site, (base, pat) in SITES.items():
        if stop or n_req >= MAX_REQ:
            stop = True
            break
        # OJOGODOBICHO usa endpoint fixo (/deu_no_poste.htm), sem parâmetro
        # de data. A página atual é consultada uma vez, não simulada para dias passados.
        if site == "OJOGODOBICHO" and i > 0:
            continue
        folder = out_dir / site / d.isoformat()
        if site != "OJOGODOBICHO" and i >= 2 and folder.is_dir() and any(folder.glob("*.html")):
            st["pulados"] += 1
            continue
        if base not in rps:
            rps[base] = robots(base)
        url = base + pat.format(iso=d.isoformat(), br=d.strftime("%d-%m-%Y"))
        if rps[base] is None:
            log({"site": site, "data": d.isoformat(), "url": url, "resultado": "robots.txt indisponivel: pulado"})
            st["bloqueados"] += 1
            continue
        if not rps[base].can_fetch(UA, url):
            log({"site": site, "data": d.isoformat(), "url": url, "resultado": "bloqueado pelo robots.txt"})
            st["bloqueados"] += 1
            continue
        if n_req:
            time.sleep(PAUSA + random.uniform(0, 2) * (PAUSA > 0))
        n_req += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
            with urllib.request.urlopen(req, timeout=25) as r:
                data = r.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES or len(data) < 3000 or b"<html" not in data[:5000].lower() + b"<html" * (b"<!doctype" in data[:200].lower()):
                raise ValueError(f"conteudo suspeito ({len(data)} bytes)")
            consec = 0
            data_registro = d.isoformat()
            if site == "OJOGODOBICHO":
                # A data oficial vem do caption do próprio HTML, nunca da data pedida.
                data_pagina = data_pagina_ojogo(data.decode("utf-8", "replace")).date()
                if data_pagina > today:
                    raise ValueError("caption do OJOGODOBICHO aponta data futura")
                data_registro = data_pagina.isoformat()
                folder = out_dir / site / data_registro
            digest = hashlib.sha256(data).hexdigest()
            folder.mkdir(parents=True, exist_ok=True)
            if any(hashlib.sha256(p.read_bytes()).hexdigest() == digest for p in folder.glob("*.html")):
                log({"site": site, "data": data_registro, "data_solicitada": d.isoformat(),
                     "url": url, "resultado": "duplicado_hash_ja_arquivado", "sha256": digest})
                st["pulados"] += 1
                continue
            path = folder / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + ".html")
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.chmod(path, 0o400)
            log({"site": site, "data": data_registro, "data_solicitada": d.isoformat(),
                 "url": url, "resultado": "salvo", "bytes": len(data),
                 "sha256": digest, "arquivo": str(path)})
            st["salvos"] += 1
        except urllib.error.HTTPError as e:
            log({"site": site, "data": d.isoformat(), "url": url, "resultado": f"HTTP {e.code}"})
            if e.code == 404:
                st["sem_pagina"] += 1
            elif e.code in (403, 429, 503):
                print(f"O site {site} respondeu HTTP {e.code}: encerrando para nao insistir.")
                stop = True
            else:
                st["erros"] += 1
        except Exception as e:
            consec += 1
            st["erros"] += 1
            log({"site": site, "data": d.isoformat(), "url": url, "resultado": f"erro: {type(e).__name__}: {str(e)[:80]}"})
            if consec >= 3:
                print("3 falhas seguidas: encerrando.")
                stop = True
print(f"coleta: {st} | pedidos: {n_req} | pasta: {out_dir} | log: {log_path.name}")
