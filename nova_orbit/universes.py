"""Classificação explícita e isolada dos universos do PT-RIO ORBIT.

Nenhum registro é promovido a Federal oficial por nome de arquivo ou fonte de terceiro.
As atribuições são append-only; correções exigem nova versão de classificação.
"""
from __future__ import annotations
import json, sqlite3
from pathlib import Path
from .core import canonical, now_utc, sha256_file

UNIVERSES = {
    "PT_RIO_REGULAR": "PT-RIO regular",
    "FEDERAL_OFICIAL": "Loteria Federal oficial (CAIXA)",
    "DESCONHECIDA": "Extração desconhecida / sem oficialidade comprovada",
    "NAO_CLASSIFICADA": "Ainda não classificada",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS universe_assignments(
  id INTEGER PRIMARY KEY,
  record_id INTEGER NOT NULL REFERENCES records(id),
  universe_id TEXT NOT NULL CHECK(universe_id IN ('PT_RIO_REGULAR','FEDERAL_OFICIAL','DESCONHECIDA','NAO_CLASSIFICADA')),
  classification_status TEXT NOT NULL CHECK(classification_status IN ('PROVISORIA','AGUARDANDO_CONFERENCIA','CONFIRMADA','QUARENTENA')),
  basis TEXT NOT NULL,
  evidence_json TEXT NOT NULL,
  assigned_at TEXT NOT NULL,
  UNIQUE(record_id)
);
CREATE INDEX IF NOT EXISTS idx_universe_assignments_universe ON universe_assignments(universe_id,classification_status);
CREATE TRIGGER IF NOT EXISTS universe_assignments_no_update BEFORE UPDATE ON universe_assignments
BEGIN SELECT RAISE(ABORT,'universe_assignments são append-only'); END;
CREATE TRIGGER IF NOT EXISTS universe_assignments_no_delete BEFORE DELETE ON universe_assignments
BEGIN SELECT RAISE(ABORT,'universe_assignments são append-only'); END;
"""

def ensure_schema(con: sqlite3.Connection) -> None:
    con.executescript(SCHEMA)
    con.commit()

def import_federal_caixa_jsonl(con: sqlite3.Connection, path: Path) -> dict:
    """Importa somente linhas com assinatura semântica CAIXA; preserva bilhete integral."""
    p=Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError("Dataset CAIXA ausente, simbólico ou inválido.")
    digest=sha256_file(p)
    rows=[]; rejected=[]
    for line_no,line in enumerate(p.read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): continue
        try: x=json.loads(line)
        except ValueError:
            rejected.append({"line":line_no,"reason":"JSON inválido"}); continue
        ticket=str(x.get("bilhete",""))
        try:
            valid=(x.get("modalidade")=="LOTERIA_FEDERAL_OFICIAL"
              and x.get("fonte_primaria")=="CAIXA_PORTAL_LOTERIAS"
              and int(x.get("concurso",0))>0 and int(x.get("posicao",0)) in range(1,6)
              and len(ticket) in (5,6) and ticket.isdigit()
              and str(x.get("raw_sha256","")) and len(str(x.get("raw_sha256"))) == 64)
        except (TypeError,ValueError): valid=False
        if not valid:
            rejected.append({"line":line_no,"reason":"não atende ao contrato mínimo CAIXA"}); continue
        try:
            from datetime import datetime
            datetime.strptime(str(x.get("data","")), "%Y-%m-%d")
            dezena=int(ticket[-2:])
            grupo=25 if dezena==0 else (dezena-1)//4+1
            if int(x.get("grupo_derivado",0)) != grupo:
                raise ValueError("grupo derivado incompatível")
        except (TypeError,ValueError):
            rejected.append({"line":line_no,"reason":"data ou grupo derivado inválido"}); continue
        rows.append(x)
    grouped={}
    for x in rows: grouped.setdefault(int(x["concurso"]),[]).append(x)
    incomplete={n for n,items in grouped.items() if {int(v["posicao"]) for v in items}!={1,2,3,4,5} or len(items)!=5}
    if incomplete:
        rejected.extend({"contest":n,"reason":"concurso não contém exatamente cinco posições únicas"} for n in sorted(incomplete))
        rows=[x for x in rows if int(x["concurso"]) not in incomplete]
    source_id=None
    if rows:
        source_id=con.execute(
          "INSERT OR IGNORE INTO sources(kind,label,source_path,sha256,imported_at,status,row_count,details_json) VALUES(?,?,?,?,?,?,?,?)",
          ("jsonl","Resultados Federal CAIXA",str(p.resolve()),digest,now_utc(),"IMPORTADO_PROVISORIO",len(rows),
           canonical({"authority":"CAIXA_PORTAL_LOTERIAS","contract":"API interna não documentada","rejected":len(rejected)}))).lastrowid
        if not source_id:
            source_id=con.execute("SELECT id FROM sources WHERE kind='jsonl' AND source_path=? AND sha256=?",
                                  (str(p.resolve()),digest)).fetchone()[0]
        inserted=0
        for i,x in enumerate(rows,1):
            key=f"{x['concurso']}:{x['posicao']}"
            inserted+=con.execute(
              "INSERT OR IGNORE INTO records(source_id,domain,record_key,event_at,payload_json) VALUES(?,?,?,?,?)",
              (source_id,"federal_caixa",key,str(x.get("data","")),canonical(x))).rowcount
        con.execute("UPDATE sources SET row_count=? WHERE id=?",(inserted,source_id))
        con.commit()
    return {"source_id":source_id,"sha256":digest,"valid_rows":len(rows),
            "inserted":inserted if rows else 0,"rejected":rejected,
            "status":"PROVISORIO_CAIXA_API" if rows else "SEM_REGISTROS_VALIDOS"}

def classify_records(con: sqlite3.Connection) -> dict:
    """Classifica apenas quando há evidência semântica explícita; demais ficam não classificados."""
    ensure_schema(con)
    counts={u:0 for u in UNIVERSES}
    existing={int(r[0]) for r in con.execute("SELECT record_id FROM universe_assignments")}
    rows=con.execute("SELECT id,domain,payload_json,source_id FROM records ORDER BY id").fetchall()
    for row in rows:
        rid=int(row["id"])
        if rid in existing: continue
        try: p=json.loads(row["payload_json"])
        except (ValueError,TypeError): p={}
        domain=str(row["domain"])
        universe="NAO_CLASSIFICADA"; status="AGUARDANDO_CONFERENCIA"
        basis="sem evidência suficiente para identificar o universo"
        evidence={"domain":domain,"source_id":row["source_id"]}
        if domain=="v_clean_results" and str(p.get("banca","")).strip().upper()=="PT-RIO":
            universe="PT_RIO_REGULAR"; status="PROVISORIA"
            basis="campo banca=PT-RIO no registro legado; validar proveniência e calendário"
            evidence.update({"banca":p.get("banca"),"data":p.get("draw_date") or p.get("data"),
                             "horario":p.get("draw_time") or p.get("hora"),"posicao":p.get("position") or p.get("posicao")})
        elif domain=="unknown_extraction":
            universe="DESCONHECIDA"; status="QUARENTENA"
            basis="sidecar legado originado de coluna FED em fonte de terceiro; não comprova Loteria Federal oficial"
            evidence.update({"source":p.get("source_name") or p.get("source"),"captured_file":p.get("captured_file")})
        elif domain=="federal_caixa" and p.get("modalidade")=="LOTERIA_FEDERAL_OFICIAL" and p.get("fonte_primaria")=="CAIXA_PORTAL_LOTERIAS":
            universe="FEDERAL_OFICIAL"; status="PROVISORIA"
            basis="payload CAIXA com concurso, prêmio e hash bruto; API interna não documentada, falta confronto independente com portal oficial"
            evidence.update({"concurso":p.get("concurso"),"posicao":p.get("posicao"),
                             "raw_sha256":p.get("raw_sha256"),"bilhete":p.get("bilhete")})
        con.execute("INSERT INTO universe_assignments(record_id,universe_id,classification_status,basis,evidence_json,assigned_at) VALUES(?,?,?,?,?,?)",
                    (rid,universe,status,basis,canonical(evidence),now_utc()))
        counts[universe]+=1
    con.commit()
    return {"new_assignments":sum(counts.values()),"counts":counts,
            "total_records":len(rows),"already_classified":len(existing)}

def universe_summary(con: sqlite3.Connection) -> list[dict]:
    ensure_schema(con)
    out=[]
    for key,label in UNIVERSES.items():
        row=con.execute("SELECT COUNT(*) total, SUM(classification_status='CONFIRMADA') confirmed, SUM(classification_status='PROVISORIA') provisional, SUM(classification_status='QUARENTENA') quarantined, SUM(classification_status='AGUARDANDO_CONFERENCIA') pending FROM universe_assignments WHERE universe_id=?",(key,)).fetchone()
        out.append({"id":key,"label":label,"total":int(row["total"] or 0),
          "confirmed":int(row["confirmed"] or 0),"provisional":int(row["provisional"] or 0),
          "quarantined":int(row["quarantined"] or 0),"pending":int(row["pending"] or 0)})
    return out
