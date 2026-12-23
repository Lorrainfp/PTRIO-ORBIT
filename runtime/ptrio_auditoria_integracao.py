#!/usr/bin/env python3
"""Auditoria integrada e reclassificacao reversivel do PT-RIO ORBIT.

Padrao: somente leitura.
Aplicar classificacao derivada: --apply-mapping
Nunca sobrescreve observations.banca, resultados, fontes brutas ou previsoes.
"""
from __future__ import annotations
import argparse, hashlib, json, re, shutil, sqlite3
from datetime import datetime, timezone
from pathlib import Path

VERSION = "2.0.0"
MODALITY_PATTERNS = {
    "PTN": re.compile(r"(?<![A-Z0-9])PTN(?![A-Z0-9])"),
    "PT": re.compile(r"(?<![A-Z0-9])PT(?![A-Z0-9])"),
}

def utc_now():
    return datetime.now(timezone.utc).isoformat()

def open_db(path, readonly=True):
    p = Path(path)
    if not p.is_file() or p.is_symlink():
        return None
    if readonly:
        con = sqlite3.connect("file:" + str(p.resolve()) + "?mode=ro", uri=True)
    else:
        con = sqlite3.connect(str(p), timeout=30)
    con.row_factory = sqlite3.Row
    if readonly:
        con.execute("PRAGMA query_only=ON")
    else:
        con.execute("PRAGMA foreign_keys=ON")
    return con

def objects(con):
    return {r["name"]: r["type"] for r in con.execute(
        "SELECT name,type FROM sqlite_master WHERE type IN ('table','view')")} if con else {}

def columns(con, name):
    return [r["name"] for r in con.execute('PRAGMA table_info("' + name.replace('"','""') + '")')]

def rows(con, sql, args=()):
    return [dict(r) for r in con.execute(sql, args)]

def modality_evidence(source_name, original_name):
    # PT-RIO e PTRIO identificam o sistema, não a modalidade PT.
    raw = " ".join(str(x or "") for x in (source_name, original_name)).upper()
    raw = re.sub(r"PT[\s_-]*RIO", " ", raw)
    found = []
    if MODALITY_PATTERNS["PTN"].search(raw):
        found.append("PTN")
    without_ptn = MODALITY_PATTERNS["PTN"].sub(" ", raw)
    if MODALITY_PATTERNS["PT"].search(without_ptn):
        found.append("PT")
    found = sorted(set(found))
    if len(found) == 1:
        return found[0], "EVIDENCIA_NOME_ARQUIVO", raw.strip()
    if len(found) > 1:
        return "AMBIGUA", "EVIDENCIA_CONFLITANTE", raw.strip()
    return "NAO_IDENTIFICADA", "SEM_EVIDENCIA_EXPLICITA", raw.strip()

def sqlite_backup(path):
    src = sqlite3.connect(str(path))
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = Path(str(path) + ".pre_event_map_" + stamp + ".bak")
    if dest.exists():
        raise FileExistsError(dest)
    dst = sqlite3.connect(str(dest))
    try:
        src.backup(dst)
        dst.commit()
    finally:
        dst.close()
        src.close()
    h = hashlib.sha256(dest.read_bytes()).hexdigest()
    return str(dest), h

