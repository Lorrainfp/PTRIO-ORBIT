"""Núcleo independente da nova central PT-RIO ORBIT.

Importa fontes em modo somente leitura, registra hashes e preserva execuções
históricas por comparativo. Não altera bancos legados.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import json
import math
import os
import re
import sqlite3
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS sources(
  id INTEGER PRIMARY KEY, kind TEXT NOT NULL, label TEXT NOT NULL,
  source_path TEXT NOT NULL, sha256 TEXT NOT NULL, imported_at TEXT NOT NULL,
  status TEXT NOT NULL, row_count INTEGER NOT NULL DEFAULT 0,
  details_json TEXT NOT NULL DEFAULT '{}',
  UNIQUE(kind, source_path, sha256)
);
CREATE TABLE IF NOT EXISTS records(
  id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES sources(id),
  domain TEXT NOT NULL, record_key TEXT NOT NULL, event_at TEXT,
  payload_json TEXT NOT NULL,
  UNIQUE(source_id, domain, record_key)
);
CREATE INDEX IF NOT EXISTS idx_records_domain_event ON records(domain,event_at);
CREATE TABLE IF NOT EXISTS evidence(
  id INTEGER PRIMARY KEY, source_id INTEGER REFERENCES sources(id),
  evidence_type TEXT NOT NULL, label TEXT NOT NULL, original_path TEXT NOT NULL,
  sha256 TEXT NOT NULL, captured_at TEXT, transcription TEXT NOT NULL DEFAULT '',
  details_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS comparisons(
  comparison_key TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL,
  source_panel TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'PENDENTE',
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS comparison_runs(
  id INTEGER PRIMARY KEY, comparison_key TEXT NOT NULL REFERENCES comparisons(comparison_key),
  version INTEGER NOT NULL, started_at TEXT NOT NULL, source_fingerprint TEXT NOT NULL,
  sample_n INTEGER NOT NULL, result_json TEXT NOT NULL, verdict TEXT NOT NULL,
  UNIQUE(comparison_key, version)
);
CREATE TABLE IF NOT EXISTS comparison_history(
  id INTEGER PRIMARY KEY, run_id INTEGER NOT NULL REFERENCES comparison_runs(id),
  period_key TEXT NOT NULL, sample_n INTEGER NOT NULL, result_json TEXT NOT NULL,
  UNIQUE(run_id, period_key)
);
CREATE TABLE IF NOT EXISTS panel_snapshots(
  id INTEGER PRIMARY KEY, panel_key TEXT NOT NULL, captured_at TEXT NOT NULL,
  source_fingerprint TEXT NOT NULL, payload_json TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS records_no_update BEFORE UPDATE ON records
BEGIN SELECT RAISE(ABORT,'records are append-only'); END;
CREATE TRIGGER IF NOT EXISTS records_no_delete BEFORE DELETE ON records
BEGIN SELECT RAISE(ABORT,'records are append-only'); END;
CREATE TRIGGER IF NOT EXISTS runs_no_update BEFORE UPDATE ON comparison_runs
BEGIN SELECT RAISE(ABORT,'comparison_runs are append-only'); END;
CREATE TRIGGER IF NOT EXISTS runs_no_delete BEFORE DELETE ON comparison_runs
BEGIN SELECT RAISE(ABORT,'comparison_runs are append-only'); END;
CREATE TRIGGER IF NOT EXISTS history_no_update BEFORE UPDATE ON comparison_history
BEGIN SELECT RAISE(ABORT,'comparison_history is append-only'); END;
CREATE TRIGGER IF NOT EXISTS history_no_delete BEFORE DELETE ON comparison_history
BEGIN SELECT RAISE(ABORT,'comparison_history is append-only'); END;
"""

CATALOG = [
 ("positions_g1", "1º prêmio · G1", "Apuração e métricas exclusivas da primeira posição.", "painel_inst.py"),
 ("positions_g2", "2º prêmio · G2", "Apuração e métricas exclusivas da segunda posição.", "painel_inst.py"),
 ("positions_g3", "3º prêmio · G3", "Apuração e métricas exclusivas da terceira posição.", "painel_inst.py"),
 ("positions_g4", "4º prêmio · G4", "Apuração e métricas exclusivas da quarta posição.", "painel_inst.py"),
 ("positions_g5", "5º prêmio · G5", "Apuração e métricas exclusivas da quinta posição.", "painel_inst.py"),
 ("positions_todos", "Todos · agregado", "Agregado das posições válidas; legado G5 deve ser mapeado aqui.", "painel_inst.py"),
 ("strategy_performance", "Desempenho de estratégias", "Taxa, amostra, acaso, intervalos e diferenças por estratégia/alvo.", "painel_inst.py"),
 ("pairwise_comparator", "Comparador pareado", "Comparações estritamente entre dois grupos por execução.", "painel_inst.py"),
 ("cooccurrence", "Coocorrência", "Histórico de pares, janelas e condições de ocorrência.", "painel_inst.py"),
 ("propagation", "Propagação", "Relações e transições temporais calculadas pelo laboratório.", "painel_inst.py"),
 ("frequency_rankings", "Frequência e rankings", "Frequência por posição, janela e grupo.", "painel_inst.py"),
 ("prediction_stability", "Estabilidade das previsões", "Conjuntos distintos e mudanças consecutivas por estratégia e alvo.", "painel_estudo.py"),
 ("prediction_calendar", "Calendário de previsões", "Taxa e cobertura por dia da semana, horário, semana e dia do mês.", "painel_inst.py"),
 ("strategy_overlap", "Sobreposição entre estratégias", "Jaccard por pares de estratégias no mesmo sorteio e alvo.", "painel_estudo.py"),
 ("h1_cohort", "H1 · coorte confirmatória", "Histórico da hipótese formalizada, sem previsões anteriores ao registro.", "painel_estudo.py"),
 ("data_quality", "Qualidade e cobertura", "Sorteios completos, parciais e posições válidas por período.", "painel_estudo.py"),
 ("uniformity_analysis", "Uniformidade dos grupos", "Qui-quadrado G1 e agregado em 25 categorias equiprováveis.", "pacote_0048.py"),
 ("collection_health", "Saúde da coleta e rotina", "Execuções, logs, registros inválidos, frescor e lacunas candidatas.", "pacote_0048.py"),
 ("calendar_slots", "Calendário e horários", "Cobertura, lacunas, bloqueios e resultados por horário.", "painel_inst.py"),
 ("legacy_deviations", "Desvios do estudo antigo", "G1 antigo ↔ G1 novo; G5 legado agregado ↔ TODOS novo.", "estudo_desvios.py"),
 ("legacy_engine_transfer", "Transferência do motor antigo para o novo", "Comparação pareada das linhas preservadas antes/depois da migração semântica.", "ptrio_lab_migrate.py"),
 ("predictions_live", "Previsões LIVE", "Somente previsões pré-registradas antes do evento.", "ptrio_lab.py"),
 ("predictions_backtest", "Reconstrução BACKTEST", "Walk-forward retroativo, separado de LIVE.", "ptrio_lab.py"),
 ("forensic_audit", "Auditoria forense", "Divergências, quarentena, origem e integridade dos registros.", "forense.py"),
]

def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def _json_default(value: Any):
    if isinstance(value, bytes):
        return {"__bytes_base64__":base64.b64encode(value).decode("ascii")}
    return str(value)

def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=_json_default, separators=(",", ":"))

def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    for key, title, desc, panel in CATALOG:
        con.execute(
          "INSERT OR IGNORE INTO comparisons(comparison_key,title,description,source_panel,created_at) VALUES(?,?,?,?,?)",
          (key,title,desc,panel,now_utc()))
    con.commit()
    return con

def _source(con, kind: str, label: str, path: Path, digest: str, status: str,
            row_count: int, details: dict) -> int:
    con.execute(
      "INSERT OR IGNORE INTO sources(kind,label,source_path,sha256,imported_at,status,row_count,details_json) VALUES(?,?,?,?,?,?,?,?)",
      (kind,label,str(path),digest,now_utc(),status,row_count,canonical(details)))
    row=con.execute("SELECT id FROM sources WHERE kind=? AND source_path=? AND sha256=?",
                    (kind,str(path),digest)).fetchone()
    return int(row["id"])

