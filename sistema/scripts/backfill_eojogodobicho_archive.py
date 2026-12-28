#!/usr/bin/env python3
"""Backfill PTI results from the eojogodobicho.com monthly archive.
Respects robots.txt, stores original HTML + SHA-256, imports only the first five prizes,
and never auto-confirms a secondary-source result.
"""
import os,re,sys,json,time,hashlib,calendar,urllib.request,urllib.parse,urllib.robotparser
from pathlib import Path
from datetime import date,datetime,timezone
from html.parser import HTMLParser
from urllib.parse import urljoin

BASE_URL="https://www.eojogodobicho.com"
UA="PT-RIO-ORBIT/1.0 (historical research archive; repository contact)"
SUPA=os.environ.get("SUPABASE_URL","").rstrip()
KEY=os.environ.get("SUPABASE_SERVICE_ROLE_KEY","")
DRY=not(SUPA and KEY)
START=os.environ.get("ORBIT_BACKFILL_START","2019-07")
END=os.environ.get("ORBIT_BACKFILL_END",datetime.now().strftime("%Y-%m"))
DELAY=float(os.environ.get("ORBIT_BACKFILL_DELAY","1.2"))
MAX_PAGES=int(os.environ.get("ORBIT_BACKFILL_MAX_PAGES","0"))
REPORT={"mode":"DRY_RUN" if DRY else "LIVE_IMPORT","source":"EOJOGODOBICHO_ARCHIVE","months":0,"months_skipped":0,"pages_found":0,"pages_fetched":0,"pages_parsed":0,"observations":0,"invalid_group_rows":0,"robots_allowed":False,"errors":[]}
ROBOTS=None

def digest(b):return hashlib.sha256(b).hexdigest()
def month_range(a,b):
    y,m=map(int,a.split("-"));ey,em=map(int,b.split("-"))
    while (y,m)<=(ey,em):
        yield y,m
        m+=1
        if m==13:y+=1;m=1
def month_start(y,m):return f"{y:04d}-{m:02d}-01"
def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"text/html"})
    with urllib.request.urlopen(req,timeout=40) as r:return r.status,r.headers.get("Content-Type",""),r.read()
def robot_delay():
    global ROBOTS
    req=urllib.request.Request(BASE_URL+"/robots.txt",headers={"User-Agent":UA})
    try:
        with urllib.request.urlopen(req,timeout=20) as r:txt=r.read().decode("utf-8","replace")
    except urllib.error.HTTPError as e:
        if e.code==404:REPORT["robots_allowed"]=True;return 1.2
        raise RuntimeError("Não foi possível validar robots.txt: HTTP "+str(e.code))
    rp=urllib.robotparser.RobotFileParser();rp.set_url(BASE_URL+"/robots.txt");rp.parse(txt.splitlines())
    if not rp.can_fetch(UA,BASE_URL+"/historico.html"):raise RuntimeError("robots.txt não autoriza o arquivo histórico")
    ROBOTS=rp
    delay=rp.crawl_delay(UA) or rp.crawl_delay("*") or 1.2
    REPORT["robots_allowed"]=True
    return max(1.0,float(delay))
