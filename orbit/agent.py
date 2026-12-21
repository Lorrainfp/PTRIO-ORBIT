#!/usr/bin/env python3
"""
orbit/agent.py - funcoes seguras de leitura, agenda, agente (PR) e deploy.
Sem dependencias externas. Nunca faz merge automatico.
"""
import os
import sys
import json
import ast
import re
import time
import shutil
import sqlite3
import subprocess
from datetime import datetime, timezone, timedelta

try:
    from zoneinfo import ZoneInfo
    SP = ZoneInfo("America/Sao_Paulo")
except Exception:
    SP = timezone(timedelta(hours=-3))


def _now():
    return datetime.now(SP)


def _sh(args, cwd, timeout=30):
    try:
        return subprocess.check_output(
            args, text=True, stderr=subprocess.STDOUT, timeout=timeout, cwd=cwd
        ).strip()
    except Exception as e:
        return f"ERRO: {type(e).__name__}: {e}"


def versao(raiz):
    rev = _sh(["git", "rev-parse", "--short", "HEAD"], raiz)
    br = _sh(["git", "rev-parse", "--abbrev-ref", "HEAD"], raiz)
    log = _sh(["git", "log", "-1", "--format=%h %ci %s"], raiz)
    return f"PT-RIO ORBIT\nbranch: {br}\ncommit: {rev}\n{log}\npython: {sys.version.split()[0]}"


def saude(raiz):
    itens = []
    locais = [
        "ESTADO.md", "CHANGELOG.md", "PENDENCIAS.md",
        "data/state.json",
        "data/lab/lab.db", "data/store/data.db",
    ]
    nuvem = [
        "site/index.html", "site/relatorio.pdf", "site/plots/h1.png",
    ]
    for rel in locais:
        fp = os.path.join(raiz, rel)
        if os.path.isfile(fp):
            itens.append(f"OK    {rel} ({os.path.getsize(fp)} bytes)")
        else:
            itens.append(f"FALTA {rel}")
    ag = os.path.join(raiz, "data", "agenda.json")
    if os.path.isfile(ag):
        itens.append(f"OK    data/agenda.json ({os.path.getsize(ag)} bytes)")
    else:
        itens.append("OPCIONAL data/agenda.json (criado ao usar /agendar)")
    for rel in nuvem:
        fp = os.path.join(raiz, rel)
        if os.path.isfile(fp):
            itens.append(f"OK    {rel} ({os.path.getsize(fp)} bytes)")
        else:
            itens.append(f"NUVEM {rel} (gerado no GitHub Actions, nao versionado)")
    return "SAUDE (local + nuvem):\n" + "\n".join(itens)


def integridade(raiz):
    out = []
    for rel in ["data/lab/lab.db", "data/store/data.db"]:
        fp = os.path.join(raiz, rel)
        if not os.path.isfile(fp):
            out.append(f"{rel}: ausente")
            continue
        try:
            con = sqlite3.connect(f"file:{fp}?mode=ro", uri=True)
            res = con.execute("PRAGMA integrity_check").fetchone()[0]
            con.close()
            out.append(f"{rel}: {res}")
        except Exception as e:
            out.append(f"{rel}: ERRO {type(e).__name__}: {e}")
    return "INTEGRIDADE:\n" + "\n".join(out)


def testes(raiz):
    out = []
    base = os.path.join(raiz, "orbit")
    if os.path.isdir(base):
        for fn in sorted(os.listdir(base)):
            if fn.endswith(".py"):
                fp = os.path.join(base, fn)
                try:
                    ast.parse(open(fp, "r", encoding="utf-8").read())
                    out.append(f"OK sintaxe: orbit/{fn}")
                except Exception as e:
                    out.append(f"FALHA orbit/{fn}: {type(e).__name__}: {e}")
    return "TESTES DE SINTAXE:\n" + "\n".join(out)


def diagnostico(raiz):
    return (
        "=== SAUDE ===\n" + saude(raiz) +
        "\n\n=== INTEGRIDADE ===\n" + integridade(raiz) +
        "\n\n=== VERSAO ===\n" + versao(raiz)
    )