def import_sqlite(target: sqlite3.Connection, source_path: Path, label: str,
                  tables: list[str] | None = None) -> dict:
    """Copia tabelas selecionadas como registros JSON; abre a origem read-only."""
    if source_path.is_symlink(): raise ValueError(f"Fonte simbólica recusada: {source_path}")
    source_path=source_path.resolve()
    if not source_path.is_file():
        raise FileNotFoundError(f"Fonte SQLite ausente ou simbólica: {source_path}")
    digest=sha256_file(source_path)
    src=sqlite3.connect(f"file:{source_path}?mode=ro",uri=True)
    src.row_factory=sqlite3.Row
    inserted=0
    try:
        objects=[(r[0],r[1]) for r in src.execute(
          "SELECT name,type FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        available=[name for name,_kind in objects]
        if tables is None:
            chosen=[name for name,kind in objects if kind=="table"]
            chosen += [name for name,kind in objects if kind=="view" and name=="v_clean_results"]
        else:
            chosen=list(tables)
        missing=sorted(set(chosen)-set(available))
        if missing:
            raise ValueError(f"Tabelas solicitadas ausentes em {source_path.name}: {missing}")
        sid=_source(target,"sqlite",label,source_path,digest,"IMPORTADO",0,{"tables":chosen})
        for table in chosen:
            safe=table.replace('"','""')
            cols=[r[1] for r in src.execute(f'PRAGMA table_info("{safe}")')]
            for index,row in enumerate(src.execute(f'SELECT * FROM "{safe}"')):
                payload={c:row[c] for c in cols}
                key=str(payload.get("id",payload.get("pred_id",index)))
                event_at=next((str(payload[k]) for k in ("draw_date","data","event_at","created_at")
                               if payload.get(k) is not None),None)
                cur=target.execute(
                  "INSERT OR IGNORE INTO records(source_id,domain,record_key,event_at,payload_json) VALUES(?,?,?,?,?)",
                  (sid,table,key,event_at,canonical(payload)))
                inserted+=cur.rowcount
        target.execute("UPDATE sources SET row_count=? WHERE id=?",(inserted,sid))
        target.commit()
        return {"source_id":sid,"sha256":digest,"tables":chosen,"inserted":inserted,"missing":[]}
    finally:
        src.close()

def import_csv(target: sqlite3.Connection, source_path: Path, label: str,
               domain: str, delimiter: str | None = None) -> dict:
    if source_path.is_symlink(): raise ValueError(f"Fonte simbólica recusada: {source_path}")
    source_path=source_path.resolve()
    if not source_path.is_file():
        raise FileNotFoundError(f"CSV ausente ou simbólico: {source_path}")
    digest=sha256_file(source_path)
    with source_path.open("r",encoding="utf-8-sig",newline="") as f:
        sample=f.read(4096); f.seek(0)
        sep=delimiter or (";" if sample.count(";")>sample.count(",") else ",")
        reader=csv.DictReader(f,delimiter=sep)
        if not reader.fieldnames: raise ValueError("CSV sem cabeçalho")
        rows=list(reader)
    sid=_source(target,"csv",label,source_path,digest,"IMPORTADO",0,{"columns":reader.fieldnames,"delimiter":sep})
    inserted=0
    for i,row in enumerate(rows,1):
        key=str(row.get("id") or row.get("ID") or row.get("concurso") or row.get("data") or i)
        event_at=next((str(row[k]) for k in ("data","date","draw_date") if row.get(k)),None)
        inserted+=target.execute(
          "INSERT OR IGNORE INTO records(source_id,domain,record_key,event_at,payload_json) VALUES(?,?,?,?,?)",
          (sid,domain,key,event_at,canonical(row))).rowcount
    target.execute("UPDATE sources SET row_count=? WHERE id=?",(inserted,sid))
    target.commit()
    return {"source_id":sid,"sha256":digest,"inserted":inserted,"columns":reader.fieldnames}

def register_evidence(target: sqlite3.Connection, evidence_path: Path, label: str,
                      evidence_type: str, captured_at: str | None = None,
                      transcription: str = "") -> dict:
    """Registra imagem/print sem alterar nem recomprimir o original."""
    if evidence_path.is_symlink(): raise ValueError(f"Evidência simbólica recusada: {evidence_path}")
    p=evidence_path.resolve()
    if not p.is_file(): raise FileNotFoundError(p)
    digest=sha256_file(p)
    sid=_source(target,"evidence",label,p,digest,"REFERENCIADO",1,{"type":evidence_type})
    cur=target.execute(
      "INSERT INTO evidence(source_id,evidence_type,label,original_path,sha256,captured_at,transcription) VALUES(?,?,?,?,?,?,?)",
      (sid,evidence_type,label,str(p),digest,captured_at,transcription))
    target.commit()
    return {"evidence_id":cur.lastrowid,"sha256":digest,"path":str(p)}

def add_comparison_run(con: sqlite3.Connection, key: str, result: dict,
                       periods: dict[str,dict], sample_n: int, verdict: str,
                       source_fingerprint: str) -> int:
    """Acrescenta uma versão e seus recortes temporais sem sobrescrever o passado."""
    if not con.execute("SELECT 1 FROM comparisons WHERE comparison_key=?",(key,)).fetchone():
        raise KeyError(f"Comparativo não cadastrado: {key}")
    version=con.execute("SELECT COALESCE(MAX(version),0)+1 FROM comparison_runs WHERE comparison_key=?",
                        (key,)).fetchone()[0]
    cur=con.execute(
      "INSERT INTO comparison_runs(comparison_key,version,started_at,source_fingerprint,sample_n,result_json,verdict) VALUES(?,?,?,?,?,?,?)",
      (key,version,now_utc(),source_fingerprint,int(sample_n),canonical(result),verdict))
    run_id=int(cur.lastrowid)
    for period,payload in sorted(periods.items()):
        con.execute("INSERT INTO comparison_history(run_id,period_key,sample_n,result_json) VALUES(?,?,?,?)",
                    (run_id,period,int(payload.get("sample_n",0)),canonical(payload)))
    con.commit()
    return run_id

def fingerprint_sources(con: sqlite3.Connection) -> str:
    rows=[tuple(r) for r in con.execute("SELECT kind,source_path,sha256 FROM sources ORDER BY kind,source_path,sha256")]
    return hashlib.sha256(canonical(rows).encode()).hexdigest()

def inventory(con: sqlite3.Connection) -> dict:
    sources=[dict(r) for r in con.execute("SELECT * FROM sources ORDER BY imported_at,id")]
    comps=[]
    for c in con.execute("SELECT * FROM comparisons ORDER BY comparison_key"):
        item=dict(c)
        item["runs"]=[dict(r) for r in con.execute(
          "SELECT id,version,started_at,sample_n,verdict,source_fingerprint,result_json FROM comparison_runs WHERE comparison_key=? ORDER BY version",
          (c["comparison_key"],))]
        comps.append(item)
    return {"sources":sources,"comparisons":comps,
            "records":con.execute("SELECT COUNT(*) FROM records").fetchone()[0],
            "evidence":con.execute("SELECT COUNT(*) FROM evidence").fetchone()[0],
            "snapshots":con.execute("SELECT COUNT(*) FROM panel_snapshots").fetchone()[0]}


def import_xlsx(target: sqlite3.Connection, source_path: Path, label: str) -> dict:
    """Importa cada aba e normaliza resultados quando os cinco campos são reconhecidos."""
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise RuntimeError("Para XLSX, instale openpyxl no ambiente de execução.") from exc
    import unicodedata
    if source_path.is_symlink(): raise ValueError(f"Fonte simbólica recusada: {source_path}")
    p=source_path.resolve()
    if not p.is_file(): raise FileNotFoundError(p)
    digest=sha256_file(p); wb=load_workbook(p,read_only=True,data_only=True)
    inserted=0; normalized=0; sheets=[]
    aliases={
      "draw_date":{"draw_date","data","date","data_sorteio"},
      "draw_time":{"draw_time","horario","hora","time","horario_sorteio","hora_sorteio"},
      "position":{"position","posicao","premio","ordem","posicao_premio"},
      "milhar":{"milhar","numero","resultado","number","numero_sorteado"},
      "grupo":{"grupo","group","bicho","grupo_bicho"}}
    def norm(v):
        return "".join(ch for ch in unicodedata.normalize("NFKD",str(v or "").strip().lower())
                       if not unicodedata.combining(ch)).replace(" ","_")
    try:
        for ws in wb.worksheets:
            rows=ws.iter_rows(values_only=True); header=next(rows,None)
            if not header: continue
            columns=[str(v).strip() if v is not None else f"col_{i+1}" for i,v in enumerate(header)]
            mapping={}
            for idx,col in enumerate(columns):
                key=norm(col)
                for field,names in aliases.items():
                    if key in names and field not in mapping: mapping[field]=idx
            has_draw=all(k in mapping for k in aliases)
            sid=_source(target,"xlsx",label,p,digest,"IMPORTADO",0,
                        {"sheet":ws.title,"columns":columns,"normalized_results":has_draw})
            count=0; norm_count=0
            for i,values in enumerate(rows,1):
                if not any(v is not None for v in values): continue
                payload={columns[j]:values[j] if j<len(values) else None for j in range(len(columns))}
                key=f"{ws.title}:{i}"
                event_at=next((str(payload[k]) for k in ("data","date","draw_date") if payload.get(k) is not None),None)
                count+=target.execute(
                  "INSERT OR IGNORE INTO records(source_id,domain,record_key,event_at,payload_json) VALUES(?,?,?,?,?)",
                  (sid,f"xlsx:{ws.title}",key,event_at,canonical(payload))).rowcount
                if has_draw:
                    draw={field:values[idx] if idx<len(values) else None for field,idx in mapping.items()}
                    if all(v is not None for v in draw.values()):
                        norm_count+=target.execute(
                          "INSERT OR IGNORE INTO records(source_id,domain,record_key,event_at,payload_json) VALUES(?,?,?,?,?)",
                          (sid,"v_clean_results",key,str(draw["draw_date"]),canonical(draw))).rowcount
            target.execute("UPDATE sources SET row_count=row_count+? WHERE id=?",(count,sid))
            inserted+=count; normalized+=norm_count
            sheets.append({"sheet":ws.title,"rows":count,"normalized_result_rows":norm_count,
                           "columns":columns,"recognized_result_schema":has_draw})
        target.commit()
    finally: wb.close()
    return {"sha256":digest,"inserted":inserted,"normalized_result_rows":normalized,"sheets":sheets}

def calculate_lab_history(con: sqlite3.Connection) -> dict:
    """Reconstrói desempenho de cada alvo/estratégia a partir de preds + outcomes importados."""
    pred_rows=con.execute("SELECT payload_json FROM records WHERE domain='preds'").fetchall()
    outcome_rows=con.execute("SELECT payload_json FROM records WHERE domain='outcomes'").fetchall()
    if not pred_rows or not outcome_rows:
        return {"status":"SEM_DADOS","predictions":len(pred_rows),"outcomes":len(outcome_rows),"runs":0}
    outcomes={}
    for row in outcome_rows:
        o=json.loads(row["payload_json"])
        outcomes[str(o.get("pred_id"))]=o
    groups={}
    for row in pred_rows:
        p=json.loads(row["payload_json"])
        outcome=outcomes.get(str(p.get("id")))
        if not outcome or outcome.get("hit") is None: continue
        target=str(p.get("target")); mode=str(p.get("mode")); predictor=str(p.get("predictor"))
        if target not in ("G1","G2","G3","G4","G5","TODOS") or mode not in ("LIVE","BACKTEST"): continue
        try:
            hit=int(outcome["hit"])
            actual=json.loads(outcome["actual"]) if isinstance(outcome["actual"],str) else outcome["actual"]
            exposure=len(actual) if target=="TODOS" else 5
            chance=1-(1-3/25)**exposure if target=="TODOS" else 3/25
        except (ValueError,TypeError,KeyError): continue
        key=(mode,target,predictor)
        date=str(p.get("draw_date") or "")
        period=date[:7] if len(date)>=7 else "SEM_DATA"
        groups.setdefault(key,[]).append({"hit":hit,"chance":chance,"period":period,"date":date})
    fingerprint=fingerprint_sources(con)
    total_runs=0
    for (mode,target,predictor),obs in sorted(groups.items()):
        n=len(obs); hits=sum(x["hit"] for x in obs); expected=sum(x["chance"] for x in obs)
        result={"mode":mode,"target":target,"predictor":predictor,"n":n,"hits":hits,
                "rate":hits/n,"expected_hits":expected,"chance_mean":expected/n,
                "delta_pp":100*(hits-expected)/n}
        periods={}
        by_period={}
        for x in obs: by_period.setdefault(x["period"],[]).append(x)
        for period,items in by_period.items():
            pn=len(items); ph=sum(x["hit"] for x in items); pe=sum(x["chance"] for x in items)
            periods[period]={"sample_n":pn,"hits":ph,"rate":ph/pn,"expected_hits":pe,
                             "chance_mean":pe/pn,"delta_pp":100*(ph-pe)/pn}
        safe_predictor="".join(ch.lower() if ch.isalnum() else "_" for ch in predictor).strip("_")
        key=f"{mode.lower()}_{target.lower()}_{safe_predictor}"
        title=f"{mode} · {target} · {predictor}"
        con.execute(
          "INSERT OR IGNORE INTO comparisons(comparison_key,title,description,source_panel,status,created_at) VALUES(?,?,?,?,?,?)",
          (key,title,f"Histórico independente de {mode} para {target} usando {predictor}.",
           "livro-razão do motor","PENDENTE",now_utc()))
        add_comparison_run(con,key,result,periods,n,
            "DESCRITIVO · não prova vantagem preditiva",fingerprint)
        total_runs+=1
    return {"status":"CALCULADO","groups":len(groups),"runs":total_runs,
            "observations":sum(len(v) for v in groups.values()),"source_fingerprint":fingerprint}


def _ensure_comparison(con, key, title, description, panel):
    con.execute("INSERT OR IGNORE INTO comparisons(comparison_key,title,description,source_panel,status,created_at) VALUES(?,?,?,?,?,?)",
                (key,title,description,panel,"PENDENTE",now_utc()))

def _monthly_top(items):
    counts={g:sum(1 for x in items if x[3]==g) for g in range(1,26)}
    n=len(items); top=max(counts.values()) if n else 0
    return {"sample_n":n,"top_group":next((g for g,v in counts.items() if v==top),None) if n else None,
            "top_count":top,"rate":top/n if n else None,"delta_pp":100*(top/n-.04) if n else None}

def calculate_store_history(con: sqlite3.Connection) -> dict:
    """Reconstrói os quadros históricos a partir da visão limpa já importada."""
    raw=con.execute("SELECT payload_json FROM records WHERE domain='v_clean_results' ORDER BY event_at,record_key").fetchall()
    if not raw:
        return {"status":"SEM_BASE_LIMPA","rows":0,"runs":0}
    slots={}
    for item in raw:
        p=json.loads(item["payload_json"])
        try:
            day=str(p.get("draw_date") or p.get("data") or "")
            slot=str(p.get("draw_time") or p.get("horario") or p.get("hora") or "")
            pos_text=str(p.get("position") or p.get("posicao") or "").strip()
            pos_match=re.search(r"\d+",pos_text)
            if not pos_match: continue
            pos=int(pos_match.group(0))
            group=int(p.get("grupo"))
            milhar=str(p.get("milhar") or "").zfill(4)
            if pos not in range(1,6) or group not in range(1,26) or milhar=="0000" or len(day)<7: continue
        except (TypeError,ValueError): continue
        slots.setdefault((day,slot),{}).setdefault(pos,[]).append((milhar,group))
    valid=[]
    for (day,slot),positions in sorted(slots.items()):
        for pos,values in positions.items():
            unique_m={x[0] for x in values}; unique_g={x[1] for x in values}
            if len(unique_m)==1 and len(unique_g)==1:
                valid.append((day,slot,pos,next(iter(unique_g))))
    fingerprint=fingerprint_sources(con); runs=0
    keys=sorted({(d,t) for d,t,_,_ in valid})
    keep=set(keys[-107:])
    for target,pos in [("G1",1),("G2",2),("G3",3),("G4",4),("G5",5),("TODOS",None)]:
        selected=[x for x in valid if (pos is None or x[2]==pos) and (x[0],x[1]) in keep]
        counts={g:0 for g in range(1,26)}
        by={}
        for day,slot,position,group in selected:
            counts[group]+=1
            month=day[:7]
            by.setdefault(month,[]).append(group)
        n=len(selected); top=max(counts.values()) if n else 0
        top_group=next((g for g,v in counts.items() if v==top),None) if n else None
        result={"target":target,"window_slots":len(keep),"n":n,"counts":counts,
                "top_group":top_group,"top_count":top,
                "top_rate":top/n if n else None,
                "uniform_reference":.04 if n else None,
                "top_delta_pp":100*(top/n-.04) if n else None}
        periods={}
        for month,values in by.items():
            cts={g:values.count(g) for g in range(1,26)}
            pn=len(values); mx=max(cts.values()) if pn else 0
            tg=next((g for g,v in cts.items() if v==mx),None)
            periods[month]={"sample_n":pn,"top_group":tg,"top_count":mx,
                            "rate":mx/pn if pn else None,
                            "delta_pp":100*(mx/pn-.04) if pn else None}
        key="positions_todos" if target=="TODOS" else f"positions_{target.lower()}"
        add_comparison_run(con,key,result,periods,n,"DESCRITIVO · frequência observada não é previsão",fingerprint)
        runs+=1
    # Cobertura por horário: registra quantas posições únicas foram observadas.
    by_month={}
    for (day,slot),positions in slots.items():
        valid_n=sum(1 for pos,values in positions.items()
                    if len({x[0] for x in values})==1 and len({x[1] for x in values})==1)
        by_month.setdefault(day[:7],[]).append(valid_n)
    periods={m:{"sample_n":len(v),"mean_positions":sum(v)/len(v),
                "complete_slots":sum(x==5 for x in v),"partial_slots":sum(0<x<5 for x in v)}
             for m,v in by_month.items()}
    nslots=sum(len(v) for v in by_month.values())
    add_comparison_run(con,"calendar_slots",{"slots":nslots,"valid_positions":len(valid),
        "complete_slots":sum(x==5 for v in by_month.values() for x in v),
        "partial_slots":sum(0<x<5 for v in by_month.values() for x in v)},
        periods,nslots,"COBERTURA · não preencher lacunas como ausência de evento",fingerprint)
    quality_periods={}
    for month,values in by_month.items():
        quality_periods[month]={"sample_n":len(values),"complete":sum(x==5 for x in values),
            "partial":sum(0<x<5 for x in values),"positions_valid":sum(values),
            "positions_missing":sum(5-x for x in values)}
    add_comparison_run(con,"data_quality",{"slots":nslots,
        "complete":sum(x==5 for v in by_month.values() for x in v),
        "partial":sum(0<x<5 for v in by_month.values() for x in v),
        "valid_positions":len(valid),
        "scope_note":"As tabelas brutas do banco do sistema são transferidas; o mapeamento semântico das divergências forenses permanece em validação separada."},
        quality_periods,nslots,"QUALIDADE PARCIAL · divergências exigem fonte forense bruta",fingerprint)
    runs+=1
    # Coocorrência: exatamente dois grupos por par dentro do mesmo horário.
    from itertools import combinations
    co={}
    events={}
    for (day,slot),positions in slots.items():
        groups=set(); good=True
        for pos in range(1,6):
            items=positions.get(pos,[])
            milhar_values={x[0] for x in items}; group_values={x[1] for x in items}
            if len(milhar_values)!=1 or len(group_values)!=1:
                good=False; break
            groups.add(next(iter(group_values)))
        if not good: continue
        events[(day,slot)]=groups
    for (day,slot),groups in events.items():
        for a,b in combinations(sorted(groups),2):
            co.setdefault((a,b),{}).setdefault(day[:7],0)
            co[(a,b)][day[:7]]+=1
    periods={}
    for month in sorted({m for v in co.values() for m in v}):
        counts=[v.get(month,0) for v in co.values()]
        periods[month]={"sample_n":sum(counts),"pairs_observed":sum(x>0 for x in counts),
                        "max_pair_count":max(counts) if counts else 0}
    add_comparison_run(con,"cooccurrence",{"pairs":len(co),"top_pairs":[
        {"groups":[a,b],"count":sum(v.values())} for (a,b),v in
        sorted(co.items(),key=lambda x:(-sum(x[1].values()),x[0]))[:25]]},
        periods,len(events),"DESCRITIVO · coocorrência não implica causalidade",fingerprint)
    runs+=2


    # Ranking de frequência: últimos 107 sorteios completos, como no painel legado.
    rank_result={}
    rank_periods={}
    rank_keys=set(sorted(events)[-107:])
    rank_valid=[x for x in valid if (x[0],x[1]) in rank_keys]
    for target,pos in [("G1",1),("G2",2),("G3",3),("G4",4),("G5",5),("TODOS",None)]:
        selected=[x for x in rank_valid if pos is None or x[2]==pos]
        counts={g:sum(1 for x in selected if x[3]==g) for g in range(1,26)}
        rank_result[target]=sorted([{"group":g,"count":n,"rate":n/len(selected) if selected else None}
                                    for g,n in counts.items()],key=lambda x:(-x["count"],x["group"]))
    all_months=sorted({x[0][:7] for x in rank_valid})
    for month in all_months:
        rank_periods[month]={"sample_n":sum(1 for x in rank_valid if x[0].startswith(month)),
          "targets":{tg:sorted([{"group":g,"count":sum(1 for x in rank_valid if x[0].startswith(month) and x[3]==g and (ps is None or x[2]==ps))}
            for g in range(1,26)],key=lambda x:(-x["count"],x["group"]))[:10]
            for tg,ps in [("G1",1),("G2",2),("G3",3),("G4",4),("G5",5),("TODOS",None)]}}
    add_comparison_run(con,"frequency_rankings",rank_result,rank_periods,len(valid),
        "DESCRITIVO · ranking de frequência passada",fingerprint)
    runs+=1

    # Comparador A x B: cada observação compara exatamente dois grupos no mesmo sorteio completo.
    complete=[]
    for (day,slot),positions in slots.items():
        values={}
        for pos,items in positions.items():
            ms={x[0] for x in items}; gs={x[1] for x in items}
            if len(ms)==1 and len(gs)==1: values[pos]=next(iter(gs))
        if set(values)=={1,2,3,4,5}:
            complete.append((day,slot,values))
    from itertools import combinations
    def pair_metrics(events,target):
        n=len(events); output=[]
        position=int(target[1]) if target!="TODOS" else None
        prepared=[]
        for day,slot,positions in events:
            if target=="TODOS":
                left=right=set(positions.values())
            else:
                left={positions[position]}
                right={g for p,g in positions.items() if p!=position}
            prepared.append((left,right))
        for a in range(1,26):
          for b in range(1,26):
            if a==b: continue
            ca=sum(a in left for left,right in prepared)
            cb=sum(b in right for left,right in prepared)
            both=sum(a in left and b in right for left,right in prepared)
            n10,n01,n00=ca-both,cb-both,n-ca-cb+both
            den=math.sqrt((both+n10)*(both+n01)*(n01+n00)*(n10+n00))
            phi=(both*n00-n10*n01)/den if den else None
            cond_a=both/ca if ca else None
            cond_not=(cb-both)/(n-ca) if n>ca else None
            delta=cond_a-cond_not if cond_a is not None and cond_not is not None else None
            output.append({"a":a,"b":b,"n":n,"a_count":ca,"b_count":cb,"both":both,
                "joint":both/n if n else None,"p_b_given_a":cond_a,
                "p_b_given_not_a":cond_not,"delta":delta,"phi":phi})
        return output
    targets=("G1","G2","G3","G4","G5","TODOS")
    pair_overall={t:pair_metrics(complete,t) for t in targets}
    pair_periods={}
    for month in sorted({d[:7] for d,_,_ in complete}):
        sample=[x for x in complete if x[0].startswith(month)]
        pair_periods[month]={"sample_n":len(sample),
            "targets":{t:pair_metrics(sample,t) for t in targets}}
    add_comparison_run(con,"pairwise_comparator",{"sample_n":len(complete),"targets":pair_overall},
        pair_periods,len(complete),"PARES ESTRITOS · cada linha contém somente A e B",fingerprint)
    runs+=1

    # O comparativo legado preserva os números transcritos como referência, sem fingir que são recálculo.
    current={}
    for target in ("G1","TODOS"):
        selected=[x for x in valid if (x[0],x[1]) in keep and (target=="TODOS" or x[2]==1)]
        counts={g:sum(1 for x in selected if x[3]==g) for g in range(1,26)}
        n=len(selected); top=max(counts.values()) if n else 0
        current[target]={"n":n,"top_group":next((g for g,v in counts.items() if v==top),None) if n else None,
                         "top_count":top,"top_rate":top/n if n else None,"uniform_expected":.04}
    legacy={"G1":{"uniform_n":116,"uniform_p":.66,"h1_n":25,"h1_hits":2,"h1_rate":.08,"chance":.12},
            "TODOS":{"uniform_n":580,"uniform_p":.27,"best_rate":.60,"best_p":.140}}
    add_comparison_run(con,"legacy_deviations",{"legacy_reference":legacy,"current_recalculation":current,
        "mapping":{"old_G1":"new_G1","old_G5_aggregate":"new_TODOS","new_G5":"no_legacy_baseline"}},
        {m:{"sample_n":sum(1 for x in valid if x[0].startswith(m)),
            "G1":_monthly_top([x for x in valid if x[0].startswith(m) and x[2]==1]),
            "TODOS":_monthly_top([x for x in valid if x[0].startswith(m)])}
         for m in all_months},len(valid),
        "REFERÊNCIA LEGADA TRANSCRITA · comparação atual recalculada separadamente",fingerprint)
    runs+=1

    return {"status":"CALCULADO","rows":len(raw),"valid_position_rows":len(valid),
            "draw_slots":len(slots),"runs":runs,"source_fingerprint":fingerprint}


def calculate_lab_auxiliary(con: sqlite3.Connection) -> dict:
    """Reconstrói estabilidade, sobreposição, coorte H1 e propagação do painel legado."""
    pred_rows=[json.loads(r["payload_json"]) for r in con.execute("SELECT payload_json FROM records WHERE domain='preds'")]
    out_rows=[json.loads(r["payload_json"]) for r in con.execute("SELECT payload_json FROM records WHERE domain='outcomes'")]
    outcomes={str(x.get("pred_id")):x for x in out_rows}
    fingerprint=fingerprint_sources(con); runs=0
    live=[]
    for p in pred_rows:
        if p.get("mode")!="LIVE": continue
        try: picks=sorted({int(x) for x in json.loads(p.get("picks","[]")) if 1<=int(x)<=25})
        except (ValueError,TypeError): continue
        live.append({**p,"pick_set":picks})
    # Estabilidade por estratégia/alvo, com série temporal mensal independente.
    stability={}; stability_periods={}
    buckets={}
    for p in live:
        buckets.setdefault((p.get("predictor"),p.get("target")),[]).append(p)
    for (predictor,target),seq in sorted(buckets.items()):
        seq.sort(key=lambda x:(str(x.get("draw_date")),str(x.get("draw_slot")),int(x.get("id",0))))
        stability[f"{predictor}|{target}"]={"n":len(seq),"unique_sets":len({tuple(x["pick_set"]) for x in seq}),
          "changes":sum(a["pick_set"]!=b["pick_set"] for a,b in zip(seq,seq[1:]))}
        for month in sorted({str(x.get("draw_date",""))[:7] for x in seq}):
            part=[x for x in seq if str(x.get("draw_date","")).startswith(month)]
            stability_periods.setdefault(month,{"sample_n":0,"series":{}})
            stability_periods[month]["sample_n"]+=len(part)
            stability_periods[month]["series"][f"{predictor}|{target}"]={
              "n":len(part),"unique_sets":len({tuple(x["pick_set"]) for x in part}),
              "changes":sum(a["pick_set"]!=b["pick_set"] for a,b in zip(part,part[1:]))}
    if stability:
        add_comparison_run(con,"prediction_stability",stability,stability_periods,
          sum(x["n"] for x in stability.values()),"DESCRITIVO · estabilidade não mede acerto",fingerprint); runs+=1
    # Sobreposição Jaccard: exatamente dois métodos em cada linha.
    slot_methods={}
    for p in live:
        key=(str(p.get("draw_date")),str(p.get("draw_slot")),str(p.get("target")))
        slot_methods.setdefault(key,{})[str(p.get("predictor"))]=set(p["pick_set"])
    overlap={}
    overlap_periods={}
    from itertools import combinations
    for (day,slot,target),methods in slot_methods.items():
        for a,b in combinations(sorted(methods),2):
            union=methods[a]|methods[b]
            score=len(methods[a]&methods[b])/len(union) if union else None
            if score is None: continue
            key=f"{target}|{a}|{b}"
            overlap.setdefault(key,[]).append(score)
            month=day[:7]
            overlap_periods.setdefault(month,{"sample_n":0,"pairs":{}})
            overlap_periods[month]["sample_n"]+=1
            overlap_periods[month]["pairs"].setdefault(key,[]).append(score)
    overlap_result={k:{"n":len(v),"mean_jaccard":sum(v)/len(v)} for k,v in overlap.items()}
    overlap_history={m:{"sample_n":v["sample_n"],"pairs":{k:{"n":len(vals),"mean_jaccard":sum(vals)/len(vals)}
                       for k,vals in v["pairs"].items()}} for m,v in overlap_periods.items()}
    if overlap_result:
        add_comparison_run(con,"strategy_overlap",overlap_result,overlap_history,
          sum(x["n"] for x in overlap_result.values()),"DESCRITIVO · similaridade de palpites não é vantagem",fingerprint); runs+=1
    # Coorte H1 formalizada: gap_v1/G1/k=3 apenas após o evento HIPOTESE.
    hypothesis=con.execute("SELECT MIN(CAST(json_extract(payload_json,'$.event_time') AS INTEGER)) FROM records WHERE domain='lab_log' AND json_extract(payload_json,'$.event')='HIPOTESE'").fetchone()[0]
    h1=[]
    for p in pred_rows:
        if hypothesis is None: break
        if p.get("mode")!="LIVE" or p.get("predictor")!="gap_v1" or p.get("target")!="G1" or int(p.get("k",0) or 0)!=3: continue
        try:
            if hypothesis is not None and int(p.get("created_at",0) or 0)<=int(hypothesis): continue
        except (ValueError,TypeError): continue
        o=outcomes.get(str(p.get("id")))
        if not o or o.get("hit") is None: continue
        h1.append((str(p.get("draw_date",""))[:7],int(o["hit"])))
    h1_periods={}
    for month in sorted({x[0] for x in h1}):
        vals=[x[1] for x in h1 if x[0]==month]; n=len(vals); hits=sum(vals)
        h1_periods[month]={"sample_n":n,"hits":hits,"rate":hits/n if n else None,
                           "chance":.12,"delta_pp":100*(hits/n-.12) if n else None}
    if h1:
        n=len(h1); hits=sum(x[1] for x in h1)
        add_comparison_run(con,"h1_cohort",{"n":n,"hits":hits,"rate":hits/n,"chance":.12,
          "delta_pp":100*(hits/n-.12),"hypothesis_event_time":hypothesis},
          h1_periods,n,"COORTE H1 · resultado descritivo; confirmar fora da amostra",fingerprint); runs+=1
    # Propagação: reprodução do método legado, quatro estratégias BACKTEST e k=3.
    predictors=("freq_all_v1","freq_recent20_v1","gap_v1","repeat_prev_v1")
    by_target={t:{} for t in ("G1","G2","G3","G4","G5","TODOS")}
    for p in pred_rows:
        if p.get("mode")!="BACKTEST" or p.get("k")!=3 or p.get("predictor") not in predictors or p.get("target") not in by_target: continue
        outcome=outcomes.get(str(p.get("id")))
        if not outcome: continue
        try:
            actual=json.loads(outcome.get("actual","[]")) if isinstance(outcome.get("actual"),str) else outcome.get("actual",[])
            pk=sorted({int(x) for x in json.loads(p.get("picks","[]")) if 1<=int(x)<=25})
        except (ValueError,TypeError): continue
        if len(pk)==3 and actual:
            key=(str(p.get("draw_date")),str(p.get("draw_slot")))
            slot=by_target[p["target"]].setdefault(key,{})
            slot[p["predictor"]]=pk
    def propagation_summary(events,size):
        if len(events)<size: return {"available":False,"n":len(events)}
        step=max(1,size//4); ends=list(range(size,len(events)+1,step))
        if not ends or ends[-1]!=len(events): ends.append(len(events))
        ends=ends[-12:]; profiles=[]; rankings=[]
        for end in ends:
            sample=events[end-size:end]; matrix={}
            for pred in predictors:
                freq=[0]*26
                for ev in sample:
                    for g in ev[pred]: freq[g]+=1
                rates=[freq[g]/len(sample) for g in range(1,26)]
                top=set(sorted(range(1,26),key=lambda g:(-rates[g-1],g))[:6])
                matrix[pred]={"rates":rates,"top":top}
            prof={}; rank=[]
            for g in range(1,26):
                vec=[matrix[pred]["rates"][g-1] for pred in predictors]
                strong=sum(g in matrix[pred]["top"] for pred in predictors)
                prof[g]=vec; rank.append({"id":g,"strong":strong,"total":sum(vec),
                                          "methods":[pred for pred in predictors if g in matrix[pred]["top"]]})
            rank.sort(key=lambda x:(-x["strong"],-x["total"],x["id"]))
            profiles.append(prof); rankings.append(rank)
        improved=tested=0
        for i in range(len(profiles)-1):
            before,after,rank=profiles[i],profiles[i+1],rankings[i]
            source,leader=rank[1]["id"],rank[0]["id"]
            d0=sum(abs(a-b) for a,b in zip(before[source],before[leader]))
            d1=sum(abs(a-b) for a,b in zip(after[source],before[leader]))
            tested+=1; improved+=int(d1<d0)
        latest=rankings[-1]
        return {"available":True,"used":size,"windows":len(profiles),
          "rank":latest[:10],"transition":{"improved":improved,"tested":tested,
          "rate":improved/tested if tested else None}}
    propagation={}; propagation_periods={}
    for target,slots in by_target.items():
        events=[]
        for (day,slot),methods in sorted(slots.items()):
            if set(methods)==set(predictors):
                events.append({"date":day,"slot":slot,**methods})
        target_result={"n":len(events),"windows":{}}
        for size in range(10,min(len(events),120)+1):
            target_result["windows"][str(size)]=propagation_summary(events,size)
        propagation[target]=target_result
        for month in sorted({x["date"][:7] for x in events}):
            prefix=[x for x in events if x["date"][:7]<=month]
            chosen=min(40,len(prefix))
            if chosen>=10:
                item=propagation_summary(prefix,chosen)
                propagation_periods.setdefault(month,{"sample_n":0,"targets":{}})
                propagation_periods[month]["sample_n"]+=len(prefix)
                propagation_periods[month]["targets"][target]={"n":len(prefix),"window":chosen,
                    "rank":item.get("rank",[])[:3],"transition":item.get("transition")}
    if any(x["n"] for x in propagation.values()):
        add_comparison_run(con,"propagation",{"predictors":list(predictors),"targets":propagation},
          propagation_periods,sum(x["n"] for x in propagation.values()),
          "RECONSTRUÇÃO DO MÉTODO LEGADO · associação descritiva, não causalidade",fingerprint); runs+=1

    # Calendário de previsões: reproduz os estratos do painel legado sem misturar modos.
    calendar_rows=[]
    for p in pred_rows:
        if p.get("mode") not in ("LIVE","BACKTEST") or p.get("target") not in ("G1","G2","G3","G4","G5","TODOS"): continue
        o=outcomes.get(str(p.get("id")))
        if not o or o.get("hit") is None: continue
        try:
            day=str(p.get("draw_date")); dt=__import__("datetime").date.fromisoformat(day)
            picks=json.loads(p.get("picks","[]")); actual=json.loads(o.get("actual","[]"))
            k=len({int(x) for x in picks if 1<=int(x)<=25})
            exposure=len(actual) if p.get("target")=="TODOS" else 1
            chance=1-(1-k/25)**exposure if p.get("target")=="TODOS" else k/25
            last_day=(__import__("datetime").date(dt.year+(dt.month==12),1 if dt.month==12 else dt.month+1,1)-__import__("datetime").timedelta(days=1)).day
            calendar_rows.append({"date":day,"month":day[:7],"slot":str(p.get("draw_slot")),
              "strategy":str(p.get("predictor"))+" "+str(p.get("target")),"target":str(p.get("target")),
              "mode":str(p.get("mode")),"hit":int(o["hit"]),"chance":chance,
              "weekday":(dt.weekday()+1)%7,"week":(dt.day-1)//7+1,
              "last_week":dt.day+7>last_day,"day":dt.day})
        except (ValueError,TypeError,KeyError): continue
    calendar_periods={}
    for month in sorted({x["month"] for x in calendar_rows}):
        items=[x for x in calendar_rows if x["month"]==month]
        n=len(items); hits=sum(x["hit"] for x in items); expected=sum(x["chance"] for x in items)
        cuts={}
        for x in items:
            dimensions={"weekday":x["weekday"],"slot":x["slot"],"week_of_month":x["week"],
                        "last_week":x["last_week"],"day_of_month":x["day"]}
            for dimension,value in dimensions.items():
                key=f"{x['mode']}|{x['strategy']}|{dimension}={value}"
                cuts.setdefault(key,[]).append(x)
        ranked=[]
        for key,vals in cuts.items():
            if len(vals)<8: continue
            cn=len(vals); ch=sum(x["hit"] for x in vals); ex=sum(x["chance"] for x in vals)
            ranked.append({"cut":key,"n":cn,"hits":ch,"rate":ch/cn,"chance":ex/cn,"delta_pp":100*(ch-ex)/cn})
        ranked.sort(key=lambda x:(-x["rate"],-x["n"],x["cut"]))
        calendar_periods[month]={"sample_n":n,"hits":hits,"rate":hits/n if n else None,
          "chance":expected/n if n else None,"cuts_n8":ranked[:20]}
    if calendar_rows:
        n=len(calendar_rows); hits=sum(x["hit"] for x in calendar_rows); expected=sum(x["chance"] for x in calendar_rows)
        add_comparison_run(con,"prediction_calendar",{"n":n,"hits":hits,"rate":hits/n,
          "chance":expected/n,"delta_pp":100*(hits-expected)/n,
          "dimensions":["mode","strategy","weekday","slot","week_of_month","last_week","day_of_month"]},
          calendar_periods,n,"EXPLORATÓRIO · cortes pós-selecionados precisam confirmação futura",fingerprint); runs+=1

    return {"status":"CALCULADO" if runs else "SEM_DADOS","runs":runs,
            "h1_n":len(h1),"stability_series":len(stability),"overlap_pairs":len(overlap),
            "propagation_targets":sum(x["n"]>0 for x in propagation.values())}

def register_panel_snapshot(target: sqlite3.Connection, panel_key: str, json_path: Path) -> dict:
    """Preserva uma exportação JSON de painel como snapshot imutável."""
    if json_path.is_symlink(): raise ValueError(f"Snapshot simbólico recusado: {json_path}")
    p=json_path.resolve()
    if not p.is_file(): raise FileNotFoundError(p)
    digest=sha256_file(p)
    payload=json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(payload,(dict,list)): raise ValueError("Snapshot do painel precisa ser objeto ou lista JSON.")
    cur=target.execute("INSERT INTO panel_snapshots(panel_key,captured_at,source_fingerprint,payload_json) VALUES(?,?,?,?)",
        (panel_key,now_utc(),digest,canonical(payload)))
    target.commit()
    return {"snapshot_id":cur.lastrowid,"panel_key":panel_key,"sha256":digest}

def register_raw_asset(target: sqlite3.Connection, raw_path: Path, label: str) -> dict:
    """Registra arquivo bruto do sistema por caminho, tamanho e hash, sem reescrevê-lo."""
    if raw_path.is_symlink(): raise ValueError(f"Arquivo bruto simbólico recusado: {raw_path}")
    p=raw_path.resolve()
    if not p.is_file(): raise FileNotFoundError(p)
    digest=sha256_file(p)
    sid=_source(target,"raw_asset",label,p,digest,"PRESERVADO",0,
                {"size_bytes":p.stat().st_size,"extension":p.suffix.lower()})
    target.commit()
    return {"source_id":sid,"path":str(p),"sha256":digest,"size_bytes":p.stat().st_size}

def import_jsonl(target: sqlite3.Connection, source_path: Path, label: str, domain: str) -> dict:
    """Importa JSONL preservando registros válidos e contabilizando linhas inválidas."""
    if source_path.is_symlink(): raise ValueError(f"JSONL simbólico recusado: {source_path}")
    p=source_path.resolve()
    if not p.is_file(): raise FileNotFoundError(p)
    digest=sha256_file(p); valid=[]; bad=0
    with p.open("r",encoding="utf-8") as f:
        for i,line in enumerate(f,1):
            if not line.strip(): continue
            try:
                value=json.loads(line)
                if not isinstance(value,dict): bad+=1; continue
                valid.append((i,value))
            except (ValueError,TypeError): bad+=1
    sid=_source(target,"jsonl",label,p,digest,"IMPORTADO",0,{"invalid_lines":bad})
    inserted=0
    for i,value in valid:
        key=str(value.get("id") or value.get("seq") or value.get("timestamp") or i)
        event_at=next((str(value[k]) for k in ("created_at","started_at","timestamp","time","event_time")
                       if value.get(k) is not None),None)
        inserted+=target.execute(
          "INSERT OR IGNORE INTO records(source_id,domain,record_key,event_at,payload_json) VALUES(?,?,?,?,?)",
          (sid,domain,key,event_at,canonical(value))).rowcount
    target.execute("UPDATE sources SET row_count=? WHERE id=?",(inserted,sid)); target.commit()
    return {"source_id":sid,"sha256":digest,"inserted":inserted,"invalid_lines":bad}

def _chi_square_25(counts):
    n=sum(counts)
    if n<=0: return {"n":0,"chi2":None,"df":24,"p":None}
    expected=n/25
    chi2=sum((x-expected)**2/expected for x in counts)
    z=chi2/2; term=1.0; total=1.0
    for i in range(1,12):
        term*=z/i; total+=term
    p=min(1.0,max(0.0,math.exp(-z)*total))
    return {"n":n,"chi2":chi2,"df":24,"p":p}

def calculate_operational_panels(con: sqlite3.Connection) -> dict:
    """Recria uniformidade e saúde da rotina a partir dos dados e logs transferidos."""
    raw=con.execute("SELECT payload_json FROM records WHERE domain='v_clean_results'").fetchall()
    slots={}
    for row in raw:
        p=json.loads(row["payload_json"])
        try:
            day=str(p.get("draw_date") or p.get("data") or "")
            slot=str(p.get("draw_time") or p.get("horario") or p.get("hora") or "")
            pos=int(str(p.get("position") or p.get("posicao") or "").replace("º","").replace("°",""))
            group=int(p.get("grupo")); milhar=str(p.get("milhar") or "").zfill(4)
            if pos in range(1,6) and group in range(1,26) and milhar!="0000":
                slots.setdefault((day,slot),{}).setdefault(pos,[]).append((milhar,group))
        except (ValueError,TypeError): continue
    complete=[]
    for key,positions in sorted(slots.items()):
        vals={}
        for pos,items in positions.items():
            if len({x[0] for x in items})==1 and len({x[1] for x in items})==1:
                vals[pos]=items[0][1]
        if set(vals)=={1,2,3,4,5}: complete.append((key,vals))
    def uniform(items):
        g1=[0]*25; all_groups=[0]*25
        for _,positions in items:
            g1[positions[1]-1]+=1
            for group in positions.values(): all_groups[group-1]+=1
        return {"draws":len(items),"g1":_chi_square_25(g1),"todos":_chi_square_25(all_groups)}
    periods={}
    for month in sorted({key[0][:7] for key,_ in complete}):
        items=[x for x in complete if x[0][0].startswith(month)]
        periods[month]={"sample_n":len(items),**uniform(items)}
    add_comparison_run(con,"uniformity_analysis",uniform(complete),periods,len(complete),
        "DESCRITIVO · compatibilidade com uniformidade não prova aleatoriedade nem previsão",
        fingerprint_sources(con))
    # Saúde dos logs operacionais e de coleta, com datas e duração somente quando explícitas.
    runs=[json.loads(r["payload_json"]) for r in con.execute("SELECT payload_json FROM records WHERE domain='runs'")]
    logs=[json.loads(r["payload_json"]) for r in con.execute("SELECT payload_json FROM records WHERE domain='collection_log'")]
    def stamp(value):
        try:
            if isinstance(value,(int,float)): return datetime.fromtimestamp(value,timezone.utc)
            return datetime.fromisoformat(str(value).replace("Z","+00:00")).astimezone(timezone.utc)
        except (ValueError,TypeError,OverflowError): return None
    monthly={}
    now=datetime.now(timezone.utc)
    for item in runs:
        dt=next((stamp(item.get(k)) for k in ("created_at","started_at","timestamp","time") if item.get(k) is not None),None)
        if dt is None: continue
        month=dt.strftime("%Y-%m"); m=monthly.setdefault(month,{"sample_n":0,"runs":0,"minutes":0.0})
        m["sample_n"]+=1; m["runs"]+=1
        duration=item.get("duration_minutes",item.get("minutes"))
        if duration is None and item.get("duration_seconds") is not None:
            duration=float(item["duration_seconds"])/60
        try: m["minutes"]+=max(0.0,float(duration or 0))
        except (ValueError,TypeError): pass
    invalid=sum(int(json.loads(r["details_json"]).get("invalid_lines",0))
                for r in con.execute("SELECT details_json FROM sources WHERE kind='jsonl'"))
    result={"runs":len(runs),"collection_log_records":len(logs),"invalid_jsonl_lines":invalid,
        "runs_last_24h":sum(1 for x in runs if any((dt:=stamp(x.get(k))) is not None and 0<=(now-dt).total_seconds()<=86400
          for k in ("created_at","started_at","timestamp","time"))),
        "latest_complete_draw":complete[-1][0][0]+" "+complete[-1][0][1] if complete else None,
        "complete_draws":len(complete),"partial_slots":sum(0<sum(1 for p,items in v.items() if len({x[0] for x in items})==1 and len({x[1] for x in items})==1)<5 for v in slots.values())}
    health_periods={m:{"sample_n":v["sample_n"],**v} for m,v in monthly.items()}
    add_comparison_run(con,"collection_health",result,health_periods,len(runs),
        "OPERACIONAL · minutos contam apenas durações explicitamente registradas",
        fingerprint_sources(con))
    return {"uniformity_draws":len(complete),"runs":len(runs),"collection_logs":len(logs),
            "invalid_jsonl_lines":invalid}

def calculate_legacy_engine_comparison(con: sqlite3.Connection) -> dict:
    """Compara o ledger legado com o atual por evento, estratégia e alvo compatível."""
    old_rows=[json.loads(r["payload_json"]) for r in con.execute("SELECT payload_json FROM records WHERE domain='preds_legacy'")]
    new_rows=[json.loads(r["payload_json"]) for r in con.execute("SELECT payload_json FROM records WHERE domain='preds'")]
    if not old_rows:
        return {"status":"SEM_LEDGER_LEGADO","paired":0,"runs":0}
    outcomes={str(x["pred_id"]):x for x in
      (json.loads(r["payload_json"]) for r in con.execute("SELECT payload_json FROM records WHERE domain='outcomes'"))}
    current={}
    for p in new_rows:
        key=(p.get("mode"),p.get("predictor"),p.get("k"),p.get("draw_date"),p.get("draw_slot"),p.get("target"))
        current[key]=p
    groups={}; missing=0; pending=0
    for old in old_rows:
        target_old=str(old.get("target"))
        target_new={"G1":"G1","G5":"TODOS"}.get(target_old)
        if target_new is None: continue
        key=(old.get("mode"),old.get("predictor"),old.get("k"),old.get("draw_date"),old.get("draw_slot"),target_new)
        new=current.get(key)
        if new is None:
            missing+=1; continue
        oo=outcomes.get(str(old.get("id"))); no=outcomes.get(str(new.get("id")))
        if not oo or not no or oo.get("hit") is None or no.get("hit") is None:
            pending+=1; continue
        try:
            old_picks=sorted({int(x) for x in json.loads(old.get("picks","[]"))})
            new_picks=sorted({int(x) for x in json.loads(new.get("picks","[]"))})
            old_hit=int(oo["hit"]); new_hit=int(no["hit"])
        except (ValueError,TypeError,KeyError): continue
        month=str(old.get("draw_date",""))[:7] or "SEM_DATA"
        key_group=(str(old.get("mode")),target_old,str(old.get("predictor")))
        groups.setdefault(key_group,[]).append({"month":month,"old_hit":old_hit,"new_hit":new_hit,
            "same_picks":old_picks==new_picks,"old_picks":old_picks,"new_picks":new_picks})
    result={}; periods={}
    for key,items in sorted(groups.items()):
        name="|".join(key); n=len(items); old_hits=sum(x["old_hit"] for x in items); new_hits=sum(x["new_hit"] for x in items)
        result[name]={"mode":key[0],"legacy_target":key[1],"new_target":"G1" if key[1]=="G1" else "TODOS",
          "predictor":key[2],"n_paired":n,"old_hits":old_hits,"new_hits":new_hits,
          "old_rate":old_hits/n,"new_rate":new_hits/n,"delta_pp":100*(new_hits-old_hits)/n,
          "same_picks":sum(x["same_picks"] for x in items)}
        for month in sorted({x["month"] for x in items}):
            vals=[x for x in items if x["month"]==month]; pn=len(vals)
            oh=sum(x["old_hit"] for x in vals); nh=sum(x["new_hit"] for x in vals)
            periods.setdefault(month,{"sample_n":0,"comparisons":{}})
            periods[month]["sample_n"]+=pn
            periods[month]["comparisons"][name]={"n_paired":pn,"old_hits":oh,"new_hits":nh,
              "old_rate":oh/pn,"new_rate":nh/pn,"delta_pp":100*(nh-oh)/pn,
              "same_picks":sum(x["same_picks"] for x in vals)}
    paired=sum(x["n_paired"] for x in result.values())
    add_comparison_run(con,"legacy_engine_transfer",{"comparisons":result,"paired":paired,
      "unmatched_old":missing,"pending_outcome":pending,
      "mapping":{"legacy_G1":"new_G1","legacy_G5_aggregate":"new_TODOS",
        "new_G5":"no_legacy_baseline","G2_G3_G4":"no_legacy_baseline"}},
      periods,paired,"PAREADO · não chamar cópia semântica de melhora estatística",
      fingerprint_sources(con))
    return {"status":"CALCULADO","paired":paired,"unmatched_old":missing,"pending":pending,"runs":1}


def calculate_forensic_audit(con: sqlite3.Connection, root: Path, raw_dir: Path | None = None) -> dict:
    """Recria auditoria de observações contra os HTMLs brutos, sem alterar a origem."""
    import re
    from collections import Counter, defaultdict
    base=root.resolve()
    raw_base=(raw_dir.resolve() if raw_dir else base)
    def rows(domain):
        return [json.loads(r["payload_json"]) for r in con.execute(
            "SELECT payload_json FROM records WHERE domain=?",(domain,))]
    raw_sources=rows("raw_sources"); observations=rows("observations")
    quarantined={int(x.get("observation_id")) for x in rows("quarantine") if x.get("observation_id") is not None}
    parse_stats={}
    for x in rows("parse_runs"):
        rid=x.get("raw_id")
        stat=parse_stats.setdefault(rid,{"runs":0,"ok":0,"rejected":0})
        stat["runs"]+=1; stat["ok"]+=int(x.get("rows_ok") or 0); stat["rejected"]+=int(x.get("rows_rejected") or 0)
    parse_by_id={x.get("id"):x for x in rows("parse_runs")}
    rejected=[]
    for x in rows("rejected_rows"):
        run=parse_by_id.get(x.get("run_id"),{})
        rejected.append({**x,"raw_id":run.get("raw_id"),"parser_name":run.get("parser_name"),
                         "parser_version":run.get("parser_version"),"run_at":run.get("run_at")})
    def captured(name):
        match=re.search(r"(20\d{6}T\d{6}Z)",str(name or ""))
        if not match:return None
        try:return datetime.strptime(match.group(1),"%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        except ValueError:return None
    def epoch(value):
        try:return datetime.fromtimestamp(int(value),timezone.utc)
        except (TypeError,ValueError,OverflowError,OSError):return None
    raw_info={}
    for raw in raw_sources:
        rel=str(raw.get("stored_rel") or "")
        candidate=(raw_base/Path(rel).name) if raw_dir else (base/rel)
        symlink=candidate.is_symlink()
        resolved=candidate.resolve() if not symlink else candidate
        exists=bool(not symlink and resolved.is_relative_to(base) and resolved.is_file())
        actual=None; text_value=None; read_error=None
        if exists:
            try:
                data=resolved.read_bytes(); actual=hashlib.sha256(data).hexdigest()
                text_value=data.decode("utf-8","replace")
            except Exception as exc:read_error=type(exc).__name__+": "+str(exc)
        raw_info[raw.get("id")]={"path":str(resolved),"exists":exists,"symlink":symlink,
          "actual":actual,"hash_ok":actual.lower()==str(raw.get("sha256") or "").lower() if actual else None,
          "text":text_value,"read_error":read_error}
    obs_by_raw=Counter(); groups=defaultdict(list); source_values=defaultdict(lambda:defaultdict(set))
    group_bad=html_missing=temporal_bad=quarantined_n=repeated=0
    normalized=[]
    for row in observations:
        x=dict(row); rid=x.get("raw_id"); obs_by_raw[rid]+=1
        milhar=str(x.get("milhar") or "").strip().zfill(4)
        x["milhar"]=milhar
        try:
            last=int(milhar[-2:]); calculated=25 if last==0 else ((last-1)//4)+1
        except (ValueError,TypeError):calculated=None
        x["grupo_calculado"]=calculated
        x["grupo_confere"]=calculated is not None and int(x.get("grupo") or -1)==calculated
        group_bad+=int(not x["grupo_confere"])
        raw=next((r for r in raw_sources if r.get("id")==rid),{})
        cap=captured(raw.get("original_name")); ing=epoch(raw.get("ingested_at"))
        evidence=cap or ing
        x["captured_at_utc"]=cap.isoformat() if cap else None
        x["ingested_at_utc"]=ing.isoformat() if ing else None
        x["is_quarantined"]=int(x.get("id") or x.get("observation_id") or -1) in quarantined
        quarantined_n+=int(x["is_quarantined"])
        temporal=False
        if cap:
            try:
                local=timezone(timedelta(hours=-3))
                capture_local=cap.astimezone(local)
                event=datetime.strptime(f"{x['draw_date']} {x['draw_time']}","%Y-%m-%d %H:%M").replace(tzinfo=local)
                temporal=capture_local<event
            except (KeyError,TypeError,ValueError):pass
        x["is_temporally_quarantined"]=temporal; temporal_bad+=int(temporal)
        info=raw_info.get(rid,{})
        if info.get("exists") and info.get("text") is not None:
            x["html_contains_milhar"]=bool(re.search(re.escape(milhar),info["text"]))
            html_missing+=int(not x["html_contains_milhar"])
        else:x["html_contains_milhar"]=None
        key=(x.get("banca"),x.get("draw_date"),x.get("draw_time"),int(x.get("position") or 0))
        groups[key].append(x)
        source_values[(raw.get("source_name"),key)][milhar].add(rid)
        normalized.append(x)
    events=[]
    for key,items in sorted(groups.items()):
        vals=defaultdict(list)
        for x in items:vals[x["milhar"]].append(x)
        ordered=sorted(items,key=lambda x:(x.get("captured_at_utc") or x.get("ingested_at_utc") or "",x.get("raw_id") or 0))
        events.append({"banca":key[0],"draw_date":key[1],"draw_time":key[2],"position":key[3],
          "distinct_values":sorted(vals),"distinct_value_count":len(vals),"capture_count":len(items),
          "distinct_source_count":len({x.get("source_name") for x in items}),
          "earliest_value":ordered[0]["milhar"] if ordered else None,
          "latest_value":ordered[-1]["milhar"] if ordered else None,
          "status":"DIVERGENCIA" if len(vals)>1 else "CONVERGENTE_NAS_COLETAS"})
        repeated+=max(0,len(items)-len(vals))
    conflicts=[]
    for (source,key),values in source_values.items():
        if len(values)>1:
            conflicts.append({"source_name":source,"banca":key[0],"draw_date":key[1],
              "draw_time":key[2],"position":key[3],"values":sorted(values)})
    raw_details=[]
    for raw in raw_sources:
        info=raw_info.get(raw.get("id"),{}); stats=parse_stats.get(raw.get("id"),{"runs":0,"ok":0,"rejected":0})
        raw_details.append({"raw_id":raw.get("id"),"source_name":raw.get("source_name"),
          "original_name":raw.get("original_name"),"stored_rel":raw.get("stored_rel"),
          "sha256_expected":raw.get("sha256"),"sha256_actual":info.get("actual"),
          "raw_exists":info.get("exists",False),"raw_symlink":info.get("symlink",False),
          "hash_ok":info.get("hash_ok"),"read_error":info.get("read_error"),
          "observation_count":obs_by_raw.get(raw.get("id"),0),
          "quarantined_observations":sum(1 for x in normalized if x.get("raw_id")==raw.get("id") and x["is_quarantined"]),
          "temporal_quarantined_observations":sum(1 for x in normalized if x.get("raw_id")==raw.get("id") and x["is_temporally_quarantined"]),
          "parse_runs":stats["runs"],"rows_ok":stats["ok"],"rows_rejected":stats["rejected"]})
    summary={"observations":len(observations),"quarantined_observations":quarantined_n,
      "temporal_quarantined_observations":temporal_bad,"events":len(events),
      "divergent_events":sum(x["distinct_value_count"]>1 for x in events),
      "same_source_conflicts":len(conflicts),"raw_files":len(raw_sources),
      "raw_missing_files":sum(not x["raw_exists"] and not x["raw_symlink"] for x in raw_details),
      "raw_symlink_files":sum(x["raw_symlink"] for x in raw_details),
      "raw_unreferenced_files":sum(x["observation_count"]==0 for x in raw_details),
      "raw_without_parse_run":sum(x["parse_runs"]==0 for x in raw_details),
      "raw_unparsed_ids":[x["raw_id"] for x in raw_details if x["parse_runs"]==0],
      "raw_parsed_zero_rows":sum(x["parse_runs"]>0 and x["rows_ok"]==0 for x in raw_details),
      "parse_rows_rejected":sum(x["rows_rejected"] for x in raw_details),
      "repeated_observations":repeated,"hash_mismatch_files":sum(x["hash_ok"] is False for x in raw_details),
      "milhar_not_found_observations":html_missing,"group_mismatch_observations":group_bad,
      "sources":sorted({str(x.get("source_name")) for x in raw_sources}),"read_only":True}
    monthly={}
    for event in events:
        month=str(event.get("draw_date") or "")[:7] or "SEM_DATA"
        v=monthly.setdefault(month,{"sample_n":0,"events":0,"divergent_events":0})
        v["sample_n"]+=event["capture_count"];v["events"]+=1
        v["divergent_events"]+=int(event["distinct_value_count"]>1)
    for month in monthly:
        month_obs=[x for x in normalized if str(x.get("draw_date") or "").startswith(month)]
        monthly[month].update({"quarantined":sum(x["is_quarantined"] for x in month_obs),
          "temporal_quarantined":sum(x["is_temporally_quarantined"] for x in month_obs),
          "group_mismatch":sum(not x["grupo_confere"] for x in month_obs)})
    add_comparison_run(con,"forensic_audit",{"summary":summary,"source_conflicts":conflicts,
      "raw_file_details":raw_details,"rejected_rows":rejected},monthly,len(observations),
      "FORENSE · divergências, quarentena e hashes são preservados; nada é normalizado automaticamente",
      fingerprint_sources(con))
    return {"status":"CALCULADO","summary":summary,"events":len(events),
            "source_conflicts":len(conflicts),"raw_files":len(raw_sources)}
