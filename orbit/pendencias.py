#!/usr/bin/env python3
"""Append-only para PENDENCIAS.md. Nunca apaga texto de pendencia.
Uso:
  orbit/pendencias.py listar
  orbit/pendencias.py anotar <n> --texto "..." [--tag TAG] [--estado INVESTIGADA]
  orbit/pendencias.py nova --texto "..." [--numero N]
"""
import re, sys, argparse, datetime
from pathlib import Path

ARQ = Path("PENDENCIAS.md")

def agora():
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("America/Sao_Paulo")).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

def ler():
    if not ARQ.exists():
        sys.exit("PENDENCIAS.md nao encontrado")
    return ARQ.read_text(encoding="utf-8").splitlines()

def gravar(linhas):
    ARQ.write_text("\n".join(linhas).rstrip("\n") + "\n", encoding="utf-8")

def achar(n):
    linhas = ler()
    for i, l in enumerate(linhas):
        m = re.match(r"^(\d+)\.\s", l)
        if m and int(m.group(1)) == n:
            return linhas, i
    return linhas, None

def fim_bloco(linhas, i):
    j = i + 1
    while j < len(linhas):
        l = linhas[j]
        if re.match(r"^\d+\.\s", l) or l.startswith("#"):
            break
        j += 1
    k = j
    while k > i + 1 and linhas[k - 1].strip() == "":
        k -= 1
    return k

def cmd_anotar(args):
    linhas, i = achar(args.n)
    if i is None:
        sys.exit("item %d nao encontrado" % args.n)
    tag = args.tag or ("anot-%d-%s" % (args.n, agora().replace(" ", "_").replace(":", "")))
    marca = "[tag=%s]" % tag
    if any(marca in l for l in linhas):
        print("skip: tag ja existe:", tag)
        return
    prefixo = "   - [%s] %s" % (agora(), marca)
    if args.estado:
        linha = "%s ESTADO: %s -- %s" % (prefixo, args.estado, args.texto)
    else:
        linha = "%s %s" % (prefixo, args.texto)
    partes = linha.split("\n")
    out = [partes[0]] + ["     " + p for p in partes[1:]]
    j = fim_bloco(linhas, i)
    linhas[j:j] = out
    gravar(linhas)
    print("ok: item %d anotado (%s)" % (args.n, tag))

def cmd_nova(args):
    linhas = ler()
    nums = [int(m.group(1)) for l in linhas for m in [re.match(r"^(\d+)\.\s", l)] if m]
    n = args.numero if args.numero else (max(nums) + 1 if nums else 1)
    texto = args.texto.strip()
    for l in linhas:
        m = re.match(r"^(\d+)\.\s+(.*)$", l)
        if m and int(m.group(1)) == n and m.group(2).strip() == texto:
            print("skip: item %d ja existe com mesmo texto" % n)
            return
    if n in nums:
        sys.exit("numero %d ja existe" % n)
    if linhas and linhas[-1].strip() != "":
        linhas.append("")
    linhas.append("%d. %s" % (n, texto))
    gravar(linhas)
    print("ok: item %d criado" % n)

def estado_item(linhas, i):
    """Distingue investigação, correção, pendência e resolução."""
    j = fim_bloco(linhas, i)
    estado = "ABERTA"
    for linha in linhas[i + 1:j]:
        if "RESOLUCAO_PENDENTE:" in linha or "RESOLUÇÃO PENDENTE:" in linha:
            estado = "PENDENTE"
        m = re.search(r"ESTADO:\s*([A-Z_]+)", linha)
        if not m:
            continue
        valor = m.group(1)
        if valor == "RESOLVIDA":
            estado = "RESOLVIDA"
        elif valor in ("CORRIGIDA", "TESTADA"):
            estado = valor + " · VALIDAR"
        elif valor in ("INVESTIGADA", "ANALISADA"):
            estado = "EM ANÁLISE"
        elif valor in ("ABERTA", "PENDENTE", "BLOQUEADA"):
            estado = valor
        else:
            estado = valor
    return estado


def cmd_listar(args):
    linhas = ler()
    for i, l in enumerate(linhas):
        m = re.match(r"^(\d+)\.\s+(.*)$", l)
        if m:
            n = int(m.group(1))
            texto = m.group(2)
            print("%d [%s] %s" % (n, estado_item(linhas, i), texto[:90]))

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("listar"); a.set_defaults(func=cmd_listar)
    a = sub.add_parser("anotar"); a.add_argument("n", type=int); a.add_argument("--texto", required=True); a.add_argument("--tag"); a.add_argument("--estado"); a.set_defaults(func=cmd_anotar)
    a = sub.add_parser("nova"); a.add_argument("--texto", required=True); a.add_argument("--numero", type=int); a.set_defaults(func=cmd_nova)
    args = ap.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