def apply_mapping(store_path):
    path = Path(store_path)
    if not path.is_file() or path.is_symlink():
        raise RuntimeError("data.db ausente ou caminho simbolico; cancelado.")
    backup_path, backup_sha = sqlite_backup(path)
    con = open_db(path, readonly=False)
    try:
        obj = objects(con)
        required = {"observations", "raw_sources"}
        if not required.issubset(obj):
            raise RuntimeError("Schema inesperado: observations/raw_sources ausentes.")
        con.execute("BEGIN IMMEDIATE")
        con.execute("""CREATE TABLE IF NOT EXISTS event_classification (
          observation_id INTEGER PRIMARY KEY REFERENCES observations(id),
          source_name TEXT NOT NULL,
          original_banca TEXT NOT NULL,
          banca_horario TEXT NOT NULL,
          modalidade TEXT NOT NULL,
          status TEXT NOT NULL,
          evidencia TEXT NOT NULL,
          classifier_version TEXT NOT NULL,
          classified_at_utc TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS event_classification_runs (
          id INTEGER PRIMARY KEY,
          classifier_version TEXT NOT NULL,
          executed_at_utc TEXT NOT NULL,
          backup_path TEXT NOT NULL,
          backup_sha256 TEXT NOT NULL,
          observations_classified INTEGER NOT NULL,
          modality_identified INTEGER NOT NULL,
          modality_pending INTEGER NOT NULL,
          modality_ambiguous INTEGER NOT NULL
        )""")
        con.execute("""CREATE INDEX IF NOT EXISTS idx_event_classification_slot
          ON event_classification(banca_horario, modalidade)""")
        stamp = utc_now()
        classified = identified = pending = ambiguous = 0
        q = con.execute("""
          SELECT o.id, o.banca, o.draw_time, r.source_name, r.original_name
          FROM observations o JOIN raw_sources r ON r.id=o.raw_id
          ORDER BY o.id
        """)
        batch = []
        for r in q:
            modality, status, evidence = modality_evidence(r["source_name"], r["original_name"])
            batch.append((r["id"], r["source_name"], r["banca"], r["draw_time"],
                          modality, status, evidence, VERSION, stamp))
            classified += 1
            if modality in ("PT", "PTN"): identified += 1
            elif modality == "AMBIGUA": ambiguous += 1
            else: pending += 1
        con.executemany("""INSERT INTO event_classification
          (observation_id,source_name,original_banca,banca_horario,modalidade,status,evidencia,
           classifier_version,classified_at_utc)
          VALUES(?,?,?,?,?,?,?,?,?)
          ON CONFLICT(observation_id) DO UPDATE SET
            source_name=excluded.source_name, original_banca=excluded.original_banca,
            banca_horario=excluded.banca_horario, modalidade=excluded.modalidade,
            status=excluded.status, evidencia=excluded.evidencia,
            classifier_version=excluded.classifier_version,
            classified_at_utc=excluded.classified_at_utc
        """, batch)
        con.execute("""CREATE VIEW IF NOT EXISTS v_event_classified AS
          SELECT o.*, c.source_name AS fonte_classificada,
                 c.original_banca AS banca_original,
                 c.banca_horario, c.modalidade, c.status AS status_classificacao
          FROM observations o JOIN event_classification c ON c.observation_id=o.id""")
        con.execute("""CREATE VIEW IF NOT EXISTS v_clean_results_classified AS
          SELECT v.* FROM v_event_classified v
          WHERE NOT EXISTS (SELECT 1 FROM quarantine q WHERE q.observation_id=v.id)
            AND NOT EXISTS (SELECT 1 FROM v_temporal_quarantine tq WHERE tq.observation_id=v.id)""")
        con.execute("""INSERT INTO event_classification_runs
          (classifier_version,executed_at_utc,backup_path,backup_sha256,
           observations_classified,modality_identified,modality_pending,modality_ambiguous)
          VALUES(?,?,?,?,?,?,?,?)""",
          (VERSION, stamp, backup_path, backup_sha, classified, identified, pending, ambiguous))
        con.commit()
        return {"status":"APLICADO", "backup":backup_path, "backup_sha256":backup_sha,
                "observations_classified":classified, "modality_identified":identified,
                "modality_pending":pending, "modality_ambiguous":ambiguous}
    except BaseException:
        if con.in_transaction:
            con.rollback()
        # O backup permanece para recuperacao e auditoria.
        raise
    finally:
        con.close()