def logs(raiz):
    p = os.path.join(raiz, "data", "runs.jsonl")
    linhas = []
    if os.path.isfile(p):
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            for line in f.readlines()[-10:]:
                linhas.append(line.strip()[:300])
    hist = _sh(["git", "log", "-8", "--oneline"], raiz)
    return "ULTIMOS RUNS:\n" + ("\n".join(linhas) or "(sem runs.jsonl)") + "\n\nGIT:\n" + hist


def historico(raiz):
    return "HISTORICO (15 commits):\n" + _sh(["git", "log", "-15", "--oneline"], raiz)


def auditoria(raiz):
    return _sh([sys.executable, os.path.join(raiz, "orbit", "revisao.py"), raiz, "auditoria"], raiz, timeout=60)[:3800]


def analisar(raiz):
    out = ["ANALISE PT-RIO ORBIT (somente leitura)"]
    out.append(versao(raiz))
    try:
        if os.path.join(raiz, "orbit") not in sys.path:
            sys.path.insert(0, os.path.join(raiz, "orbit"))
        import dashboard as DASH
        D = DASH.collect(raiz)
        h1 = D["h1"]
        rate = (h1["hits"] / h1["n"] * 100) if h1["n"] else 0
        out.append(f"H1: n={h1['n']}/{h1['goal']} hits={h1['hits']} taxa={rate:.1f}%")
        ok = [s for s in D["strategies"] if s.get("tag") == "ok"]
        out.append(f"Estrategias ao vivo: {len(D['strategies'])} | significativas ajustadas: {len(ok)}")
        out.append(
            f"Sorteios completos: {D['audit']['comp']} | div={D['audit']['div']} | "
            f"quarentena={D['audit']['quar']} | pendentes={D['pending']}"
        )
        if D["alerts"]:
            out.append("Alertas:")
            for a in D["alerts"][:6]:
                out.append(f"- {a}")
        else:
            out.append("Alertas: nenhum.")
    except Exception as e:
        out.append(f"dashboard.collect indisponivel: {type(e).__name__}: {e}")
    out.append("")
    out.append(integridade(raiz))
    out.append("Sugestao: revisar divergencias ainda ativas; quarentena historica e trilha de auditoria. Nao decidir H1 antes de n=250.")
    return "\n".join(out)[:3800]


def hoje(raiz):
    fp = os.path.join(raiz, "data", "store", "data.db")
    if not os.path.isfile(fp):
        return "Hoje: data.db ausente."
    try:
        con = sqlite3.connect(f"file:{fp}?mode=ro", uri=True)
        tabs = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type IN ('view','table')")]
        tab = "v_clean_results" if "v_clean_results" in tabs else ("clean_results" if "clean_results" in tabs else None)
        if not tab:
            con.close()
            return "Hoje: tabela de resultados ausente."
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({tab})")]
        dcol = next((c for c in ["draw_date", "data", "date"] if c in cols), None)
        tcol = next((c for c in ["draw_time", "hora", "time"] if c in cols), None)
        pcol = next((c for c in ["position", "pos", "posicao"] if c in cols), None)
        bcol = next((c for c in ["banca", "source", "fonte"] if c in cols), None)
        ncol = next((c for c in ["milhar", "number", "num", "numero", "resultado", "bicho", "dezena", "valor"] if c in cols), None)
        if not all([dcol, tcol, pcol, ncol]):
            con.close()
            return "Hoje: schema local nao reconhecido."

        b_expr = bcol if bcol else "'GLOBAL'"

        def _fetch(date_val):
            q = (
                f"SELECT DISTINCT {b_expr}, {tcol}, {pcol}, {ncol} "
                f"FROM {tab} WHERE {dcol}=? AND {ncol} IS NOT NULL "
                f"ORDER BY {tcol}, {b_expr}, {pcol}"
            )
            return con.execute(q, (date_val,)).fetchall()

        hoje_str = _now().strftime("%Y-%m-%d")
        rows = _fetch(hoje_str)
        nota = ""
        if not rows:
            mx = con.execute(f"SELECT MAX({dcol}) FROM {tab}").fetchone()[0]
            if mx:
                rows = _fetch(mx)
                nota = f"\n(sem registros locais para {hoje_str}; mostrando ultimo dia disponivel: {mx})"
        con.close()
        if not rows:
            return f"PT-RIO /hoje ({hoje_str})\n(sem sorteios registrados localmente)"

        # dedup por (banca, draw_time, position), mantendo um milhar por posicao
        por_hora = {}
        for b_, t_, p_, n_ in rows:
            key = (str(b_ or "GLOBAL"), str(t_))
            pos = str(p_)
            if key not in por_hora:
                por_hora[key] = {}
            if pos not in por_hora[key]:
                por_hora[key][pos] = str(n_)

        lines = [f"PT-RIO /hoje ({hoje_str})"]
        for (b_, t_) in sorted(por_hora.keys(), key=lambda x: (x[1], x[0])):
            itens = []
            for pos in sorted(por_hora[(b_, t_)].keys(), key=lambda x: (len(x), x)):
                itens.append(f"{pos}:{por_hora[(b_, t_)][pos]}")
            lines.append(f"{b_} {t_} ({', '.join(itens)})")
        if nota:
            lines.append(nota)
        return "\n".join(lines)
    except Exception as e:
        return f"Hoje: erro {type(e).__name__}: {e}"