class Links(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.hrefs=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            d=dict(attrs)
            if d.get("href"):self.hrefs.append(d["href"])
class Daily(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.heading="";self.in_h=False;self.in_table=False;self.in_cell=False;self.cell=[];self.row=[];self.rows=[];self.tables=[];self.current_heading=""
    def handle_starttag(self,tag,attrs):
        if tag=="h3":self.in_h=True;self.heading=""
        elif tag=="table":self.in_table=True;self.current_heading=self.heading;self.rows=[]
        elif tag=="tr" and self.in_table:self.row=[]
        elif tag in ("td","th") and self.in_table:self.in_cell=True;self.cell=[]
    def handle_data(self,data):
        if self.in_h:self.heading+=data
        if self.in_cell:self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ("td","th") and self.in_cell:
            self.row.append(" ".join("".join(self.cell).split()));self.in_cell=False
        elif tag=="tr" and self.in_table:
            if self.row:self.rows.append(self.row)
        elif tag=="table" and self.in_table:
            self.tables.append((self.current_heading,list(self.rows)));self.in_table=False
        elif tag=="h3":self.in_h=False;self.heading=" ".join(self.heading.split())
def norm(s):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD",s).upper() if not unicodedata.combining(c))
def slot_for(heading):
    h=norm(heading)
    if "FED" in h or "FEDERAL" in h:return None
    if re.search(r"\bPPT\b",h):return "09:00"
    if re.search(r"\bPTM\b",h):return "11:00"
    if re.search(r"\bPTV\b",h):return "16:00"
    if re.search(r"\bPTN\b",h):return "18:00"
    if re.search(r"\bCOR\b",h) or "CORUJ" in h:return "21:00"
    if re.search(r"\bPT\b",h):return "14:00"
    return None
def parse_day(html,url):
    m=re.search(r"resultados-do-bicho-(\d{2})-(\d{2})-(\d{4})\.html",url)
    if not m:return [],[]
    draw_date=f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    p=Daily();p.feed(html.decode("utf-8","replace"));p.close()
    observations=[];bad=[]
    for heading,rows in p.tables:
        slot=slot_for(heading)
        if not slot:continue
        for row in rows:
            if len(row)<3:continue
            pm=re.match(r"\s*(\d+)\s*º?",row[0])
            if not pm:continue
            pos=int(pm.group(1))
            if not 1<=pos<=5:continue
            mm=re.search(r"\b(\d{4})\b",row[1])
            gm=re.search(r"\b(\d{1,2})\b",row[2])
            if not mm:continue
            milhar=mm.group(1);last=int(milhar[-2:]);group=25 if last==0 else (last-1)//4+1
            if milhar=="0000":continue
            if gm and int(gm.group(1))!=group:
                bad.append({"date":draw_date,"slot":slot,"position":pos,"milhar":milhar,"published_group":int(gm.group(1)),"derived_group":group})
                continue
            observations.append({"date":draw_date,"slot":slot,"position":pos,"milhar":milhar,"group":group})
    return observations,bad
def rest(path,method="GET",payload=None,prefer=None):
    data=None if payload is None else json.dumps(payload,ensure_ascii=False).encode()
    headers={"apikey":KEY,"Authorization":"Bearer "+KEY,"Content-Type":"application/json"}
    if prefer:headers["Prefer"]=prefer
    req=urllib.request.Request(SUPA+"/rest/v1/"+path,data=data,headers=headers,method=method)
    with urllib.request.urlopen(req,timeout=90) as r:
        b=r.read()
    return json.loads(b) if b else []
def batches(xs,n):
    for i in range(0,len(xs),n):yield xs[i:i+n]
def main():
    delay=max(DELAY,robot_delay())
    hist_status,_,hist=fetch(BASE_URL+"/historico.html")
    links=Links();links.feed(hist.decode("utf-8","replace"));monthly={}
    for href in links.hrefs:
        u=urljoin(BASE_URL,href);m=re.search(r"/arquivo-(\d{4})-(\d{2})\.html$",u)
        if m:monthly[m.group(1)+"-"+m.group(2)]=u
    if not monthly:raise RuntimeError("Nenhum link mensal reconhecido em historico.html")
    source_id=None
    if not DRY:
        src=rest("orbit_sources?select=id&code=eq.EOJOGODOBICHO_ARCHIVE")
        if not src:raise RuntimeError("Fonte EOJOGODOBICHO_ARCHIVE ausente; aplique as migrações Supabase")
        source_id=src[0]["id"]
    page_total=0
    for y,m in month_range(START,END):
        ym=f"{y:04d}-{m:02d}";month_url=monthly.get(ym)
        REPORT["months"]+=1
        if not month_url:
            if not DRY:
                rest("orbit_backfill_months?on_conflict=source_id,month_start","POST",{"source_id":source_id,"month_start":month_start(y,m),"status":"NO_ARCHIVE","error_text":"Mês ausente no índice histórico da fonte"},"resolution=merge-duplicates,return=minimal")
            continue
        if not DRY:
            state=rest("orbit_backfill_months?select=status&source_id=eq."+source_id+"&month_start=eq."+month_start(y,m))
            if state and state[0]["status"]=="COMPLETED":
                REPORT["months_skipped"]+=1;continue
            rest("orbit_backfill_months?on_conflict=source_id,month_start","POST",{"source_id":source_id,"month_start":month_start(y,m),"status":"RUNNING","started_at":datetime.now(timezone.utc).isoformat()},"resolution=merge-duplicates,return=minimal")
        try:
            if ROBOTS and not ROBOTS.can_fetch(UA,month_url):raise RuntimeError("robots.txt bloqueou "+month_url)
            st,ct,month_html=fetch(month_url)
            time.sleep(delay)
            if st!=200:raise RuntimeError("Mês HTTP "+str(st))
            ml=Links();ml.feed(month_html.decode("utf-8","replace"))
            day_urls=sorted({urljoin(BASE_URL,h) for h in ml.hrefs if re.search(r"resultados-do-bicho-\d{2}-\d{2}-\d{4}\.html",h)})
            REPORT["pages_found"]+=len(day_urls)
            if MAX_PAGES:day_urls=day_urls[:MAX_PAGES]
            captures=[];parsed_by_url={};bad_by_url={}
            for url in day_urls:
                if ROBOTS and not ROBOTS.can_fetch(UA,url):raise RuntimeError("robots.txt bloqueou "+url)
                status,ctype,body=fetch(url);REPORT["pages_fetched"]+=1
                if status!=200:REPORT["errors"].append("HTTP "+str(status)+" "+url);time.sleep(delay);continue
                obs,bad=parse_day(body,url)
                REPORT["pages_parsed"]+=1 if obs else 0;REPORT["observations"]+=len(obs);REPORT["invalid_group_rows"]+=len(bad)
                parsed_by_url[url]=obs;bad_by_url[url]=bad
                h=digest(body)
                captures.append({"source_id":source_id,"requested_url":url,"captured_at":datetime.now(timezone.utc).isoformat(),"http_status":status,"content_type":ctype,"content_sha256":h,"byte_length":len(body),"body_text":body.decode("utf-8","replace"),"capture_status":"FETCHED" if obs else "PARSE_ERROR","parser_version":"eojogodobicho_archive_v1","error_text":None if obs else "Nenhuma tabela G1-G5 reconhecida"})
                time.sleep(delay)
            if not DRY and captures:
                hashes=[x["content_sha256"] for x in captures];existing={}
                for part in batches(hashes,25):
                    q="orbit_raw_captures?select=id,content_sha256&source_id=eq."+source_id+"&content_sha256=in.("+",".join(part)+")"
                    for x in rest(q):existing[x["content_sha256"]]=x["id"]
                new=[x for x in captures if x["content_sha256"] not in existing]
                for part in batches(new,25):
                    got=rest("orbit_raw_captures","POST",part,"return=representation")
                    for x in got:existing[x["content_sha256"]]=x["id"]
                rows=[];badrows=[]
                for cap in captures:
                    rid=existing[cap["content_sha256"]]
                    url=cap["requested_url"]
                    for x in parsed_by_url.get(url,[]):
                        rows.append({"raw_capture_id":rid,"source_id":source_id,"universe":"PTI_REGULAR","draw_date":x["date"],"draw_slot":x["slot"],"position":x["position"],"milhar":x["milhar"],"animal_group":x["group"],"parser_version":"eojogodobicho_archive_v1"})
                    for x in bad_by_url.get(url,[]):
                        badrows.append({"raw_capture_id":rid,"universe":"PTI_REGULAR","draw_date":x["date"],"draw_slot":x["slot"],"position":x["position"],"reason_code":"ARCHIVE_GROUP_MISMATCH","dedupe_key":"eojogo:"+cap["content_sha256"]+":"+x["date"]+":"+x["slot"]+":"+str(x["position"]),"details":x})
                for part in batches(rows,500):rest("orbit_source_observations?on_conflict=raw_capture_id,draw_date,draw_slot,position","POST",part,"resolution=ignore-duplicates,return=minimal")
                for part in batches(badrows,250):rest("orbit_quarantine?on_conflict=dedupe_key","POST",part,"resolution=ignore-duplicates,return=minimal")
                rest("rpc/orbit_reconcile_month","POST",{"p_from":month_start(y,m),"p_to":f"{y:04d}-{m:02d}-{calendar.monthrange(y,m)[1]:02d}","p_universe":"PTI_REGULAR"})
                rest("orbit_backfill_months?on_conflict=source_id,month_start","POST",{"source_id":source_id,"month_start":month_start(y,m),"status":"COMPLETED","pages_found":len(day_urls),"pages_parsed":sum(1 for x in parsed_by_url.values() if x),"observations_inserted":sum(len(x) for x in parsed_by_url.values()),"completed_at":datetime.now(timezone.utc).isoformat()},"resolution=merge-duplicates,return=minimal")
            page_total+=len(day_urls)
        except Exception as e:
            REPORT["errors"].append(ym+":"+str(e)[:200])
            if not DRY:
                try:rest("orbit_backfill_months?on_conflict=source_id,month_start","POST",{"source_id":source_id,"month_start":month_start(y,m),"status":"FAILED","error_text":str(e)[:500],"completed_at":datetime.now(timezone.utc).isoformat()},"resolution=merge-duplicates,return=minimal")
                except:pass
            if "robots" in str(e).lower():break
    REPORT["pages_total_processed"]=page_total
    Path("eojogo-backfill-report.json").write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("EOJOGO_BACKFILL_REPORT_BEGIN");print(json.dumps(REPORT,ensure_ascii=False,indent=2));print("EOJOGO_BACKFILL_REPORT_END")
    if REPORT["errors"]:sys.exit(2)
if __name__=="__main__":main()