def audit_store(con):
    out = {"available": con is not None, "schema": {}, "sources": [], "legacy_banca_field": [],
           "occurrences_by_slot": [], "occurrences_by_weekday_slot": [],
           "modalities": [], "positions": [], "quality": {}, "warnings": []}
    if con is None:
        out["warnings"].append("data.db ausente")
        return out
    obj = objects(con)
    for name, typ in obj.items():
        out["schema"][name] = {"type":typ, "rows":con.execute(
            'SELECT COUNT(*) FROM "'+name.replace('"','""')+'"').fetchone()[0],
            "columns":columns(con,name)}
    if not {"observations","raw_sources"}.issubset(obj):
        out["warnings"].append("Tabelas-base ausentes")
        return out
    out["sources"] = rows(con, """
      SELECT r.source_name fonte, COUNT(*) observacoes,
             COUNT(DISTINCT o.draw_date||' '||o.draw_time) eventos,
             COUNT(DISTINCT o.draw_time) horarios
      FROM observations o JOIN raw_sources r ON r.id=o.raw_id
      GROUP BY r.source_name ORDER BY observacoes DESC""")
    out["legacy_banca_field"] = rows(con, """
      SELECT COALESCE(NULLIF(TRIM(banca),''),'[VAZIA]') valor_original,
             COUNT(*) observacoes, COUNT(DISTINCT draw_date||' '||draw_time) eventos
      FROM observations GROUP BY 1 ORDER BY observacoes DESC""")
    clean = "v_clean_results" if "v_clean_results" in obj else "observations"
    out["occurrences_by_slot"] = rows(con, f"""
      SELECT draw_time horario, COUNT(*) observacoes,
             COUNT(DISTINCT draw_date||' '||draw_time) eventos,
             COUNT(DISTINCT draw_date) dias,
             COUNT(DISTINCT position) posicoes_presentes
      FROM {clean} GROUP BY draw_time ORDER BY draw_time""")
    out["occurrences_by_weekday_slot"] = rows(con, f"""
      SELECT strftime('%w',draw_date) weekday_sun0, draw_time horario,
             COUNT(*) observacoes,
             COUNT(DISTINCT draw_date||' '||draw_time) eventos
      FROM {clean} GROUP BY 1,2 ORDER BY 1,2""")
    out["positions"] = rows(con, f"""
      SELECT position premio, COUNT(*) observacoes,
             COUNT(DISTINCT draw_date||' '||draw_time) eventos,
             COUNT(DISTINCT grupo) grupos, MIN(draw_date) primeira_data,
             MAX(draw_date) ultima_data
      FROM {clean} GROUP BY position ORDER BY position""")
    if "event_classification" in obj:
        out["modalities"] = rows(con, """
          SELECT modalidade, status, COUNT(*) observacoes,
                 COUNT(DISTINCT banca_horario) horarios,
                 COUNT(DISTINCT source_name) fontes
          FROM event_classification GROUP BY modalidade,status ORDER BY modalidade""")
        out["occurrences_by_slot_modality"] = rows(con, """
          SELECT banca_horario horario, modalidade, status,
                 COUNT(*) observacoes,
                 COUNT(DISTINCT observation_id) registros
          FROM event_classification GROUP BY banca_horario,modalidade,status
          ORDER BY banca_horario,modalidade""")
    out["quality"] = {
      "raw_observations": con.execute("SELECT COUNT(*) FROM observations").fetchone()[0],
      "clean_observations": con.execute(f"SELECT COUNT(*) FROM {clean}").fetchone()[0],
      "empty_legacy_banca": con.execute("SELECT COUNT(*) FROM observations WHERE banca IS NULL OR TRIM(banca)=''").fetchone()[0],
      "quarantine": con.execute("SELECT COUNT(*) FROM quarantine").fetchone()[0] if "quarantine" in obj else None,
      "temporal_quarantine": con.execute("SELECT COUNT(*) FROM v_temporal_quarantine").fetchone()[0] if "v_temporal_quarantine" in obj else None
    }
    return out

def group_from_milhar(m):
    d = int(str(m)[-2:])
    return 25 if d == 0 else (d-1)//4+1

