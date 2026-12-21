#!/usr/bin/env python3
"""CI checks: bash -n, python ast, YAML workflows, tabs, runtime/SHA256SUMS.
Uso: python3 orbit/ci_check.py [ROOT]
Sai 1 em qualquer falha. Sem rede se PyYAML ja estiver instalado."""
import ast
import glob
import hashlib
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
FAILS = []


def log(msg):
    print(msg, flush=True)


def check_bash():
    shs = [p for p in ROOT.rglob("*.sh") if ".git" not in p.parts]
    if not shs:
        log("bash -n: nenhum .sh encontrado")
        return
    for f in shs:
        try:
            r = subprocess.run(["bash", "-n", str(f)], capture_output=True, text=True)
            if r.returncode != 0:
                FAILS.append(f"bash -n {f}: {r.stderr.strip()}")
        except FileNotFoundError:
            log("AVISO: bash ausente; checagem bash pulada")
            return
    log(f"bash -n: OK ({len(shs)} arquivos)")


def check_python():
    files = sorted(glob.glob(str(ROOT / "orbit" / "*.py")) + glob.glob(str(ROOT / "runtime" / "*.py")))
    for f in files:
        try:
            with open(f, encoding="utf-8") as fh:
                ast.parse(fh.read(), filename=f)
        except SyntaxError as e:
            FAILS.append(f"python syntax {f}: {e}")
    log(f"python ast: OK ({len(files)} arquivos)")


def check_yaml():
    try:
        import yaml
    except ImportError:
        log("PyYAML ausente; tentando instalar...")
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet",
                        "--disable-pip-version-check", "pyyaml"], capture_output=True)
        try:
            import yaml
        except ImportError:
            log("AVISO: PyYAML indisponivel; validacao YAML pulada (GitHub valida no push)")
            return
    wfs = sorted(glob.glob(str(ROOT / ".github" / "workflows" / "*.yml")) +
                 glob.glob(str(ROOT / ".github" / "workflows" / "*.yaml")))
    for f in wfs:
        try:
            with open(f, encoding="utf-8") as fh:
                yaml.safe_load(fh)
        except Exception as e:
            FAILS.append(f"yaml {f}: {type(e).__name__}: {e}")
    log(f"yaml: OK ({len(wfs)} workflows)")


def check_tabs():
    wfs = sorted(glob.glob(str(ROOT / ".github" / "workflows" / "*.yml")))
    for f in wfs:
        with open(f, encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                if "\t" in line:
                    FAILS.append(f"tab em {f}:{i}")
    log(f"tabs em workflows: OK ({len(wfs)} arquivos)")


def check_sha256sums():
    sums = ROOT / "runtime" / "SHA256SUMS"
    if not sums.exists():
        log("AVISO: runtime/SHA256SUMS ausente; pulando")
        return
    bad = 0
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            FAILS.append(f"linha invalida em SHA256SUMS: {line[:60]}")
            continue
        expected = parts[0]
        fname = parts[1].lstrip("*").strip()
        target = ROOT / "runtime" / fname
        if not target.exists():
            FAILS.append(f"sha256sum: arquivo ausente {target}")
            bad += 1
            continue
        h = hashlib.sha256(target.read_bytes()).hexdigest()
        if h != expected:
            FAILS.append(f"sha256sum: {fname} esperado {expected[:12]}... tem {h[:12]}...")
            bad += 1
    log(f"sha256sums: OK ({bad} problemas)")


def check_regressions():
    test = ROOT / "orbit" / "teste_pares_horarios.py"
    if not test.exists():
        FAILS.append("teste de regressao ausente: orbit/teste_pares_horarios.py")
        return
    r = subprocess.run([sys.executable, str(test), str(ROOT)], capture_output=True, text=True)
    log((r.stdout or "").strip() or "regressoes: sem saida")
    if r.returncode:
        FAILS.append("regressoes: " + (r.stderr or r.stdout).strip())
    telegram = ROOT / "orbit" / "teste_telegram_routing.py"
    if telegram.exists():
        tr = subprocess.run([sys.executable, str(telegram)], capture_output=True, text=True)
        log((tr.stdout or "").strip() or "telegram routing: sem saida")
        if tr.returncode:
            FAILS.append("telegram routing: " + (tr.stderr or tr.stdout).strip())
    dashboard = ROOT / "orbit" / "test_dashboard_pairs.py"
    if dashboard.exists():
        dr = subprocess.run([sys.executable, "-m", "unittest", "orbit/test_dashboard_pairs.py", "-v"],
                            cwd=ROOT, capture_output=True, text=True)
        log((dr.stdout or "").strip() + "\n" + (dr.stderr or "").strip())
        if dr.returncode:
            FAILS.append("dashboard/regressoes: " + (dr.stderr or dr.stdout).strip())
    governance = ROOT / "orbit" / "test_operational_docs.py"
    if governance.exists():
        gr = subprocess.run([sys.executable, str(governance)], cwd=ROOT,
                            capture_output=True, text=True)
        output = ((gr.stdout or "") + "\n" + (gr.stderr or "")).strip()
        log(output or "governance docs: sem saida")
        if gr.returncode:
            FAILS.append("governance/docs: " + (gr.stderr or gr.stdout).strip())


def main():
    check_bash()
    check_python()
    check_yaml()
    check_tabs()
    check_sha256sums()
    check_regressions()
    if FAILS:
        log("")
        log(f"FALHAS ({len(FAILS)}):")
        for f in FAILS:
            log(f"  - {f}")
        sys.exit(1)
    log("todas checagens OK")


if __name__ == "__main__":
    main()
