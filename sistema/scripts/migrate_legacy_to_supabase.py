#!/usr/bin/env python3
"""Idempotent import of preserved legacy PT-RIO evidence into Supabase.
Dry-run (no credentials) inventories and validates only; live import requires URL + service role.
"""
import os,sys,json,sqlite3,hashlib,urllib.request,urllib.parse,urllib.error
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2]
LEGACY=ROOT/"legado_orbit"
DATA_DB=LEGACY/"data/store/data.db"
LAB_DB=LEGACY/"data/lab/lab.db"
BASE=os.environ.get("SUPABASE_URL","").rstrip("/")
KEY=os.environ.get("SUPABASE_SERVICE_ROLE_KEY","")
DRY=not (BASE and KEY)
REPORT={"mode":"DRY_RUN" if DRY else "LIVE_IMPORT","raw_sources":0,"legacy_observations":0,"clean_observations":0,"quarantine":0,"raw_in_files":0,"raw_in_observations":0,"archive_records":0,"reconciled_events":0,"errors":[]}
def sha(b): return hashlib.sha256(b).hexdigest()
def rest(path,method="GET",payload=None,prefer=None):
    data=None if payload is None else json.dumps(payload,ensure_ascii=False).encode()
    headers={"apikey":KEY,"Authorization":"Bearer "+KEY,"Content-Type":"application/json"}
    if prefer: headers["Prefer"]=prefer
    req=urllib.request.Request(BASE+"/rest/v1/"+path,data=data,headers=headers,method=method)
    try:
        with urllib.request.urlopen(req,timeout=90) as r:
            raw=r.read()
    except urllib.error.HTTPError as exc:
        detail=exc.read().decode("utf-8","replace")[:4000]
        raise RuntimeError(f"Supabase REST {method} {path.split(chr(63))[0]}: HTTP {exc.code}: {detail}") from exc
    return json.loads(raw) if raw else []
def iso_epoch(v):
    try:return datetime.fromtimestamp(int(v),timezone.utc).isoformat()
    except:return datetime.now(timezone.utc).isoformat()
def group(m):
    n=int(str(m)[-2:]);return 25 if n==0 else (n-1)//4+1
def batches(items,n=200):
    for i in range(0,len(items),n):yield items[i:i+n]
def source_id_map():
    rows=rest("orbit_sources?select=id,code")
    return {x["code"]:x["id"] for x in rows}
def ensure_source(code,mapping):
    if code in mapping:return mapping[code]
    row={"code":code,"label":"Fonte legada "+code,"base_url":"legacy://"+code,"universe":"DESCONHECIDA","enabled":False}
    got=rest("orbit_sources?on_conflict=code","POST",row,"resolution=ignore-duplicates,return=representation")
    if not got: got=rest("orbit_sources?select=id,code&code=eq."+urllib.parse.quote(code,safe=""))
    sid=got[0]["id"];mapping[code]=sid;return sid
def raw_capture(source_id,code,name,content,when):
    digest=sha(content); text=content.decode("utf-8","replace")
    payload={"source_id":source_id,"requested_url":"legacy://"+code+"/"+name,"captured_at":when,
      "http_status":200,"content_type":"text/html","content_sha256":digest,"byte_length":len(content),
      "body_text":text,"capture_status":"FETCHED","parser_version":"legacy_preserved_v1"}
    if DRY:return "dry:"+digest,digest
    got=rest("orbit_raw_captures?on_conflict=source_id,content_sha256","POST",payload,"resolution=ignore-duplicates,return=representation")
    if got:return got[0]["id"],digest
    found=rest("orbit_raw_captures?select=id&source_id=eq."+source_id+"&content_sha256=eq."+digest)
    if not found:raise RuntimeError("Captura não encontrada após upsert "+digest)
    return found[0]["id"],digest
def insert_rows(rows):
    if DRY:return
    for part in batches(rows,250):
        rest("orbit_source_observations?on_conflict=raw_capture_id,draw_date,draw_slot,position","POST",part,"resolution=ignore-duplicates,return=minimal")
def archive_rows(rows):
    REPORT["archive_records"]+=len(rows)
    if DRY:return
    for part in batches(rows,200):
        rest("orbit_legacy_archive","POST",part,"resolution=ignore-duplicates,return=minimal")
