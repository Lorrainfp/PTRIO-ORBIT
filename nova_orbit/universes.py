"""Classificação explícita e isolada dos universos do PT-RIO ORBIT.

Resultados Federais são reconhecidos pela modalidade e pela proveniência explícita do feed do jogo do bicho; fontes não comprovadas permanecem desconhecidas.
As atribuições são append-only; correções exigem nova versão de classificação.
"""
from __future__ import annotations
import json, sqlite3
from pathlib import Path
from .core import canonical, now_utc, sha256_file

UNIVERSES = {
    "PT_RIO_REGULAR": "PT-RIO regular",
    "FEDERAL_OFICIAL": "Jogo do Bicho · resultados derivados da Federal",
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
    """Importa resultados Federais com origem secundária explícita; preserva o bilhete quando fornecido."""
    p=Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError("Dataset Federal ausente, simbólico ou inválido.")
    digest=sha256_file(p)
    rows=[]; rejected=[]
    for line_no,line in enumerate(p.read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): continue
        try: x=json.loads(line)
        except ValueError:
            rejected.append({"line":line_no,"reason":"JSON inválido"}); continue
        ticket=str(x.get("bilhete") or x.get("milhar") or "")
        direct=x.get("fonte_primaria")=="CAIXA_PORTAL_LOTERIAS"
        secondary=(x.get("fonte_secundaria") in ("JOGOBICHOSORTE_CSV","WEB_RESULT_PAGES") and x.get("fonte_primaria")=="NAO_ACESSADA_DIRETAMENTE") or (x.get("fonte_secundaria")=="PTRIO_INF_BR" and x.get("fonte_primaria")=="PT_RIO_RESULT_PAGE")
        try:
            valid=((x.get("modalidade")=="LOTERIA_FEDERAL_OFICIAL" or (x.get("modalidade")=="FEDERAL_JOGO_BICHO" and secondary))
              and (direct or secondary)
              and int(x.get("concurso",0))>0 and int(x.get("posicao",0)) in range(1,6)
              and len(ticket) in (4,5,6) and ticket.isdigit()
              and str(x.get("raw_sha256","")) and len(str(x.get("raw_sha256"))) == 64)
        except (TypeError,ValueError): valid=False
        if not valid:
            rejected.append({"line":line_no,"reason":"não atende ao contrato mínimo Federal do PT-RIO"}); continue
        try:
            from datetime import datetime
            datetime.strptime(str(x.get("data","")), "%Y-%m-%d")
            milhar=str(x.get("milhar") or ticket[-4:]).zfill(4)
            if x.get("bilhete") and milhar != ticket[-4:].zfill(4):
                raise ValueError("milhar não corresponde aos quatro últimos dígitos do bilhete")
            dezena=int(milhar[-2:])
            grupo=25 if dezena==0 else (dezena-1)//4+1
            if int(x.get("grupo_derivado",0)) != grupo:
                raise ValueError("grupo derivado incompatível")
        except (TypeError,ValueError):
            rejected.append({"line":line_no,"reason":"data ou grupo derivado inválido"}); continue
        rows.append(x)
    grouped={}
    for x in rows:
        source_kind="CAIXA_DIRETO" if x.get("fonte_primaria")=="CAIXA_PORTAL_LOTERIAS" else str(x.get("fonte_secundaria"))
        grouped.setdefault((int(x["concurso"]),str(x.get("serie","SERIE_1")),source_kind),[]).append(x)
    incomplete={key for key,items in grouped.items() if {int(v["posicao"]) for v in items}!={1,2,3,4,5} or len(items)!=5}
    if incomplete:
        rejected.extend({"contest":key[0],"serie":key[1],"source":key[2],"reason":"série não contém exatamente cinco posições únicas"} for key in sorted(incomplete))
        rows=[x for x in rows if (int(x["concurso"]),str(x.get("serie","SERIE_1")),"CAIXA_DIRETO" if x.get("fonte_primaria")=="CAIXA_PORTAL_LOTERIAS" else str(x.get("fonte_secundaria"))) not in incomplete]
    source_id=None
    if rows:
        con.execute(
          "INSERT OR IGNORE INTO sources(kind,label,source_path,sha256,imported_at,status,row_count,details_json) VALUES(?,?,?,?,?,?,?,?)",
          ("jsonl","Resultados Federais publicados pelo PT-RIO",str(p.resolve()),digest,now_utc(),"IMPORTADO_PROVISORIO",len(rows),
           canonical({"authority":"Loteria Federal","primary_direct":any(x.get("fonte_primaria")=="CAIXA_PORTAL_LOTERIAS" for x in rows),"secondary_sources":sorted({x.get("fonte_secundaria") for x in rows if x.get("fonte_secundaria")}),"contract":"cinco prêmios G1–G5 observados na página do PT-RIO; publicação informativa provisória","rejected":len(rejected)})))
        source_id=con.execute("SELECT id FROM sources WHERE kind='jsonl' AND source_path=? AND sha256=?",
                              (str(p.resolve()),digest)).fetchone()[0]
        inserted=0
        for x in rows:
            source_kind="CAIXA_DIRETO" if x.get("fonte_primaria")=="CAIXA_PORTAL_LOTERIAS" else str(x.get("fonte_secundaria"))
            key=f"{x['concurso']}:{x.get('serie','SERIE_1')}:{x['posicao']}:{source_kind}"
            payload=canonical(x)
            old=con.execute("SELECT payload_json FROM records WHERE domain='federal_caixa' AND record_key=? ORDER BY id LIMIT 1",(key,)).fetchone()
            if old:
                old_payload=json.loads(old["payload_json"])
                immutable_fields=("modalidade","concurso","serie","posicao","bilhete","milhar","centena","dezena","grupo_derivado")
                if any(old_payload.get(field)!=x.get(field) for field in immutable_fields):
                    raise ValueError(f"conflito imutável no concurso {x['concurso']} posição {x['posicao']}")
                schedule_fields=("data","horario_oficial","horario_jogo_bicho","agenda_status","horario_source_url")
                if any(old_payload.get(field)!=x.get(field) for field in schedule_fields):
                    revision=canonical({field:x.get(field) for field in schedule_fields})
                    revision_key=f"{key}:CALENDARIO:{__import__('hashlib').sha256(revision.encode()).hexdigest()[:12]}"
                    exists=con.execute("SELECT 1 FROM records WHERE domain='federal_caixa' AND record_key=?",(revision_key,)).fetchone()
                    if not exists:
                        inserted+=con.execute(
                          "INSERT INTO records(source_id,domain,record_key,event_at,payload_json) VALUES(?,?,?,?,?)",
                          (source_id,"federal_caixa",revision_key,str(x.get("data","")),payload)).rowcount
                continue
            inserted+=con.execute(
              "INSERT INTO records(source_id,domain,record_key,event_at,payload_json) VALUES(?,?,?,?,?)",
              (source_id,"federal_caixa",key,str(x.get("data","")),payload)).rowcount
        stored_count=con.execute("SELECT COUNT(*) FROM records WHERE source_id=?",(source_id,)).fetchone()[0]
        con.execute("UPDATE sources SET row_count=? WHERE id=?",(stored_count,source_id))
        con.commit()
    return {"source_id":source_id,"sha256":digest,"valid_rows":len(rows),
            "inserted":inserted if rows else 0,"rejected":rejected,
            "status":"PROVISORIO_FONTE_FEDERAL" if rows else "SEM_REGISTROS_VALIDOS"}

def classify_records(con: sqlite3.Connection) -> dict:
    """Classifica apenas quando há evidência semântica explícita; demais ficam não classificados."""
    ensure_schema(con)
    counts={u:0 for u in UNIVERSES}
    existing={int(r[0]) for r in con.execute("SELECT DISTINCT record_id FROM universe_assignments")}
    rows=con.execute("SELECT id,domain,payload_json,source_id FROM records WHERE domain IN ('v_clean_results','unknown_extraction','federal_caixa') ORDER BY id").fetchall()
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
            universe="DESCONHECIDA"; status="PROVISORIA"
            basis="extração de terceiro mantida em índice próprio; não comprova resultado Federal e não é promovida automaticamente"
            evidence.update({"source":p.get("source_name") or p.get("source"),"captured_file":p.get("captured_file")})
        elif domain=="federal_caixa" and ((p.get("modalidade")=="FEDERAL_JOGO_BICHO" and p.get("fonte_primaria")=="PT_RIO_RESULT_PAGE" and p.get("fonte_secundaria")=="PTRIO_INF_BR") or (p.get("modalidade")=="LOTERIA_FEDERAL_OFICIAL" and (p.get("fonte_primaria")=="CAIXA_PORTAL_LOTERIAS" or p.get("fonte_secundaria") in ("JOGOBICHOSORTE_CSV","WEB_RESULT_PAGES")))):
            universe="FEDERAL_OFICIAL"; status="PROVISORIA"
            basis=("resultado publicado na página do PT-RIO; preservar origem e manter provisório até conferência independente")
            evidence.update({"concurso":p.get("concurso"),"serie":p.get("serie"),"posicao":p.get("posicao"),
                             "fonte_primaria":p.get("fonte_primaria"),"fonte_secundaria":p.get("fonte_secundaria"),"fonte_urls":p.get("fonte_urls"),"source_excerpt":p.get("source_excerpt"),"raw_capture_kind":p.get("raw_capture_kind"),
                             "raw_sha256":p.get("raw_sha256"),"bilhete":p.get("bilhete"),"milhar":p.get("milhar"),"horario_oficial":p.get("horario_oficial"),"horario_jogo_bicho":p.get("horario_jogo_bicho"),"dia_semana":p.get("dia_semana"),"dia_semana_validacao":p.get("dia_semana_validacao"),"agenda_status":p.get("agenda_status"),"horario_source_url":p.get("horario_source_url")})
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
