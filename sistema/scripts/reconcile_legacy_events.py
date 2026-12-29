#!/usr/bin/env python3
"""Complete PTI_REGULAR event reconciliation after a legacy import; never imports or edits evidence."""
import json, os, re, urllib.request
from datetime import date, timedelta
from pathlib import Path

base=os.environ["SUPABASE_URL"].rstrip("/")
key=os.environ["SUPABASE_SERVICE_ROLE_KEY"]
def get(path):
    req=urllib.request.Request(base+"/rest/v1/"+path,headers={"apikey":key,"Authorization":"Bearer "+key},method="GET")
    with urllib.request.urlopen(req,timeout=60) as response:
        return json.loads(response.read() or b"[]")
def exact_count(path):
    req=urllib.request.Request(base+"/rest/v1/"+path,headers={"apikey":key,"Authorization":"Bearer "+key,"Prefer":"count=exact","Range":"0-0"},method="GET")
    with urllib.request.urlopen(req,timeout=60) as response:
        match=re.search(r"/(\d+)$",response.headers.get("Content-Range",""))
        if not match: raise RuntimeError("Supabase não retornou contagem exata: "+path.split("?")[0])
        return int(match.group(1))
def post(path,payload):
    data=json.dumps(payload).encode()
    req=urllib.request.Request(base+"/rest/v1/"+path,data=data,headers={"apikey":key,"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(req,timeout=600) as response:
        raw=response.read()
        return json.loads(raw) if raw else 0

event_total=exact_count("orbit_draw_events?select=id&universe=eq.PTI_REGULAR")
unreconciled=get("orbit_draw_events?select=id&universe=eq.PTI_REGULAR&last_reconciled_at=is.null&limit=1")
if event_total>0 and not unreconciled:
    result={"universe":"PTI_REGULAR","events_reconciled":event_total,"mode":"ALREADY_RECONCILED_NO_DUPLICATE_AUDIT","reconciliation_repeated":False}
else:
    first=get("orbit_source_observations?select=draw_date&universe=eq.PTI_REGULAR&order=draw_date.asc&limit=1")
    last=get("orbit_source_observations?select=draw_date&universe=eq.PTI_REGULAR&order=draw_date.desc&limit=1")
    if not first or not last:
        result={"universe":"PTI_REGULAR","events_reconciled":0,"reason":"no_observations"}
    else:
        start=date.fromisoformat(first[0]["draw_date"])
        end=date.fromisoformat(last[0]["draw_date"])
        cursor=date(start.year,start.month,1)
        total=0
        while cursor<=end:
            next_month=date(cursor.year+1,1,1) if cursor.month==12 else date(cursor.year,cursor.month+1,1)
            month_end=next_month-timedelta(days=1)
            lower=max(start,cursor)
            upper=min(end,month_end)
            total+=int(post("rpc/orbit_reconcile_month",{"p_from":lower.isoformat(),"p_to":upper.isoformat(),"p_universe":"PTI_REGULAR"}) or 0)
            cursor=next_month
        result={"universe":"PTI_REGULAR","date_from":start.isoformat(),"date_to":end.isoformat(),"events_reconciled":total,"mode":"DATABASE_SIDE_MONTHLY_RECONCILIATION","reconciliation_repeated":True}
Path("reconciliation-catchup.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("ORBIT_RECONCILIATION_CATCHUP_BEGIN")
print(json.dumps(result,ensure_ascii=False,indent=2))
print("ORBIT_RECONCILIATION_CATCHUP_END")
