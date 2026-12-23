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
    "FEDERAL_OFICIAL": "Federal · calendário da tabela histórica",
    "DESCONHECIDA": "Extração desconhecida / sem oficialidade comprovada",
    "NAO_CLASSIFICADA": "Ainda não classificada",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS universe_assignments(
  id INTEGER PRIMARY KEY,
  record_id INTEGER NOT NULL REFERENCES records(id),
  assignment_version INTEGER NOT NULL,
  supersedes_id INTEGER REFERENCES universe_assignments(id),
  universe_id TEXT NOT NULL CHECK(universe_id IN ('PT_RIO_REGULAR','FEDERAL_OFICIAL','DESCONHECIDA','NAO_CLASSIFICADA')),
  classification_status TEXT NOT NULL CHECK(classification_status IN ('PROVISORIA','AGUARDANDO_CONFERENCIA','CONFIRMADA','QUARENTENA')),
  basis TEXT NOT NULL,
  evidence_json TEXT NOT NULL,
  assigned_at TEXT NOT NULL,
  UNIQUE(record_id, assignment_version)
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
        con.execute(
          "INSERT OR IGNORE INTO sources(kind,label,source_path,sha256,imported_at,status,row_count,details_json) VALUES(?,?,?,?,?,?,?,?)",
          ("jsonl","Resultados Federal CAIXA",str(p.resolve()),digest,now_utc(),"IMPORTADO_PROVISORIO",len(rows),
           canonical({"authority":"CAIXA_PORTAL_LOTERIAS","contract":"API interna não documentada","rejected":len(rejected)})))
        source_id=con.execute("SELECT id FROM sources WHERE kind='jsonl' AND source_path=? AND sha256=?",
                              (str(p.resolve()),digest)).fetchone()[0]
        inserted=0
        for x in rows:
            key=f"{x['concurso']}:{x['posicao']}"
            payload=canonical(x)
            old=con.execute("SELECT payload_json FROM records WHERE domain='federal_caixa' AND record_key=? ORDER BY id LIMIT 1",(key,)).fetchone()
            if old:
                old_payload=json.loads(old["payload_json"])
                semantic_fields=("modalidade","concurso","data","posicao","bilhete","milhar","centena","dezena","grupo_derivado")
                if any(old_payload.get(field)!=x.get(field) for field in semantic_fields):
                    raise ValueError(f"conflito imutável no concurso {x['concurso']} posição {x['posicao']}")
                continue
            inserted+=con.execute(
              "INSERT INTO records(source_id,domain,record_key,event_at,payload_json) VALUES(?,?,?,?,?)",
              (source_id,"federal_caixa",key,str(x.get("data","")),payload)).rowcount
        stored_count=con.execute("SELECT COUNT(*) FROM records WHERE source_id=?",(source_id,)).fetchone()[0]
        con.execute("UPDATE sources SET row_count=? WHERE id=?",(stored_count,source_id))
        con.commit()
    return {"source_id":source_id,"sha256":digest,"valid_rows":len(rows),
            "inserted":inserted if rows else 0,"rejected":rejected,
            "status":"PROVISORIO_CAIXA_API" if rows else "SEM_REGISTROS_VALIDOS"}

def classify_records(con: sqlite3.Connection) -> dict:
    """Classifica apenas quando há evidência semântica explícita; demais ficam não classificados."""
    ensure_schema(con)
    counts={u:0 for u in UNIVERSES}
    existing={int(r[0]) for r in con.execute("SELECT DISTINCT record_id FROM universe_assignments")}
    rows=con.execute("""SELECT r.id,r.domain,r.payload_json,r.source_id,s.label source_label
      FROM records r JOIN sources s ON s.id=r.source_id
      WHERE r.domain IN ('v_clean_results','unknown_extraction','federal_caixa') ORDER BY r.id""").fetchall()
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
            federal_table=("FED" in str(row["source_label"]).upper()
                           and "DESCONHECIDA" in str(row["source_label"]).upper())
            date_value=p.get("data") or p.get("draw_date")
            position=p.get("posicao") or p.get("position")
            ticket=str(p.get("milhar") or "")
            explicit_calendar=str(p.get("calendario") or "").upper()
            if (federal_table and explicit_calendar=="EXCECAO_CALENDARIO"
                and date_value and str(position).isdigit() and int(position) in range(1,6)
                and len(ticket)==4 and ticket.isdigit()):
                universe="FEDERAL_OFICIAL"; status="PROVISORIA"
                basis="registro já existente na tabela Federal; classificação pelo marcador explícito de calendário e posição; não representa validação CAIXA"
                evidence.update({"source":p.get("source_name") or p.get("source"),
                    "data":date_value,"horario":p.get("hora") or p.get("horario"),
                    "posicao":position,"calendario":explicit_calendar,
                    "captured_file":p.get("captured_file")})
            else:
                universe="DESCONHECIDA"; status="QUARENTENA"
                basis="extração sem marcador de calendário Federal suficiente; mantida em quarentena"
                evidence.update({"source":p.get("source_name") or p.get("source"),"captured_file":p.get("captured_file")})
        elif domain=="federal_caixa" and p.get("modalidade")=="LOTERIA_FEDERAL_OFICIAL" and p.get("fonte_primaria")=="CAIXA_PORTAL_LOTERIAS":
            universe="FEDERAL_OFICIAL"; status="PROVISORIA"
            basis="payload CAIXA com concurso, prêmio e hash bruto; API interna não documentada, falta confronto independente com portal oficial"
            evidence.update({"concurso":p.get("concurso"),"posicao":p.get("posicao"),
                             "raw_sha256":p.get("raw_sha256"),"bilhete":p.get("bilhete")})
        con.execute("INSERT INTO universe_assignments(record_id,assignment_version,supersedes_id,universe_id,classification_status,basis,evidence_json,assigned_at) VALUES(?,1,NULL,?,?,?,?,?)",
                    (rid,universe,status,basis,canonical(evidence),now_utc()))
        counts[universe]+=1
    con.commit()
    return {"new_assignments":sum(counts.values()),"counts":counts,
            "total_records":len(rows),"already_classified":len(existing)}

def reclassify_record(con: sqlite3.Connection, record_id: int, universe_id: str,
                      classification_status: str, basis: str, evidence: dict | None = None) -> int:
    """Corrige classificação por nova versão, sem sobrescrever a atribuição anterior."""
    if universe_id not in UNIVERSES: raise ValueError("universo inválido")
    if classification_status not in ("PROVISORIA","AGUARDANDO_CONFERENCIA","CONFIRMADA","QUARENTENA"):
        raise ValueError("status de classificação inválido")
    ensure_schema(con)
    if not con.execute("SELECT 1 FROM records WHERE id=?",(int(record_id),)).fetchone():
        raise KeyError(f"registro inexistente: {record_id}")
    old=con.execute("SELECT id,assignment_version FROM universe_assignments WHERE record_id=? ORDER BY assignment_version DESC LIMIT 1",(int(record_id),)).fetchone()
    version=int(old["assignment_version"])+1 if old else 1
    cur=con.execute("INSERT INTO universe_assignments(record_id,assignment_version,supersedes_id,universe_id,classification_status,basis,evidence_json,assigned_at) VALUES(?,?,?,?,?,?,?,?)",
      (int(record_id),version,int(old["id"]) if old else None,universe_id,classification_status,basis,canonical(evidence or {}),now_utc()))
    con.commit()
    return int(cur.lastrowid)

def universe_summary(con: sqlite3.Connection) -> list[dict]:
    ensure_schema(con)
    out=[]
    for key,label in UNIVERSES.items():
        row=con.execute("""SELECT COUNT(*) total,
          SUM(classification_status='CONFIRMADA') confirmed,
          SUM(classification_status='PROVISORIA') provisional,
          SUM(classification_status='QUARENTENA') quarantined,
          SUM(classification_status='AGUARDANDO_CONFERENCIA') pending
          FROM universe_assignments a
          WHERE universe_id=? AND assignment_version=(
            SELECT MAX(b.assignment_version) FROM universe_assignments b WHERE b.record_id=a.record_id
          )""",(key,)).fetchone()
        out.append({"id":key,"label":label,"total":int(row["total"] or 0),
          "confirmed":int(row["confirmed"] or 0),"provisional":int(row["provisional"] or 0),
          "quarantined":int(row["quarantined"] or 0),"pending":int(row["pending"] or 0)})
    return out


WEEKDAYS_PT = ("segunda-feira","terça-feira","quarta-feira","quinta-feira","sexta-feira","sábado","domingo")

def federal_calendar_summary(con: sqlite3.Connection) -> dict:
    """Resume dias/horários Federal usando exclusivamente registros já importados."""
    ensure_schema(con)
    from datetime import datetime
    rows=con.execute("""SELECT r.payload_json FROM records r
      JOIN universe_assignments a ON a.record_id=r.id
      WHERE a.universe_id='FEDERAL_OFICIAL' AND a.assignment_version=(
        SELECT MAX(b.assignment_version) FROM universe_assignments b WHERE b.record_id=r.id)
      ORDER BY r.id""").fetchall()
    events={}
    slots={}
    no_time=0
    for row in rows:
        try: p=json.loads(row["payload_json"])
        except (TypeError,ValueError): continue
        raw_date=str(p.get("data") or p.get("draw_date") or "")
        dt=None
        for fmt in ("%d/%m/%Y","%Y-%m-%d"):
            try: dt=datetime.strptime(raw_date,fmt).date(); break
            except ValueError: pass
        if not dt: continue
        raw_time=str(p.get("hora") or p.get("horario") or "").strip()
        event=events.setdefault(dt.isoformat(),{"date":dt.isoformat(),"weekday":WEEKDAYS_PT[dt.weekday()],"times":set(),"positions":set()})
        pos=p.get("posicao") or p.get("position")
        if str(pos).isdigit(): event["positions"].add(int(pos))
        if raw_time:
            event["times"].add(raw_time)
            key=(dt.weekday(),raw_time)
            slots.setdefault(key,set()).add(dt.isoformat())
        else: no_time+=1
    slot_rows=[{"weekday":WEEKDAYS_PT[w],"time":t,"distinct_dates":len(ds),
                "dates":sorted(ds),"status":"RECORRENTE" if len(ds)>=2 else "EVIDÊNCIA ÚNICA"}
               for (w,t),ds in sorted(slots.items())]
    event_rows=[{"date":v["date"],"weekday":v["weekday"],"times":sorted(v["times"]),
                 "positions":sorted(v["positions"]),"complete_five_positions":v["positions"]=={1,2,3,4,5}}
                for _,v in sorted(events.items())]
    return {"records":len(rows),"events":event_rows,"weekday_time_slots":slot_rows,
            "date_only_records":no_time,
            "conclusion":"Sem recorrência demonstrada" if not slot_rows or not any(x["distinct_dates"]>=2 for x in slot_rows)
                         else "Slots recorrentes observados na própria tabela"}