def _agenda_path(raiz):
    return os.path.join(raiz, "data", "agenda.json")


def _load_agenda(raiz):
    p = _agenda_path(raiz)
    if os.path.isfile(p):
        try:
            d = json.load(open(p, "r", encoding="utf-8"))
            if isinstance(d, dict) and isinstance(d.get("tarefas"), list):
                return d
        except Exception:
            pass
    return {"tarefas": []}


def _save_agenda(raiz, d):
    p = _agenda_path(raiz)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2, sort_keys=True)


ALLOWED_AG_ACOES = {
    "status", "hoje", "saude", "diagnostico", "analisar",
    "pdf", "pacote", "h1", "backup", "auditoria",
}


def agendar(raiz, texto):
    parts = (texto or "").strip().split()
    if not parts:
        return "Uso: /agendar <nome> diario HH:MM <acao>\nOU /agendar <nome> cada <N> min <acao>"
    nome = parts[0]
    if len(parts) >= 4 and parts[1] in ("diario", "daily"):
        hora = parts[2]
        acao = parts[3]
        if not re.match(r"^\d{1,2}:\d{2}$", hora):
            return "Uso: /agendar <nome> diario HH:MM <acao>"
        if acao not in ALLOWED_AG_ACOES:
            return "Acao invalida. Permitidas: " + ", ".join(sorted(ALLOWED_AG_ACOES))
        hh, mm = hora.split(":")
        hora = f"{int(hh):02d}:{int(mm):02d}"
        d = _load_agenda(raiz)
        d["tarefas"] = [t for t in d["tarefas"] if t.get("nome") != nome]
        d["tarefas"].append({
            "nome": nome, "tipo": "diario", "hora": hora, "acao": acao,
            "criado": _now().isoformat(timespec="seconds"), "ultimo": "",
        })
        _save_agenda(raiz, d)
        return f"Agendado: {nome} diario {hora} -> /{acao}"
    if len(parts) >= 4 and parts[1] == "cada":
        try:
            if parts[2].endswith("min"):
                nmin = int(parts[2][:-3])
                acao = parts[3]
            else:
                nmin = int(parts[2])
                acao = parts[4] if len(parts) >= 5 else ""
        except Exception:
            return "Uso: /agendar <nome> cada <N> min <acao>"
        if nmin < 5:
            return "Intervalo minimo 5 min."
        if acao not in ALLOWED_AG_ACOES:
            return "Acao invalida."
        d = _load_agenda(raiz)
        d["tarefas"] = [t for t in d["tarefas"] if t.get("nome") != nome]
        d["tarefas"].append({
            "nome": nome, "tipo": "cada", "minutos": nmin, "acao": acao,
            "criado": _now().isoformat(timespec="seconds"), "ultimo": "",
        })
        _save_agenda(raiz, d)
        return f"Agendado: {nome} cada {nmin} min -> /{acao}"
    return "Uso: /agendar <nome> diario HH:MM <acao>\nOU /agendar <nome> cada <N> min <acao>"


