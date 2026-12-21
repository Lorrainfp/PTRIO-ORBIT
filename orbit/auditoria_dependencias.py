#!/usr/bin/env python3
"""Mapa estatico de referencias do repositorio. Nunca remove nem move arquivos."""
import os
import subprocess
import sys
from pathlib import Path

ENTRYPOINTS = {
    "orbit/orbit.sh", "orbit/dashboard.py", "orbit/poller_local.py",
    "orbit/tg_comandos.py", "orbit/menu_telegram.py", "orbit/tg.py",
    "orbit/artefatos_telegram.py", "orbit/pdf_sistema.py",
    "orbit/integracao.py", "orbit/auditoria_dependencias.py",
    "orbit/agent.py", "orbit/tela.py", "orbit/plots.py",
    "orbit/telegram_termux.py", "orbit/exportar_catalogo_telegram.py",
}
EXTS = {".py", ".sh", ".yml", ".yaml", ".md", ".json", ".txt", ".toml", ".ini"}

def tracked(root):
    p = subprocess.run(["git", "ls-files"], cwd=root, text=True,
                       capture_output=True, timeout=30)
    if p.returncode:
        raise RuntimeError("git ls-files falhou: " + p.stderr[-500:])
    return [x for x in p.stdout.splitlines() if x]

def read_text(path):
    try:
        if path.stat().st_size > 1_000_000:
            return ""
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""

def audit(root):
    root = Path(root).resolve()
    files = tracked(root)
    corpus = []
    for rel in files:
        p = root / rel
        if p.is_file() and p.suffix.lower() in EXTS:
            corpus.append((rel, read_text(p)))
    joined = "\n".join(text for _, text in corpus)
    checked, candidates, referenced = [], [], []
    for rel in files:
        if not (rel.startswith("orbit/") or rel.startswith("runtime/")):
            continue
        p = root / rel
        if not p.is_file() or p.suffix != ".py":
            continue
        stem = p.stem
        module_ref = stem + "."
        path_ref = rel
        hits = []
        for other, body in corpus:
            if other == rel:
                continue
            if path_ref in body or stem in body:
                hits.append(other)
        checked.append(rel)
        if rel in ENTRYPOINTS or stem.startswith(("test_", "teste_")):
            referenced.append((rel, "entrada/teste preservado"))
        elif hits:
            referenced.append((rel, "referenciado em " + ", ".join(hits[:3])))
        else:
            candidates.append(rel)
    lines = [
        "MAPA ESTATICO DE DEPENDENCIAS — SOMENTE LEITURA",
        f"Arquivos Python orbit/runtime examinados: {len(checked)}",
        f"Com entrada, teste ou referencia textual: {len(referenced)}",
        f"Sem referencia textual localizada: {len(candidates)}",
        "",
        "CANDIDATOS PARA INVESTIGACAO MANUAL (NAO SAO DECLARADOS OBSOLETOS):",
    ]
    lines.extend("- " + x for x in candidates[:40])
    if not candidates:
        lines.append("- nenhum candidato encontrado por busca textual")
    lines += [
        "",
        "LIMITACAO: busca textual nao detecta todos os imports dinamicos, execucao por",
        "configuracao, comandos externos, uso local no Termux nem dependencias humanas.",
        "Nenhum arquivo foi removido, movido ou alterado.",
    ]
    return "\n".join(lines)

if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    print(audit(root))
