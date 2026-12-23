"""Núcleo independente da nova central PT-RIO ORBIT.

Importa fontes em modo somente leitura, registra hashes e preserva execuções
históricas por comparativo. Não altera bancos legados.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import sqlite3
import zipfile
from datetime import datetime, timezone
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
 ("calendar_slots", "Calendário e horários", "Cobertura, lacunas, bloqueios e resultados por horário.", "painel_inst.py"),
 ("legacy_deviations", "Desvios do estudo antigo", "G1 antigo ↔ G1 novo; G5 legado agregado ↔ TODOS novo.", "estudo_desvios.py"),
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

def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":"))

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
    source_path=source_path.resolve()
    if not source_path.is_file() or source_path.is_symlink():
        raise FileNotFoundError(f"Fonte SQLite ausente ou simbólica: {source_path}")
    digest=sha256_file(source_path)
    src=sqlite3.connect(f"file:{source_path}?mode=ro",uri=True)
    src.row_factory=sqlite3.Row
    inserted=0
    try:
        available=[r[0] for r in src.execute(
          "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        chosen=tables or available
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
    source_path=source_path.resolve()
    if not source_path.is_file() or source_path.is_symlink():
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
    p=evidence_path.resolve()
    if not p.is_file() or p.is_symlink(): raise FileNotFoundError(p)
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
          "SELECT id,version,started_at,sample_n,verdict,source_fingerprint FROM comparison_runs WHERE comparison_key=? ORDER BY version",
          (c["comparison_key"],))]
        comps.append(item)
    return {"sources":sources,"comparisons":comps,
            "records":con.execute("SELECT COUNT(*) FROM records").fetchone()[0],
            "evidence":con.execute("SELECT COUNT(*) FROM evidence").fetchone()[0]}