def main():
    if not DATA_DB.is_file():raise RuntimeError("Banco histórico data.db ausente")
    con=sqlite3.connect(f"file:{DATA_DB}?mode=ro",uri=True);con.row_factory=sqlite3.Row
    if con.execute("PRAGMA integrity_check").fetchone()[0]!="ok":raise RuntimeError("integrity_check do banco histórico falhou")
    clean_ids={r[0] for r in con.execute("SELECT id FROM observations WHERE id IN (SELECT observation_id FROM v_clean_results)")} if False else set()
    clean_keys={(r["raw_id"],r["draw_date"],r["draw_time"],r["position"]) for r in con.execute("SELECT o.raw_id,o.draw_date,o.draw_time,o.position FROM v_clean_results o")}
    temporal={r[0] for r in con.execute("SELECT observation_id FROM v_temporal_quarantine")}
    qmap={}
    for r in con.execute("SELECT observation_id,divergence_id FROM quarantine"):
        qmap.setdefault(r["observation_id"],[]).append(r["divergence_id"])
    voids={r["observation_id"]:r["motivo"] for r in con.execute("SELECT observation_id,motivo FROM anuladas")}
    srcmap=source_id_map() if not DRY else {}
    rawmap={}
    raw_rows=con.execute("SELECT * FROM raw_sources ORDER BY id").fetchall()
    for rr in raw_rows:
        p=LEGACY/"data/store"/rr["stored_rel"]
        if not p.is_file():REPORT["errors"].append("raw_missing:"+rr["stored_rel"]);continue
        data=p.read_bytes()
        if len(data)!=rr["size"] or sha(data)!=rr["sha256"]:
            REPORT["errors"].append("raw_hash_mismatch:"+rr["stored_rel"]);continue
        code=str(rr["source_name"]).strip().upper()
        sid=ensure_source(code,srcmap) if not DRY else "dry:"+code
        rid,digest=raw_capture(sid,code,rr["original_name"],data,iso_epoch(rr["ingested_at"]))
        rawmap[rr["id"]]=(rid,sid,code)
        REPORT["raw_sources"]+=1
    observations=con.execute("SELECT * FROM observations ORDER BY id").fetchall()
    pending=[]; quarantine_payload=[]
    for o in observations:
        if o["raw_id"] not in rawmap:continue
        rid,sid,code=rawmap[o["raw_id"]]
        m=str(o["milhar"]).zfill(4)
        if len(m)!=4 or not m.isdigit() or m=="0000" or group(m)!=int(o["grupo"]):
            quarantine_payload.append({"raw_capture_id":rid,"universe":"PTI_REGULAR","draw_date":o["draw_date"],"draw_slot":o["draw_time"],"position":o["position"],"reason_code":"LEGACY_INVALID_ROW","dedupe_key":"obs:"+str(o["id"])+":INVALID","details":{"legacy_observation_id":o["id"],"milhar":m,"stored_group":o["grupo"]}})
            continue
        key=(o["raw_id"],o["draw_date"],o["draw_time"],o["position"])
        reason=None;details={"legacy_observation_id":o["id"]}
        if o["id"] in qmap:
            reason="LEGACY_SOURCE_DIVERGENCE";details["divergence_ids"]=qmap[o["id"]]
        elif o["id"] in temporal:
            reason="LEGACY_TEMPORAL_QUARANTINE"
        elif o["id"] in voids:
            reason="LEGACY_VOID";details["void_reason"]=voids[o["id"]]
        elif key not in clean_keys:
            reason="LEGACY_NOT_IN_CLEAN_VIEW"
            details["explanation"]="Observação não consta em v_clean_results; mantida fora da reconciliação."
        if reason:
            quarantine_payload.append({"raw_capture_id":rid,"universe":"PTI_REGULAR","draw_date":o["draw_date"],"draw_slot":o["draw_time"],"position":o["position"],"reason_code":reason,"dedupe_key":"obs:"+str(o["id"])+":"+reason,"details":details})
            continue
        pending.append({"raw_capture_id":rid,"source_id":sid,"universe":"PTI_REGULAR" if code in ("PIXNOBICHO","RESULTADO_FACIL","OJOGODOBICHO","JB_PREMIADO") else "DESCONHECIDA",
          "draw_date":o["draw_date"],"draw_slot":o["draw_time"],"position":o["position"],"milhar":m,"animal_group":group(m),"parser_version":"legacy_database_v1"})
    REPORT["legacy_observations"]=len(pending);REPORT["clean_observations"]=len(clean_keys);REPORT["quarantine"]=len(quarantine_payload)
    insert_rows(pending)
    if not DRY:
        for part in batches(quarantine_payload,250):rest("orbit_quarantine?on_conflict=dedupe_key","POST",part,"resolution=ignore-duplicates,return=minimal")
    # Archive every SQLite table as a separate dataset. This preserves old audit trails and lab predictions without mixing them into official results.
    for dbpath,dataset_code in [(DATA_DB,"LEGACY_DATA_DB"),(LAB_DB,"LEGACY_LAB_DB"),(LEGACY/"data/lab/lab.db.pre_targets.bak","LEGACY_LAB_DB_PRE_TARGETS")]:
        if not dbpath.is_file():continue
        dbsha=sha(dbpath.read_bytes());dbcon=sqlite3.connect(f"file:{dbpath}?mode=ro",uri=True);dbcon.row_factory=sqlite3.Row
        if dbcon.execute("PRAGMA integrity_check").fetchone()[0]!="ok":raise RuntimeError("integrity_check falhou: "+str(dbpath))
        for tabrow in dbcon.execute("SELECT name FROM sqlite_master WHERE type='table'"):
            tab=tabrow[0];quoted='"'+tab.replace('"','""')+'"';legacy=[]
            for row in dbcon.execute("SELECT * FROM "+quoted):
                obj=dict(row);key=str(obj.get("id",obj.get("observation_id",obj.get("pred_id",obj.get("seq",sha(json.dumps(obj,sort_keys=True).encode()))))))
                if tab=="quarantine":key=str(obj.get("observation_id"))+":"+str(obj.get("divergence_id"))
                legacy.append({"dataset_code":dataset_code,"record_type":tab,"legacy_key":key,"source_file":str(dbpath.relative_to(ROOT)),"source_sha256":dbsha,"payload":obj})
            archive_rows(legacy)
        dbcon.close()
    # Preserve JSONL evidence (including Federal as a separate archive; never merge into PTI).
    for p in LEGACY.rglob("*.jsonl"):
        digest=sha(p.read_bytes()); rows=[]
        for i,line in enumerate(p.read_text(encoding="utf-8",errors="replace").splitlines(),1):
            if not line.strip():continue
            try:obj=json.loads(line)
            except:obj={"raw_line":line}
            rows.append({"dataset_code":"LEGACY_JSONL","record_type":p.stem,"legacy_key":str(obj.get("id",obj.get("concurso",i)))+":"+str(i),"source_file":str(p.relative_to(ROOT)),"source_sha256":digest,"payload":obj})
        archive_rows(rows)
    # Parse every preserved automatic HTML snapshot with the original, read-only parser.
    sys.path.insert(0,str(LEGACY/"runtime"))
    from ptrio_parsers import PARSERS
    auto=LEGACY/"data/raw_in/COLETA_AUTOMATICA"
    for p in sorted(auto.rglob("*.html")):
        rel=p.relative_to(auto);code=rel.parts[0].upper()
        if code not in PARSERS:continue
        data=p.read_bytes();sid=ensure_source(code,srcmap) if not DRY else "dry:"+code
        stamp=p.stem
        try:when=datetime.strptime(stamp,"%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).isoformat()
        except:when=datetime.now(timezone.utc).isoformat()
        rid,digest=raw_capture(sid,code,str(rel),data,when)
        try:parsed=PARSERS[code][1](data.decode("utf-8","replace"))
        except Exception as ex:
            REPORT["errors"].append("parser:"+str(rel)+":"+str(ex)[:120]);continue
        rows=[]
        for x in parsed.get("rows",[]):
            try:
                date=datetime.strptime(x["data"],"%d/%m/%Y").date().isoformat()
                slot=str(x["hora"])[:5];pos=int(x["posicao"]);m=str(x["milhar"]).zfill(4)
                if m=="0000" or len(m)!=4 or not m.isdigit() or not 1<=pos<=5:continue
                g=group(m)
                if int(x.get("grupo",g))!=g:continue
                rows.append({"raw_capture_id":rid,"source_id":sid,"universe":"PTI_REGULAR","draw_date":date,"draw_slot":slot,"position":pos,"milhar":m,"animal_group":g,"parser_version":"legacy_html_parser_v1"})
            except Exception:continue
        insert_rows(rows);REPORT["raw_in_files"]+=1;REPORT["raw_in_observations"]+=len(rows)
    con.close()
    if not DRY:
        from datetime import date,timedelta
        first=rest("orbit_source_observations?select=draw_date&universe=eq.PTI_REGULAR&order=draw_date.asc&limit=1")
        last=rest("orbit_source_observations?select=draw_date&universe=eq.PTI_REGULAR&order=draw_date.desc&limit=1")
        if first and last:
            start=date.fromisoformat(first[0]["draw_date"]);end=date.fromisoformat(last[0]["draw_date"])
            cursor=date(start.year,start.month,1)
            while cursor<=end:
                next_month=date(cursor.year+1,1,1) if cursor.month==12 else date(cursor.year,cursor.month+1,1)
                upper=min(end,next_month-timedelta(days=1));lower=max(start,cursor)
                REPORT["reconciled_events"]+=int(rest(
                    "rpc/orbit_reconcile_month","POST",
                    {"p_from":lower.isoformat(),"p_to":upper.isoformat(),"p_universe":"PTI_REGULAR"}
                ) or 0)
                cursor=next_month
    print("ORBIT_MIGRATION_REPORT_BEGIN")
    print(json.dumps(REPORT,ensure_ascii=False,indent=2))
    print("ORBIT_MIGRATION_REPORT_END")
    Path("orbit-migration-report.json").write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    if REPORT["errors"]:sys.exit(2)
if __name__=="__main__":main()
