#!/usr/bin/env python3
"""Sonda direta em ojogodobicho.com (dominio real das paginas de resultado).
Uso: python3 orbit/probe_ojogo.py
Le robots.txt + paginas candidatas; imprime status, tamanho e um trecho do <body>."""
import re, sys, urllib.request, urllib.error, urllib.robotparser

sys.dont_write_bytecode = True
UA = "PTRIO-pesquisa-pessoal/1.0 (sondagem)"
BASE = "https://www.ojogodobicho.com"

PAGES = [
    "/",
    "/deu_no_poste.htm",
    "/look/deu-no-poste.htm",
    "/resultados.htm",
    "/resultadosanteriores.htm",
]


def get(url, cap=6000):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
    with urllib.request.urlopen(req, timeout=25) as r:
        data = r.read(cap)
        return r.status, r.headers.get("Content-Type", "?"), data


def main():
    print(f"Probe ojogodobicho | UA={UA}")
    try:
        rp = urllib.robotparser.RobotFileParser()
        req = urllib.request.Request(BASE + "/robots.txt", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            rb = r.read(200000).decode("utf-8", "replace")
        print("robots.txt (primeiros 500 chars):")
        print(rb[:500])
        rp.parse(rb.splitlines())
        for p in PAGES:
            print(f"  can_fetch({p}): {rp.can_fetch(UA, BASE + p)}")
    except urllib.error.HTTPError as e:
        print(f"robots.txt: HTTP {e.code}")
    except Exception as e:
        print(f"robots.txt: {type(e).__name__}: {e}")

    for p in PAGES:
        url = BASE + p
        print()
        print(f"=== {url} ===")
        try:
            st, ct, data = get(url)
            print(f"  status={st} ct={ct} size={len(data)} is_html={b'<html' in data.lower()}")
            txt = data.decode("utf-8", "replace")
            low = txt.lower()
            for m in re.finditer(r'(?i)(pt[\s_-]?rio|deu no poste|rio de janeiro)', txt):
                s = max(0, m.start() - 80); e = min(len(txt), m.end() + 200)
                print(f"  HIT: ...{txt[s:e]!r}...")
                break
            body_idx = low.find("<body")
            if body_idx > 0:
                print(f"  --- body snippet ---")
                print("  " + txt[body_idx:body_idx + 1200].replace("\n", "\n  "))
        except urllib.error.HTTPError as e:
            print(f"  HTTP {e.code}")
        except Exception as e:
            print(f"  erro: {type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
