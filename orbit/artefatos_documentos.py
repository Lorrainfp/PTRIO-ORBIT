#!/usr/bin/env python3
"""Gera, valida e empacota os documentos oficiais do PT-RIO ORBIT.

Uso:
  python3 orbit/artefatos_documentos.py . build
  python3 orbit/artefatos_documentos.py . check

Os geradores existentes são executados sem alterar os bancos históricos.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

REQUIRED = [
    "site/index.html",
    "site/critica.html",
    "site/forense.html",
    "site/forense.json",
    "site/forense_resumo.txt",
    "site/engenharia.json",
    "site/calendario_historico.json",
    "site/calendario_historico.csv",
    "site/calendario_grupo_zero.csv",
    "site/exports/previsoes_live.csv",
    "site/exports/resultados_limpos.csv",
    "site/relatorio.pdf",
    "site/ptrio_sistema.pdf",
    "site/plots/h1.png",
    "site/plots/strategies.png",
    "site/plots/heatmap.png",
    "site/plots/draws.png",
]
# Entrypoints, motores, adaptadores e workflows que determinam o que chega
# ao painel, Termux, GitHub e aos documentos. Qualquer mudanca
# invalida o manifesto anterior e exige nova geracao.
SOURCES = [
    "orbit/revisao.py", "orbit/forense.py", "orbit/dashboard.py",
    "orbit/painel_inst.py", "orbit/painel2.py", "orbit/tela.py",
    "orbit/calendario_historico.py", "orbit/painel_calendario.py",
    "orbit/feriados_nacionais.py", "orbit/replay_auditor.py",
    "orbit/test_feriados_nacionais.py", "orbit/test_replay_auditor.py",
    "docs/REPLAY_AUDITOR_INDEPENDENTE.md",
    "orbit/replay_cego.py", "orbit/test_replay_cego.py", "docs/REPLAY_CEGO.md",
    "orbit/painel_replay_cego.py", "orbit/test_painel_replay_cego.py",
    "orbit/painel_tendencia.py", "orbit/grupos.py",
    "orbit/test_calendario_historico.py", "orbit/test_painel_tendencia.py",
    "orbit/test_grupos_catalog.py", "orbit/test_provenance_catalog.py",
    "orbit/test_painel_unico.py", "orbit/plots.py", "orbit/relatorio.py", "orbit/pdf_sistema.py",
    "orbit/artefatos_documentos.py", "orbit/menu.sh",
    "orbit/integracao.py", "orbit/auditoria_dependencias.py",
    "orbit/mapa_engenharia.py", "orbit/test_mapa_engenharia.py",
    "orbit/auditoria_quarentena.py", "orbit/test_auditoria_quarentena.py",
    "docs/ENGENHARIA_RASTREABILIDADE.md", "docs/RELATORIO_IMPACTO_QUARENTENA_E_OPERACAO.md",
    "orbit/test_integracao_sistema.py",
    "orbit/test_dashboard_pairs.py", "orbit/test_painel_estudo.py", "orbit/painel_tema.py",
    "docs/CALENDARIO_HISTORICO_COBERTURA.md", "docs/ESCOPO_DADOS_CRUZAMENTOS.md",
    "docs/CONTINUIDADE_ORBIT.md", "orbit/orbit.sh", "docs/ARQUITETURA_INTEGRADA.md", "docs/REFERENCIA_MENSAGERIA_SUSPENSA.md",
    "runtime/ptrio_ciclo.py", "runtime/ptrio_data.py",
    "runtime/ptrio_coletor.py", "runtime/ptrio_parsers.py",
    "runtime/ptrio_lab.py", "runtime/ptrio_lab_core.py", "runtime/ptrio_lab_x5.py",
    "runtime/ptrio_lab_read.py", "runtime/ptrio_lab_report.py",
    "runtime/SHA256SUMS",
    ".github/workflows/orbit.yml",
    ".github/workflows/documentos-ci.yml",
    ".github/workflows/pr-check.yml",
    "ESTADO.md", "LEIAME.md", "CHANGELOG.md", "PENDENCIAS.md",
    "DIARIO_OPERACIONAL.md", "PROTOCOLO.md", "PROTOCOLO_IA.md",
    "PASSAGEM_IA.md", "DOSSIE_PAINEL.md", "EXTERNO.md", "DESVIOS.md",
    "RELATORIO_H1_N250.md", "data/lab/lab.db", "data/store/data.db",
]
PACKAGE_LINKS = [
    ("site/ptrio_documentos.zip", "Pacote completo: todos os documentos, HTMLs, JSON, resumo e PNGs"),
    ("site/ptrio_sistema.pdf", "PT-RIO — PDF completo do sistema"),
    ("site/relatorio.pdf", "PT-RIO — relatório estatístico PDF"),
    ("site/index.html", "PT-RIO — painel HTML"),
    ("site/critica.html", "PT-RIO — crítica HTML"),
    ("site/forense.html", "PT-RIO — auditoria forense HTML"),
    ("site/forense.json", "PT-RIO — dados completos da auditoria forense (JSON)"),
    ("site/forense_resumo.txt", "PT-RIO — resumo da auditoria forense"),
    ("site/engenharia.json", "PT-RIO — mapa de componentes, conexões e hashes de código"),
    ("site/calendario_historico.json", "PT-RIO — calendário histórico de cobertura (JSON)"),
    ("site/calendario_historico.csv", "PT-RIO — calendário histórico de cobertura (CSV)"),
    ("site/calendario_grupo_zero.csv", "PT-RIO — auditoria forense do grupo zero (CSV)"),
    ("site/manifesto_artefatos.json", "PT-RIO — manifesto de artefatos e hashes (JSON)"),
    ("site/manifesto_artefatos.txt", "PT-RIO — manifesto de artefatos e hashes (texto)"),
    ("site/exports/previsoes_live.csv", "PT-RIO — previsões LIVE em CSV"),
    ("site/exports/resultados_limpos.csv", "PT-RIO — resultados limpos em CSV"),
    ("site/plots/h1.png", "PT-RIO — gráfico H1"),
    ("site/plots/strategies.png", "PT-RIO — gráfico de estratégias"),
    ("site/plots/heatmap.png", "PT-RIO — mapa de calor de cobertura"),
    ("site/plots/draws.png", "PT-RIO — gráfico de sorteios por dia"),
]

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def run(root, *args):
    cmd = [sys.executable, *[str(Path(root) / x) if i == 0 else str(x)
                             for i, x in enumerate(args)]]
    p = subprocess.run(cmd, cwd=root, text=True, capture_output=True, timeout=240)
    if p.stdout:
        print(p.stdout.rstrip())
    if p.stderr:
        print(p.stderr.rstrip(), file=sys.stderr)
    if p.returncode:
        raise RuntimeError(f"gerador falhou ({p.returncode}): {' '.join(cmd)}")

def validate(root):
    root = Path(root)
    missing = [r for r in REQUIRED if not (root / r).is_file() or (root / r).stat().st_size == 0]
    if missing:
        raise RuntimeError("artefatos ausentes/vazios: " + ", ".join(missing))
    for rel in ("site/forense.json", "site/engenharia.json"):
        with open(root / rel, encoding="utf-8") as f:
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
                   "relatorio.pdf", "ptrio_documentos.zip", "plots/h1.png",
                   "plots/strategies.png", "plots/heatmap.png", "plots/draws.png"):
        if target not in panel:
            raise RuntimeError("modulo nao integrado ao painel institucional: " + target)
    return True


def validate_navigation_links(root):
    """Confere que todo link relativo do painel aponta para um artefato gerado."""
    root = Path(root)
    panel = root / "site/index.html"
    if not panel.is_file():
        raise RuntimeError("painel ausente ao validar links internos")
    html = panel.read_text(encoding="utf-8", errors="replace")
    links = re.findall(r"""\bhref\s*=\s*["']([^"']+)["']""", html, flags=re.I)
    ids = set(re.findall(r"""\bid\s*=\s*["']?([^"' >]+)""", html, flags=re.I))
    missing = []
    relative_targets = []
    for href in links:
        href = href.strip()
        if not href or href == "#":
            continue
        if href.startswith("#"):
            fragment = href[1:].split("?", 1)[0]
            if fragment and fragment not in ids:
                missing.append(href + " (âncora inexistente)")
            continue
        if href.startswith(("/", "//")) or "://" in href:
            continue
        rel = href.split("#", 1)[0].split("?", 1)[0]
        if not rel:
            continue
        target = (root / "site" / rel).resolve()
        site = (root / "site").resolve()
        if site not in target.parents and target != site:
            missing.append(href + " (fora de site/)")
        elif not target.is_file() or target.stat().st_size == 0:
            missing.append(href)
        else:
            relative_targets.append("site/" + rel)
    zip_path = root / "site/ptrio_documentos.zip"
    if zip_path.is_file():
        try:
            with zipfile.ZipFile(zip_path) as archive:
                names = set(archive.namelist())
                for rel in sorted(set(relative_targets)):
                    # O ZIP é entregue à parte e não pode conter a si próprio.
                    if rel != "site/ptrio_documentos.zip" and rel not in names:
                        missing.append(rel + " (ausente no ZIP oficial)")
        except zipfile.BadZipFile as exc:
            missing.append("ptrio_documentos.zip (ZIP inválido: " + type(exc).__name__ + ")")
    if missing:
        raise RuntimeError("links internos sem destino válido: " + ", ".join(sorted(set(missing))))
    print("LINKS_PAINEL: OK (" + str(len(links)) + " links verificados; destinos e âncoras conferidos)")
    return True


def source_fingerprint(root):
    out = {}
    for rel in SOURCES:
        p = Path(root) / rel
        out[rel] = sha(p) if p.is_file() else None
    return out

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
        "validation": "OK",
    }
    site = root / "site"
    (site / "manifesto_artefatos.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "PT-RIO ORBIT — CONTROLE DE ATUALIZACAO",
        "Gerado: " + manifest["generated_at"],
        "Commit: " + commit,
        "Validacao estrutural: OK",
        "",
        "ARTEFATOS:",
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
    run(root, "orbit/revisao.py", root, "critica")
    run(root, "orbit/forense.py", root, os.path.join(root, "site"))
    run(root, "orbit/dashboard.py", root, os.path.join(root, "site"))
    run(root, "orbit/plots.py", root, os.path.join(root, "site", "plots"))
    run(root, "orbit/relatorio.py", root, os.path.join(root, "site", "relatorio.pdf"))
    run(root, "orbit/pdf_sistema.py", os.path.join(root, "site", "ptrio_sistema.pdf"))
    validate(root)
    make_manifest(root)
    zip_path = os.path.join(root, "site", "ptrio_documentos.zip")
    include = list(REQUIRED) + ["site/manifesto_artefatos.json", "site/manifesto_artefatos.txt"]
    for rel in ("ESTADO.md", "LEIAME.md", "CHANGELOG.md", "PENDENCIAS.md",
                "DIARIO_OPERACIONAL.md", "PROTOCOLO.md", "PROTOCOLO_IA.md",
                "PASSAGEM_IA.md", "DOSSIE_PAINEL.md", "EXTERNO.md", "DESVIOS.md",
                "RELATORIO_H1_N250.md", "docs/ARQUITETURA_INTEGRADA.md", "docs/REFERENCIA_MENSAGERIA_SUSPENSA.md"):
        if os.path.isfile(os.path.join(root, rel)):
            include.append(rel)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in include:
            p = os.path.join(root, rel)
            if os.path.isfile(p):
                z.write(p, rel)
    validate_navigation_links(root)
    print("PACOTE_DOCUMENTAL: OK")
    print("ZIP:", zip_path)
    print("ARQUIVOS_NO_PACOTE:", len(PACKAGE_LINKS))
    return 0

def check(root):
    root = Path(root)
    mp = root / "site/manifesto_artefatos.json"
    if not mp.is_file():
        raise RuntimeError("manifesto ausente; execute o gerador de documentos para gerar")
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
        changed = [
            rel for rel, digest in current.items()
            if manifest.get("sources_sha256", {}).get(rel) != digest
        ]
        problems.append(
            "fontes, integracoes ou bancos mudaram desde a ultima geracao: "
            + ", ".join(changed[:12])
        )
    if manifest.get("git_commit") != commit:
        problems.append(
            "commit mudou desde a geracao: manifesto="
            + str(manifest.get("git_commit")) + " atual=" + str(commit)
        )
    if problems:
        print("DESATUALIZADO:")
        print("\n".join(problems))
        return 1
    zp = root / "site/ptrio_documentos.zip"
    if not zp.is_file() or zp.stat().st_size == 0:
        problems.append("pacote ZIP ausente/vazio")
    else:
        try:
            with zipfile.ZipFile(zp) as z:
                bad = z.testzip()
            if bad:
                problems.append("arquivo corrompido no ZIP: " + bad)
        except Exception as exc:
            problems.append("ZIP invalido: " + type(exc).__name__)
    if problems:
        print("DESATUALIZADO:")
        print("\n".join(problems))
        return 1
    print("ATUALIZADO: artefatos, pacote e fontes conferem com o manifesto.")
    print("Gerado:", manifest.get("generated_at"))
    print("Commit de origem:", manifest.get("git_commit"))
    print("Artefatos verificados:", len(manifest.get("artifacts", {})))
    return 0

if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    mode = sys.argv[2] if len(sys.argv) > 2 else "build"
    try:
        raise SystemExit(build(root) if mode == "build" else check(root) if mode == "check"
                         else 2)
    except Exception as exc:
        print(f"ERRO ARTEFATOS: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
