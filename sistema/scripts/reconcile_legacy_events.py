#!/usr/bin/env python3
"""Complete PTI_REGULAR event reconciliation after a legacy import; never imports or edits evidence."""
import json, os, urllib.request
from pathlib import Path

base=os.environ["SUPABASE_URL"].rstrip("/")
key=os.environ["SUPABASE_SERVICE_ROLE_KEY"]
def get(path):
    req=urllib.request.Request(base+"/rest/v1/"+path,headers={"apikey":key,"Authorization":"Bearer "+key},method="GET")
    with urllib.request.urlopen(req,timeout=60) as response:
        return json.loads(response.read() or b"[]")
def post(path,payload):
    data=json.dumps(payload).encode()
    req=urllib.request.Request(base+"/rest/v1/"+path,data=data,headers={"apikey":key,"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(req,timeout=600) as response:
        raw=response.read()
        return json.loads(raw) if raw else None
first=get("orbit_source_observations?select=draw_date&universe=eq.PTI_REGULAR&order=draw_date.asc&limit=1")
last=get("orbit_source_observations?select=draw_date&universe=eq.PTI_REGULAR&order=draw_date.desc&limit=1")
if not first or not last:
    result={"universe":"PTI_REGULAR","events_reconciled":0,"reason":"no_observations"}
else:
    start,end=first[0]["draw_date"],last[0]["draw_date"]
    total=post("rpc/orbit_reconcile_month",{"p_from":start,"p_to":end,"p_universe":"PTI_REGULAR"})
    result={"universe":"PTI_REGULAR","date_from":start,"date_to":end,"events_reconciled":int(total or 0),"mode":"DATABASE_SIDE_COMPLETE_RECONCILIATION"}
Path("reconciliation-catchup.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("ORBIT_RECONCILIATION_CATCHUP_BEGIN")
print(json.dumps(result,ensure_ascii=False,indent=2))
print("ORBIT_RECONCILIATION_CATCHUP_END")