def audit_lab(con, store_con):
    out = {"available":con is not None, "schema":{}, "by_target":[], "strategy_coverage":[], "legacy":[],
           "unscored_live":0, "unscored_reasons":[], "unscored_breakdown":[], "safe_score_candidates":0,
           "orphan_outcomes":0, "warnings":[]}
    if con is None:
        out["warnings"].append("lab.db ausente")
        return out
    obj=objects(con)
    for name,typ in obj.items():
        out["schema"][name]={"type":typ,"rows":con.execute(
            'SELECT COUNT(*) FROM "'+name.replace('"','""')+'"').fetchone()[0],
            "columns":columns(con,name)}
    if "preds" not in obj:
        out["warnings"].append("preds ausente")
        return out
    out["by_target"]=rows(con,"""
      SELECT mode,target,COUNT(*) previsoes,
             COUNT(DISTINCT draw_date||' '||draw_slot) eventos
      FROM preds GROUP BY mode,target ORDER BY mode,target""")
    out["strategy_coverage"]=rows(con,"""
      SELECT mode,predictor,target,COUNT(*) previsoes,
             COUNT(DISTINCT draw_date||' '||draw_slot) eventos
      FROM preds GROUP BY mode,predictor,target ORDER BY mode,predictor,target""")
    if "preds_legacy" in obj:
        out["legacy"]=rows(con,"""
          SELECT CASE WHEN target='G5' THEN 'TODOS_LEGADO (G5 antigo agregado)' ELSE target END alvo_legado,
                 COUNT(*) previsoes,
                 COUNT(DISTINCT draw_date||' '||draw_slot) eventos
          FROM preds_legacy GROUP BY target ORDER BY target""")
    if "outcomes" not in obj:
        out["warnings"].append("outcomes ausente")
        return out
    out["orphan_outcomes"]=con.execute("""
      SELECT COUNT(*) FROM outcomes o LEFT JOIN preds p ON p.id=o.pred_id
      WHERE p.id IS NULL""").fetchone()[0]
    if store_con is None or "v_clean_results" not in objects(store_con):
        out["warnings"].append("Sem v_clean_results: nao e possivel revisar pendencias")
        return out
    # Replica exatamente a regra do load_draws: uma unica milhar distinta por posicao.
    ev={}
    for r in store_con.execute("""
      SELECT draw_date,draw_time,position,milhar FROM v_clean_results
      ORDER BY draw_date,draw_time,position,id"""):
        ev.setdefault((r["draw_date"],r["draw_time"]),{}).setdefault(r["position"],set()).add(r["milhar"])
    pending=rows(con,"""
      SELECT p.id,p.predictor,p.target,p.draw_date,p.draw_slot,p.picks
      FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id
      WHERE p.mode='LIVE' AND o.pred_id IS NULL ORDER BY p.id""")
    counts={}
    breakdown={}
    candidates=0
    potential_hits=0
    pos_index={"G1":1,"G2":2,"G3":3,"G4":4,"G5":5}
    for p in pending:
        event=ev.get((p["draw_date"],p["draw_slot"]))
        reason="EVENTO_AUSENTE"
        actual=[]
        if event is not None:
            if p["target"]=="TODOS":
                for pos in range(1,6):
                    vals=event.get(pos,set())
                    if len(vals)==1:
                        m=next(iter(vals))
                        if str(m).strip() not in ("","0000"):
                            actual.append(group_from_milhar(m))
                reason="SEM_POSICAO_VALIDA" if not actual else "RESULTADO_VALIDO"
            else:
                vals=event.get(pos_index.get(p["target"],-1),set())
                if len(vals)==0:
                    reason="POSICAO_AUSENTE"
                elif len(vals)>1:
                    reason="POSICAO_AMBIGUA"
                else:
                    m=next(iter(vals))
                    if str(m).strip() in ("","0000"):
                        reason="SEM_GRUPO_VALIDO"
                    else:
                        actual=[group_from_milhar(m)]
                        reason="RESULTADO_VALIDO"
        counts[reason]=counts.get(reason,0)+1
        key=(p["target"],p["draw_date"],p["draw_slot"],reason)
        item=breakdown.setdefault(key,{"alvo":p["target"],"data":p["draw_date"],
          "horario":p["draw_slot"],"motivo":reason,"previsoes":0,
          "candidatos_validos":0,"acertos_potenciais":0,"erros_potenciais":0,"estrategias":[]})
        item["previsoes"]+=1
        if p["predictor"] not in item["estrategias"]:
            item["estrategias"].append(p["predictor"])
        if reason=="RESULTADO_VALIDO":
            candidates+=1
            picks=json.loads(p["picks"])
            hit=any(g in picks for g in actual)
            item["candidatos_validos"]+=1
            if hit:
                potential_hits+=1
                item["acertos_potenciais"]+=1
            else:
                item["erros_potenciais"]+=1
    out["unscored_live"]=len(pending)
    out["safe_score_candidates"]=candidates
    out["potential_hits_if_scored"]=potential_hits
    out["unscored_reasons"]=[{"motivo":k,"previsoes":v} for k,v in sorted(counts.items())]
    out["unscored_breakdown"]=sorted(breakdown.values(),key=lambda x:(x["data"],x["horario"],x["alvo"],x["motivo"]))
    return out

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--store",default="data/store/data.db")
    ap.add_argument("--lab",default="data/lab/lab.db")
    ap.add_argument("--out",default="relatorios/auditoria_integracao")
    ap.add_argument("--apply-mapping",action="store_true",
                    help="cria backup e tabela derivada; nao altera observations nem resultados")
    a=ap.parse_args()
    applied=apply_mapping(a.store) if a.apply_mapping else None
    store=open_db(a.store,True); lab=open_db(a.lab,True)
    try:
        report={"version":VERSION,"generated_at_utc":utc_now(),"mapping_applied":applied,
                "store":audit_store(store),"lab":audit_lab(lab,store)}
    finally:
        if store: store.close()
        if lab: lab.close()
    base=Path(a.out); base.parent.mkdir(parents=True,exist_ok=True)
    jp,mp=base.with_suffix(".json"),base.with_suffix(".md")
    jp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    s,l=report["store"],report["lab"]
    lines=["# Auditoria integrada PT-RIO ORBIT", "",
      f"Versao: {VERSION}",f"Gerada UTC: {report['generated_at_utc']}","",
      "## Classificacao das ocorrencias","",
      "Fonte, horario da banca e modalidade sao dimensoes separadas.",
      "O campo observations.banca foi preservado como valor original; nao foi renomeado para modalidade.",
      ""]
    if applied:
        lines += [f"Mapeamento aplicado: {applied['observations_classified']} observacoes.",
          f"Backup: {applied['backup']}",f"SHA-256 backup: {applied['backup_sha256']}",
          f"Modalidades identificadas: {applied['modality_identified']}; pendentes: {applied['modality_pending']}; ambiguas: {applied['modality_ambiguous']}",""]
    lines += ["### Fontes"]
    for x in s["sources"]:
        lines.append(f"- {x['fonte']}: {x['observacoes']} observacoes; {x['eventos']} eventos; {x['horarios']} horarios")
    lines += ["","### Campo antigo banca (apenas valor original)"]
    for x in s["legacy_banca_field"]:
        lines.append(f"- {x['valor_original']}: {x['observacoes']} observacoes / {x['eventos']} eventos")
    lines += ["","### Ocorrencias por horario"]
    for x in s["occurrences_by_slot"]:
        lines.append(f"- {x['horario']}: {x['observacoes']} observacoes; {x['eventos']} eventos; {x['posicoes_presentes']} posicoes")
    lines += ["","### Modalidades classificadas"]
    for x in s.get("modalities",[]):
        lines.append(f"- {x['modalidade']} ({x['status']}): {x['observacoes']} observacoes")
    lines += ["","### Ocorrencias por horario e modalidade"]
    for x in s.get("occurrences_by_slot_modality",[]):
        lines.append(f"- {x['horario']} / {x['modalidade']} ({x['status']}): {x['observacoes']} observacoes")
    lines += ["","### Cobertura por dia da semana e horario"]
    for x in s["occurrences_by_weekday_slot"]:
        lines.append(f"- dia {x['weekday_sun0']} / {x['horario']}: {x['eventos']} eventos; {x['observacoes']} observacoes")
    lines += ["","### Revisao das LIVE sem resultado"]
    lines.append(f"- Pendentes: {l['unscored_live']}")
    lines.append(f"- Com resultado unico e valido para pontuacao: {l['safe_score_candidates']}")
    for x in l["unscored_reasons"]:
        lines.append(f"- {x['motivo']}: {x['previsoes']}")
    lines.append(f"- Acertos potenciais entre candidatos ainda sem outcome: {l.get('potential_hits_if_scored',0)}")
    lines += ["","### Pendencias detalhadas por data, horario e alvo"]
    for x in l["unscored_breakdown"]:
        lines.append(f"- {x['data']} {x['horario']} / {x['alvo']} / {x['motivo']}: {x['previsoes']} previsoes; estrategias: {', '.join(x['estrategias'])}; hits potenciais: {x['acertos_potenciais']}")
    lines += ["","### Cobertura por alvo"]
    for x in l["by_target"]:
        lines.append(f"- {x['mode']} {x['target']}: {x['previsoes']} previsoes / {x['eventos']} eventos")
    lines += ["","### Legado"]
    for x in l["legacy"]:
        lines.append(f"- {x['alvo_legado']}: {x['previsoes']} previsoes / {x['eventos']} eventos")
    lines += ["","### Regras de preservacao",
      "- Nenhuma observacao original, milhar, grupo, fonte ou previsao e sobrescrita.",
      "- A classificacao fica em tabela derivada e e reconstruivel; o backup e registrado no banco.",
      "- PT-RIO/PTRIO nao e inferido como modalidade PT.",
      "- PT/PTN so sao atribuídos quando aparecem explicitamente nos metadados do arquivo; demais casos ficam pendentes.",
      "- LIVE sem resultado so pode ser pontuada quando o mesmo algoritmo encontra uma unica milhar valida por posicao em v_clean_results.",
      "- BACKTEST e LIVE permanecem separados; G5 posicional e distinto de TODOS legado."]
    mp.write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("Auditoria:",jp)
    print("Relatorio:",mp)
    if applied:
        print("MAPEAMENTO APLICADO:",json.dumps(applied,ensure_ascii=False))
    print("Resumo: fontes=%d horarios=%d modalidades=%d pendentes_live=%d candidatos_pontuacao=%d" %
      (len(s["sources"]),len(s["occurrences_by_slot"]),len(s.get("modalities",[])),
       l["unscored_live"],l["safe_score_candidates"]))

if __name__=="__main__":
    main()
