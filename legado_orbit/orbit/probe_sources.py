#!/usr/bin/env python3
"""Sonda fontes candidatas de jogo do bicho (item 5 parcial do PENDENCIAS.md).
Uso: orbit/probe_sources.py

Nao coleta nem grava nada: HEAD/GET para checar alcance + robots.txt.
Reporta status HTTP, content-type, tamanho, is_html, robots_ok.
Para item 5 (fonte alcancavel pela nuvem), rodar via diagnostico-inicial.yml."""
import platform
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
from datetime import date

sys.dont_write_bytecode = True
UA = "PTRIO-pesquisa-pessoal/1.0 (sondagem; ~1 req a cada 2s)"

CANDIDATES = [
    ("PIXNOBICHO (controle, deve funcionar)", "https://www.pixnobicho.com",
     "/resultados/deu-no-poste/{br}"),
    ("RESULTADO_FACIL (controle, sabido bloqueado)", "https://www.resultadofacil.com.br",
     "/resultados-pt-rio-do-dia-{iso}"),
    ("JBPREMIADO (candidato)", "https://www.jbpremiado.com", "/"),
    ("DEUNOPOSTE (candidato)", "https://www.deunoposte.com", "/"),
    ("LOOKGOTEO (candidato)", "https://www.lookgoteo.com.br", "/"),
    ("JOGODOBICHO-RJ (candidato)", "https://www.jogodobicho.com.br", "/"),
]


def probe(name, base, path, ua):
    today = date.today()
    url = base + path.format(iso=today.isoformat(), br=today.strftime("%d-%m-%Y"))
    out = {"url": url, "robots_ok": None, "status": None,
           "content_type": None, "size": 0, "is_html": False, "error": None}
    try:
        rp = urllib.robotparser.RobotFileParser()
        req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": ua})
        with urllib.request.urlopen(req, timeout=15) as r:
            robots_body = r.read(200000).decode("utf-8", "replace")
            rp.parse(robots_body.splitlines())
        out["robots_ok"] = rp.can_fetch(ua, url)
    except urllib.error.HTTPError as e:
        out["robots_ok"] = e.code == 404
    except Exception as e:
        out["robots_ok"] = None
        out["error"] = f"robots: {type(e).__name__}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "text/html"})
        with urllib.request.urlopen(req, timeout=25) as r:
            out["status"] = r.status
            out["content_type"] = r.headers.get("Content-Type", "?")
            data = r.read(3000)
            out["size"] = len(data)
            out["is_html"] = b"<html" in data.lower() or b"<!doctype" in data[:200].lower()
    except urllib.error.HTTPError as e:
        out["status"] = e.code
    except Exception as e:
        out["error"] = (out["error"] or "") + f" get: {type(e).__name__}"
    return out


def probe_jogodobicho_results():
    """Busca links de resultados na homepage da JOGODOBICHO e sonda cada um."""
    base = "https://www.jogodobicho.com.br"
    try:
        req = urllib.request.Request(base + "/", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            html = r.read(500000).decode("utf-8", "replace")
    except Exception as e:
        print(f"  JOGODOBICHO homepage: erro {type(e).__name__}: {e}")
        return
    import re
    links = re.findall(r'href=["\']([^"\']*(?:resultado|pt.?rio|bicho|rio)[^"\']*)["\']', html, re.I)
    links = [l for l in links if l and not l.startswith(("#", "javascript", "mailto"))]
    seen, uniq = set(), []
    for l in links:
        if l not in seen:
            seen.add(l)
            uniq.append(l)
    uniq = uniq[:12]
    print(f"  JOGODOBICHO: {len(uniq)} links candidatos na homepage")
    for l in uniq:
        print(f"    {l}")
    for l in uniq[:6]:
        url = l if l.startswith("http") else base + (l if l.startswith("/") else "/" + l)
        print(f"  --- probe {url} ---")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=20) as r:
                data = r.read(5000)
            print(f"    status={r.status} size={len(data)} is_html={b'<html' in data.lower()}")
            if b"<html" in data.lower():
                low = data.lower()
                hits = [w for w in (b"pt-rio", b"pt rio", b"ptrio") if w in low]
                if hits:
                    print(f"    contem: {hits}")
        except urllib.error.HTTPError as e:
            print(f"    HTTP {e.code}")
        except Exception as e:
            print(f"    erro: {type(e).__name__}: {e}")
        import time
        time.sleep(1)


def main():
    print(f"Sondagem de fontes | UA={UA}")
    print(f"Ambiente: {platform.platform()}")
    print()
    for name, base, path in CANDIDATES:
        print(f"=== {name} ===")
        print(f"  base: {base}")
        try:
            r = probe(name, base, path, UA)
            for k in ("url", "robots_ok", "status", "content_type", "size", "is_html"):
                print(f"  {k}: {r[k]}")
            if r["error"]:
                print(f"  error: {r['error']}")
        except Exception as e:
            print(f"  ERRO: {type(e).__name__}: {e}")
        print()
        time.sleep(2)
    print("=== JOGODOBICHO results (extended probe) ===")
    probe_jogodobicho_results()
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
