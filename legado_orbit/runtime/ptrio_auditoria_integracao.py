#!/usr/bin/env python3
"""Auditoria somente-leitura de integração do PT-RIO ORBIT.
Uso: python3 runtime/ptrio_auditoria_integracao.py [--store data/store/data.db] [--lab data/lab/lab.db]
Não altera bancos, não reclassifica bancas e não converte G5 legado em quinto prêmio.
"""
import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

def open_ro(path):
    path = Path(path)
    if not path.is_file():
        return None
    con = sqlite3.connect("file:" + str(path.resolve()) + "?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA query_only=ON")
    return con

def objects(con):
    if con is None:
        return {}
    return {r["name"]: r["type"] for r in con.execute(
        "SELECT name,type FROM sqlite_master WHERE type IN ('table','view')")}

def cols(con, name):
    safe = name.replace('"', '""')
    return [r["name"] for r in con.execute('PRAGMA table_info("' + safe + '")')]

def dicts(con, sql):
    return [dict(r) for r in con.execute(sql)]

def audit_store(con):
    obj = objects(con)
    out = {"available": con is not None, "objects": obj, "schema": {},
           "sources": [], "bancas": [], "weekday_hour": [], "positions": [],
           "empty_banca": None, "warnings": []}
    if con is None:
        out["warnings"].append("data.db não encontrado.")
        return out
    for name, typ in obj.items():
        out["schema"][name] = {"type": typ, "rows": con.execute(
            'SELECT COUNT(*) FROM "' + name.replace('"','""') + '"').fetchone()[0],
            "columns": cols(con, name)}
    if "observations" in obj:
        c = set(cols(con, "observations"))
        if {"raw_id","banca","draw_date","draw_time","position"}.issubset(c):
            out["empty_banca"] = con.execute(
                "SELECT COUNT(*) FROM observations WHERE banca IS NULL OR TRIM(banca)=''").fetchone()[0]
            out["bancas"] = dicts(con, """
                SELECT COALESCE(NULLIF(TRIM(banca),''),'[VAZIA]') banca,
                       COUNT(*) observacoes,
                       COUNT(DISTINCT draw_date||' '||draw_time) eventos
                FROM observations GROUP BY 1 ORDER BY observacoes DESC""")
            out["weekday_hour"] = dicts(con, """
                SELECT strftime('%w',draw_date) weekday_sun0, draw_time,
                       COALESCE(NULLIF(TRIM(banca),''),'[VAZIA]') banca,
                       COUNT(*) observacoes
                FROM observations GROUP BY 1,2,3 ORDER BY 1,2,3""")
            if "raw_sources" in obj:
                out["sources"] = dicts(con, """
                    SELECT r.source_name fonte, COUNT(*) observacoes,
                           COUNT(DISTINCT o.draw_date||' '||o.draw_time) eventos,
                           COUNT(DISTINCT o.banca) bancas
                    FROM observations o JOIN raw_sources r ON r.id=o.raw_id
                    GROUP BY r.source_name ORDER BY observacoes DESC""")
        if {"position","grupo","draw_date","draw_time"}.issubset(c):
            view = "v_clean_results" if "v_clean_results" in obj else "observations"
            out["positions"] = dicts(con, """
                SELECT position premio, COUNT(*) observacoes,
                       COUNT(DISTINCT draw_date||' '||draw_time) eventos,
                       COUNT(DISTINCT grupo) grupos,
                       MIN(draw_date) primeira_data, MAX(draw_date) ultima_data
                FROM """ + view + " GROUP BY position ORDER BY position")
    if "v_clean_results" not in obj:
        out["warnings"].append("v_clean_results ausente; validar universo de resultados.")
    return out