def cancelar(raiz, nome):
    nome = (nome or "").strip()
    if not nome:
        return "Uso: /cancelar <nome>"
    d = _load_agenda(raiz)
    antes = len(d["tarefas"])
    d["tarefas"] = [t for t in d["tarefas"] if t.get("nome") != nome]
    if len(d["tarefas"]) == antes:
        return f"Nada encontrado com nome {nome}."
    _save_agenda(raiz, d)
    return f"Cancelado: {nome}"


def listar_agenda(raiz):
    d = _load_agenda(raiz)
    if not d["tarefas"]:
        return "Agenda vazia.\nUse: /agendar <nome> diario HH:MM <acao>\nOU /agendar <nome> cada <N> min <acao>"
    lines = ["AGENDA:"]
    for t in d["tarefas"]:
        if t.get("tipo") == "diario":
            lines.append(f"- {t.get('nome')} | diario {t.get('hora')} | /{t.get('acao')} | ultimo={t.get('ultimo') or '-'}")
        else:
            lines.append(f"- {t.get('nome')} | cada {t.get('minutos')} min | /{t.get('acao')} | ultimo={t.get('ultimo') or '-'}")
    return "\n".join(lines)


def tarefas_vencidas(raiz):
    d = _load_agenda(raiz)
    now = _now()
    today = now.strftime("%Y-%m-%d")
    venc = []
    changed = False
    for t in d["tarefas"]:
        if t.get("tipo") == "diario":
            hora = t.get("hora", "")
            if not hora:
                continue
            if now.strftime("%H:%M") >= hora and str(t.get("ultimo", ""))[:10] != today:
                t["ultimo"] = now.isoformat(timespec="seconds")
                venc.append((t.get("nome"), t.get("acao")))
                changed = True
        elif t.get("tipo") == "cada":
            nmin = int(t.get("minutos") or 0)
            if nmin <= 0:
                continue
            last_s = t.get("ultimo") or ""
            due = False
            if not last_s:
                due = True
            else:
                try:
                    last = datetime.fromisoformat(last_s)
                    if last.tzinfo is None:
                        last = last.replace(tzinfo=SP)
                    if (now - last).total_seconds() >= nmin * 60:
                        due = True
                except Exception:
                    due = True
            if due:
                t["ultimo"] = now.isoformat(timespec="seconds")
                venc.append((t.get("nome"), t.get("acao")))
                changed = True
    if changed:
        _save_agenda(raiz, d)
    return venc


def set_owner_file(raiz, owner):
    p = os.path.join(raiz, "data", "state.json")
    st = {}
    if os.path.isfile(p):
        try:
            st = json.load(open(p, "r", encoding="utf-8"))
        except Exception:
            st = {}
    st["tg_mode"] = owner
    st["tg_mode_ts"] = _now().isoformat(timespec="seconds")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2, sort_keys=True)
    return f"tg_mode={owner}"


def deploy_check(raiz):
    test = testes(raiz)
    integ = integridade(raiz)
    ok = ("FALHA" not in test) and ("ERROR" not in integ.upper()) and ("corrupt" not in integ.lower())
    sha = _sh(["git", "rev-parse", "--short", "HEAD"], raiz)
    return {"ok": ok, "sha": sha, "testes": test, "integridade": integ}


def registrar_deploy(raiz, sha, cid):
    p = os.path.join(raiz, "data", "deploy_log.json")
    log = []
    if os.path.isfile(p):
        try:
            d = json.load(open(p, "r", encoding="utf-8"))
            if isinstance(d, list):
                log = d
        except Exception:
            pass
    log.append({
        "ts": _now().isoformat(timespec="seconds"),
        "sha": sha,
        "chat": str(cid),
        "status": "confirmado_registro",
        "nota": "Registro manual confirmado; nenhum merge/deploy automatico executado.",
    })
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)
    return f"Deploy registrado para {sha} (status confirmado_registro, sem merge automatico)."


