#!/usr/bin/env python3
"""Gera e valida documentos individuais para Telegram, Termux e painel.

Nenhum ZIP e criado ou enviado. PDF, HTML, JSON, TXT, Markdown e PNG
permanecem arquivos separados. Os bancos historicos sao somente leitura.
"""
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from catalogo_comandos import ARQUIVO_PATHS, ARQUIVO_TIPOS, ENTREGAS_INDIVIDUAIS

REQUIRED = [
    "site/index.html", "site/critica.html", "site/forense.html",
    "site/forense.json", "site/forense_resumo.txt",
    "site/relatorio.pdf", "site/ptrio_sistema.pdf",
    "site/plots/h1.png", "site/plots/strategies.png",
    "site/plots/heatmap.png", "site/plots/draws.png",
]
SOURCES = [
    "orbit/revisao.py", "orbit/forense.py", "orbit/dashboard.py",
    "orbit/painel_inst.py", "orbit/painel2.py", "orbit/tela.py",
    "orbit/plots.py", "orbit/relatorio.py", "orbit/pdf_sistema.py",
    "orbit/artefatos_telegram.py", "orbit/exportar_catalogo_telegram.py", "orbit/poller_local.py",
    "orbit/tg_comandos.py", "orbit/tg.py", "orbit/menu_telegram.py",
    "orbit/catalogo_comandos.py", "orbit/telegram_termux.py",
    "orbit/teste_telegram_routing.py", "orbit/test_telegram_catalog.py",
    "orbit/test_integracao_sistema.py", "orbit/pacote_0048.py", "orbit/test_pacote_0048.py",
    "orbit/painel_estudo.py", "orbit/agent.py",
    "orbit/integracao.py", "orbit/auditoria_dependencias.py",
    "orbit/test_dashboard_pairs.py", "orbit/test_painel_estudo.py",
    "orbit/painel_tema.py", "orbit/orbit.sh",
    "docs/ARQUITETURA_INTEGRADA.md", "docs/CATALOGO_TELEGRAM.md", "docs/INVENTARIO_ESTRUTURA.md",
    "runtime/ptrio_ciclo.py", "runtime/ptrio_data.py",
    "runtime/ptrio_coletor.py", "runtime/ptrio_parsers.py",
    "runtime/ptrio_lab.py", "runtime/ptrio_lab_core.py",
    "runtime/ptrio_lab_read.py", "runtime/ptrio_lab_report.py",
    "runtime/SHA256SUMS",
    ".github/workflows/orbit.yml",
    ".github/workflows/telegram-artifacts.yml",
    ".github/workflows/pr-check.yml",
    "ESTADO.md", "LEIAME.md", "CHANGELOG.md", "PENDENCIAS.md",
    "DIARIO_OPERACIONAL.md", "PROTOCOLO.md", "PROTOCOLO_IA.md",
    "PASSAGEM_IA.md", "DOSSIE_PAINEL.md", "EXTERNO.md", "DESVIOS.md",
    "data/lab/lab.db", "data/store/data.db",
]

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def run(root, *args):
    cmd = [sys.executable, str(Path(root) / args[0]), *map(str, args[1:])]
    p = subprocess.run(cmd, cwd=root, text=True, capture_output=True, timeout=300)
    if p.stdout:
        print(p.stdout.rstrip())
    if p.stderr:
        print(p.stderr.rstrip(), file=sys.stderr)
    if p.returncode:
        raise RuntimeError(f"gerador falhou ({p.returncode}): {' '.join(cmd)}")

def individual_paths():
    return [ARQUIVO_PATHS[k] for k in ENTREGAS_INDIVIDUAIS]

def validate(root, include_manifests=True):
    root = Path(root)
    extras = [p for k, p in ARQUIVO_PATHS.items() if k not in ("manifesto", "manifesto_json") or include_manifests]
    required = list(REQUIRED) + extras
    missing = sorted({r for r in required if not (root / r).is_file() or (root / r).stat().st_size == 0})
    if missing:
        raise RuntimeError("arquivos individuais ausentes/vazios: " + ", ".join(missing))
    with open(root / "site/forense.json", encoding="utf-8") as f:
        json.load(f)
    for rel in ("site/relatorio.pdf", "site/ptrio_sistema.pdf"):
        if not (root / rel).read_bytes().startswith(b"%PDF-"):
            raise RuntimeError(f"PDF invalido: {rel}")
    for rel in ("site/plots/h1.png", "site/plots/strategies.png",
                "site/plots/heatmap.png", "site/plots/draws.png"):
        if not (root / rel).read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
            raise RuntimeError(f"PNG invalido: {rel}")
    for rel in ("site/index.html", "site/critica.html", "site/forense.html"):
        data = (root / rel).read_text(encoding="utf-8", errors="replace").lower()
        if "<html" not in data:
            raise RuntimeError(f"HTML invalido: {rel}")
    panel = (root / "site/index.html").read_text(encoding="utf-8", errors="replace").lower()
    if 'name="ptrio-panel-engine" content="painel_inst"' not in panel:
        raise RuntimeError("painel oficial nao identifica painel_inst; build legado ou incompleto")
    if 'id="modulos-integrados"' not in panel:
        raise RuntimeError("central institucional de modulos ausente; build incompleto")
    for target in ("critica.html", "forense.html", "ptrio_sistema.pdf",
                   "relatorio.pdf", "manifesto_artefatos.json",
                   "plots/h1.png", "plots/strategies.png", "plots/heatmap.png", "plots/draws.png"):
        if target not in panel:
            raise RuntimeError("modulo nao integrado ao painel institucional: " + target)
    if "ptrio_documentos.zip" in panel or "pacote.zip" in panel:
        raise RuntimeError("painel ainda anuncia material ZIP; entrega deve ser individual")
    return True