def audit_lab(con):
    obj = objects(con)
    out = {"available": con is not None, "schema": {}, "predictions": [],
           "by_target": [], "legacy": [], "unscored_live": None,
           "orphan_outcomes": None, "warnings": []}
    if con is None:
        out["warnings"].append("lab.db não encontrado.")
        return out
    for name, typ in obj.items():
        out["schema"][name] = {"type": typ, "rows": con.execute(
            'SELECT COUNT(*) FROM "' + name.replace('"','""') + '"').fetchone()[0],
            "columns": cols(con, name)}
    if "preds" in obj:
        c = set(cols(con, "preds"))
        if {"mode","predictor","target","draw_date","draw_slot"}.issubset(c):
            join = "LEFT JOIN outcomes o ON o.pred_id=p.id" if "outcomes" in obj else ""
            scored = ", SUM(CASE WHEN o.pred_id IS NOT NULL THEN 1 ELSE 0 END) com_resultado" if join else ""
            out["predictions"] = dicts(con, """
                SELECT p.mode,p.predictor,p.target,p.draw_slot,COUNT(*) previsoes""" + scored + """
                FROM preds p """ + join + """
                GROUP BY p.mode,p.predictor,p.target,p.draw_slot
                ORDER BY p.mode,p.predictor,p.target,p.draw_slot""")
            out["by_target"] = dicts(con, """
                SELECT mode,target,COUNT(*) previsoes,
                       COUNT(DISTINCT draw_date||' '||draw_slot) eventos
                FROM preds GROUP BY mode,target ORDER BY mode,target""")
    if "preds_legacy" in obj:
        out["legacy"] = dicts(con, """
            SELECT target,COUNT(*) previsoes,
                   COUNT(DISTINCT draw_date||' '||draw_slot) eventos
            FROM preds_legacy GROUP BY target ORDER BY target""")
    if "outcomes" in obj and "preds" in obj:
        out["unscored_live"] = con.execute("""
            SELECT COUNT(*) FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id
            WHERE p.mode='LIVE' AND o.pred_id IS NULL""").fetchone()[0]
        out["orphan_outcomes"] = con.execute("""
            SELECT COUNT(*) FROM outcomes o LEFT JOIN preds p ON p.id=o.pred_id
            WHERE p.id IS NULL""").fetchone()[0]
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--store", default="data/store/data.db")
    ap.add_argument("--lab", default="data/lab/lab.db")
    ap.add_argument("--out", default="relatorios/auditoria_integracao")
    a = ap.parse_args()
    store, lab = open_ro(a.store), open_ro(a.lab)
    try:
        report = {"generated_at_utc": datetime.now(timezone.utc).isoformat(),
                  "store": audit_store(store), "lab": audit_lab(lab)}
    finally:
        if store: store.close()
        if lab: lab.close()
    base = Path(a.out)
    base.parent.mkdir(parents=True, exist_ok=True)
    jp, mp = base.with_suffix(".json"), base.with_suffix(".md")
    jp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Auditoria de integração histórica PT-RIO ORBIT", "",
             "Gerada em UTC: " + report["generated_at_utc"],
             "Modo somente leitura: nenhum banco foi alterado.", ""]
    for label, key in [("Resultados oficiais (data.db)","store"),("Previsões e avaliações (lab.db)","lab")]:
        section = report[key]
        lines += ["## " + label, "", "Disponível: " + str(section["available"]), ""]
        for name, info in section.get("schema",{}).items():
            lines.append("- " + name + " (" + info["type"] + "): " + str(info["rows"]) + " linhas")
        for warning in section.get("warnings",[]):
            lines.append("- ALERTA: " + warning)
        if key == "store":
            lines += ["", "### Fontes"]
            for r in section["sources"]:
                lines.append("- {fonte}: {observacoes} observações; {eventos} eventos".format(**r))
            lines += ["", "### Bancas (vazias preservadas)"]
            for r in section["bancas"]:
                lines.append("- {banca}: {observacoes} observações; {eventos} eventos".format(**r))
            lines.append("- Registros sem banca: " + str(section["empty_banca"]))
            lines += ["", "### Posições"]
            for r in section["positions"]:
                lines.append("- Prêmio {premio}: {observacoes} observações; {eventos} eventos; {primeira_data} a {ultima_data}".format(**r))
        else:
            lines += ["", "### Previsões por modo, estratégia, alvo e horário"]
            for r in section["predictions"]:
                lines.append("- {mode} / {predictor} / {target} / {draw_slot}: {previsoes}; com resultado {com_resultado}".format(**dict(r, com_resultado=r.get("com_resultado","n/d"))))
            lines += ["", "### Alvos por modo"]
            for r in section["by_target"]:
                lines.append("- {mode} / {target}: {previsoes} previsões em {eventos} eventos".format(**r))
            lines += ["", "### Histórico legado"]
            for r in section["legacy"]:
                lines.append("- {target}: {previsoes} previsões em {eventos} eventos".format(**r))
            lines.append("- Previsões LIVE sem resultado: " + str(section["unscored_live"]))
            lines.append("- Resultados órfãos: " + str(section["orphan_outcomes"]))
        lines.append("")
    lines += ["## Regras de interpretação", "",
              "- Banca vazia é pendência de classificação, nunca motivo automático para excluir dados.",
              "- Fonte, banca/modalidade e horário são dimensões diferentes.",
              "- G5 legado precisa respeitar o mapeamento histórico para TODOS.",
              "- LIVE e BACKTEST não podem ser somados como se fossem a mesma avaliação.",
              "- Ausência no painel não prova ausência na base."]
    mp.write_text("\\n".join(lines) + "\\n", encoding="utf-8")
    print("Auditoria concluída: " + str(jp) + " e " + str(mp))
    print("Bancos consultados em modo somente leitura.")

if __name__ == "__main__":
    main()
