#!/usr/bin/env python3
"""Diagnostico integrado e somente leitura do PT-RIO ORBIT."""
import os
import subprocess
import sys
import sqlite3
from pathlib import Path

def run(root, args, timeout=30):
    try:
        p = subprocess.run(args, cwd=root, text=True, capture_output=True, timeout=timeout)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as exc:
        return 1, f"{type(exc).__name__}: {exc}"

def diagnostico(root):
    root = Path(root).resolve()
    checks = []
    def add(name, ok, detail):
        checks.append((name, bool(ok), str(detail).strip().replace("\n", " ")[:220]))
    code, out = run(root, ["git", "rev-parse", "--short", "HEAD"])
    add("Git/versao", code == 0, out.strip() or "sem commit local")
    for rel in ("data/store/data.db", "data/lab/lab.db"):
        p = root / rel
        if not p.is_file():
            add(rel, False, "ausente")
            continue
        try:
            con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
            result = con.execute("PRAGMA integrity_check").fetchone()[0]
            con.close()
            add(rel, result == "ok", "integrity_check=" + str(result))
        except Exception as exc:
            add(rel, False, type(exc).__name__ + ": " + str(exc))
    sums = root / "runtime/SHA256SUMS"
    if sums.is_file():
        code, out = run(root / "runtime", ["sha256sum", "-c", "SHA256SUMS"])
        add("Runtime/SHA256SUMS", code == 0, "hashes conferem" if code == 0 else out[-200:])
    else:
        add("Runtime/SHA256SUMS", False, "arquivo ausente")
    panel = root / "site/index.html"
    if panel.is_file():
        html = panel.read_text(encoding="utf-8", errors="replace").lower()
        ok = 'name="ptrio-panel-engine" content="painel_inst"' in html
        add("Painel oficial", ok, "renderer painel_inst identificado" if ok else "ausente, antigo ou desatualizado")
    else:
        add("Painel oficial", False, "site/index.html ausente")
    manifest = root / "site/manifesto_artefatos.json"
    if manifest.is_file():
        code, out = run(root, [sys.executable, str(root / "orbit/artefatos_documentos.py"), str(root), "check"], timeout=120)
        add("Manifesto/artefatos", code == 0, out[-200:])
    else:
        add("Manifesto/artefatos", False, "ainda nao gerado; use o gerador de documentos")
    for rel in ("orbit/dashboard.py", "orbit/painel_inst.py", "orbit/painel2.py",
                "orbit/artefatos_documentos.py", "orbit/pdf_sistema.py",
                "orbit/auditoria_dependencias.py",
                "orbit/mapa_engenharia.py",
                "orbit/auditoria_quarentena.py",
                "docs/ENGENHARIA_RASTREABILIDADE.md",
                "docs/ARQUITETURA_INTEGRADA.md"):
        add("Arquivo " + rel, (root / rel).is_file(), "presente" if (root / rel).is_file() else "ausente")
    code, refs = run(root, [sys.executable, str(root / "orbit/auditoria_dependencias.py"), str(root)], timeout=60)
    if code == 0:
        checks.append(("Mapa de dependencias", True, "busca estatica concluida; candidatos nao sao removidos"))
    else:
        checks.append(("Mapa de dependencias", False, refs[-200:]))
    ok = sum(1 for _, passed, _ in checks if passed)
    lines = [
        "PT-RIO ORBIT — DIAGNOSTICO INTEGRADO (somente leitura)",
        f"Resultado: {ok}/{len(checks)} verificacoes aprovadas",
        "",
    ]
    for name, passed, detail in checks:
        lines.append(("OK  " if passed else "FALHA ") + name + " — " + detail)
    lines += ["", "Nenhum banco, resultado historico ou previsao foi alterado."]
    return "\n".join(lines)

if __name__ == "__main__":
    raiz = sys.argv[1] if len(sys.argv) > 1 else "."
    print(diagnostico(raiz))