def source_fingerprint(root):
    return {rel: sha(Path(root) / rel) if (Path(root) / rel).is_file() else None
            for rel in SOURCES}

def make_manifest(root):
    root = Path(root)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                            text=True, capture_output=True).stdout.strip() or "sem-git"
    artifacts = {}
    for rel in REQUIRED:
        p = root / rel
        artifacts[rel] = {"bytes": p.stat().st_size, "sha256": sha(p)}
    manifest = {
        "project": "PT-RIO ORBIT",
        "generated_at": datetime.now(ZoneInfo("America/Sao_Paulo")).isoformat(),
        "git_commit": commit,
        "sources_sha256": source_fingerprint(root),
        "artifacts": artifacts,
        "delivery": "arquivos_individuais_sem_zip",
        "validation": "OK",
    }
    site = root / "site"
    (site / "manifesto_artefatos.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "PT-RIO ORBIT — CONTROLE DE ATUALIZACAO",
        "Gerado: " + manifest["generated_at"],
        "Commit: " + commit,
        "Entrega: arquivos individuais; nenhum ZIP",
        "Validacao estrutural: OK", "", "ARTEFATOS:",
    ]
    for rel, meta in artifacts.items():
        lines.append(f"OK | {rel} | {meta['bytes']} bytes | SHA256 {meta['sha256']}")
    lines += ["", "FONTES / DEPENDENCIAS:"]
    for rel, digest in manifest["sources_sha256"].items():
        lines.append(("OK" if digest else "AUSENTE") + " | " + rel + " | " + str(digest))
    (site / "manifesto_artefatos.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return manifest

def build(root):
    root = os.path.abspath(root)
    os.makedirs(os.path.join(root, "site", "plots"), exist_ok=True)
    for obsolete in ("site/ptrio_documentos.zip", "site/pacote.zip"):
        stale = Path(root) / obsolete
        if stale.is_file():
            stale.unlink()
    run(root, "orbit/exportar_catalogo_telegram.py", root)
    run(root, "orbit/revisao.py", root, "critica")
    run(root, "orbit/forense.py", root, os.path.join(root, "site"))
    run(root, "orbit/dashboard.py", root, os.path.join(root, "site"))
    run(root, "orbit/plots.py", root, os.path.join(root, "site", "plots"))
    run(root, "orbit/relatorio.py", root, os.path.join(root, "site", "relatorio.pdf"))
    run(root, "orbit/pdf_sistema.py", os.path.join(root, "site", "ptrio_sistema.pdf"))
    validate(root, include_manifests=False)
    make_manifest(root)
    validate(root, include_manifests=True)
    print("ARTEFATOS_INDIVIDUAIS: OK")
    print("ZIP: desativado — nenhum arquivo compactado foi criado")
    documentos = sum(ARQUIVO_TIPOS[k] == "document" for k in ENTREGAS_INDIVIDUAIS)
    fotos = sum(ARQUIVO_TIPOS[k] == "photo" for k in ENTREGAS_INDIVIDUAIS)
    print("ARQUIVOS_DOCUMENTAIS:", documentos)
    print("FOTOS_PNG:", fotos)
    print("TOTAL_ARQUIVOS:", len(ENTREGAS_INDIVIDUAIS))
    return 0

def check(root):
    root = Path(root)
    mp = root / "site/manifesto_artefatos.json"
    if not mp.is_file():
        raise RuntimeError("manifesto ausente; execute build")
    manifest = json.loads(mp.read_text(encoding="utf-8"))
    problems = []
    for rel, old in manifest.get("artifacts", {}).items():
        p = root / rel
        if not p.is_file() or p.stat().st_size != old.get("bytes") or sha(p) != old.get("sha256"):
            problems.append("artefato alterado/ausente: " + rel)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root,
                            text=True, capture_output=True).stdout.strip() or "sem-git"
    current = source_fingerprint(root)
    if current != manifest.get("sources_sha256"):
        changed = [rel for rel, digest in current.items()
                   if manifest.get("sources_sha256", {}).get(rel) != digest]
        problems.append("fontes, integracoes ou bancos mudaram: " + ", ".join(changed[:15]))
    if manifest.get("git_commit") != commit:
        problems.append("commit mudou desde a geracao: manifesto=" +
                        str(manifest.get("git_commit")) + " atual=" + commit)
    if manifest.get("delivery") != "arquivos_individuais_sem_zip":
        problems.append("manifesto nao identifica entrega individual sem ZIP")
    if problems:
        print("DESATUALIZADO:\n" + "\n".join(problems))
        return 1
    validate(root)
    print("ATUALIZADO: PDFs, HTMLs, JSON, TXT, Markdown, PNGs e fontes conferem.")
    print("Gerado:", manifest.get("generated_at"))
    print("Commit de origem:", manifest.get("git_commit"))
    print("Artefatos verificados:", len(manifest.get("artifacts", {})))
    return 0

if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    mode = sys.argv[2] if len(sys.argv) > 2 else "build"
    try:
        raise SystemExit(build(root) if mode == "build" else check(root) if mode == "check" else 2)
    except Exception as exc:
        print(f"ERRO ARTEFATOS: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