def preparar_pr(raiz, tipo):
    tipo = (tipo or "corrigir").strip().lower()
    if tipo not in ("corrigir", "atualizar"):
        return "Tipo invalido. Use /corrigir ou /atualizar."
    ts = _now().strftime("%Y%m%d_%H%M%S")
    branch = f"orbit/agente-{tipo}-{ts}"
    base = f"/tmp/ptrio_pr_{ts}"
    doc_rel = f"docs/agente/{tipo}_{ts}.md"
    title = f"agente({tipo}): proposta automatica {ts}"
    try:
        r = subprocess.run(["git", "fetch", "origin", "main"], cwd=raiz, capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            return f"PR: git fetch falhou: {r.stderr[-300:]}"
        subprocess.run(
            ["git", "worktree", "add", "-b", branch, base, "origin/main"],
            cwd=raiz, check=True, capture_output=True, text=True, timeout=60,
        )
        os.makedirs(os.path.join(base, "docs", "agente"), exist_ok=True)
        conteudo = []
        conteudo.append(f"# Proposta automatica ({tipo}) - {ts}\n\n")
        conteudo.append("Gerado pelo agente PT-RIO ORBIT em modo somente proposta.\n")
        conteudo.append("Nenhuma alteracao critica foi aplicada na branch main.\n\n")
        conteudo.append("## Diagnostico\n\n```\n" + analisar(raiz) + "\n```\n\n")
        if tipo == "corrigir":
            conteudo.append("## Proximos passos sugeridos\n\n")
            conteudo.append("- Revisar divergencias/quarentena apontadas na auditoria.\n")
            conteudo.append("- Confirmar correcoes em PR separado antes de qualquer merge.\n")
        else:
            conteudo.append("## Atualizacao sugerida\n\n")
            conteudo.append("- Registrar esta rodada no CHANGELOG/PENDENCIAS apos revisao humana.\n")
        with open(os.path.join(base, doc_rel), "w", encoding="utf-8") as f:
            f.write("".join(conteudo))
        gitcfg = ["git", "-c", "user.name=ptrio-orbit-agent", "-c", "user.email=ptrio-orbit-agent@users.noreply.github.com"]
        subprocess.run(gitcfg + ["add", doc_rel], cwd=base, check=True, capture_output=True, text=True)
        subprocess.run(gitcfg + ["commit", "-m", title], cwd=base, check=True, capture_output=True, text=True)
        rpush = subprocess.run(["git", "push", "origin", branch], cwd=base, capture_output=True, text=True, timeout=90)
        if rpush.returncode != 0:
            return f"PR: push falhou: {rpush.stderr[-300:]}"
        if not shutil.which("gh"):
            return f"PR: branch {branch} enviada, mas gh CLI ausente."
        rpr = subprocess.run(
            ["gh", "pr", "create", "--base", "main", "--head", branch, "--title", title,
             "--body", "Proposta automatica do agente PT-RIO ORBIT. Revisar antes de merge."],
            cwd=base, capture_output=True, text=True, timeout=60,
        )
        if rpr.returncode != 0:
            return f"PR: branch {branch} enviada; gh pr create falhou: {rpr.stderr[-300:]}"
        url = rpr.stdout.strip().splitlines()[-1] if rpr.stdout.strip() else "(sem url)"
        return f"PR criado com seguranca (sem merge automatico):\n{url}\nbranch: {branch}"
    except Exception as e:
        return f"PR erro: {type(e).__name__}: {e}"
    finally:
        try:
            subprocess.run(["git", "worktree", "remove", "--force", base], cwd=raiz, capture_output=True, text=True, timeout=30)
        except Exception:
            pass
        try:
            subprocess.run(["git", "branch", "-D", branch], cwd=raiz, capture_output=True, text=True, timeout=30)
        except Exception:
            pass
        try:
            shutil.rmtree(base, ignore_errors=True)
        except Exception:
            pass
