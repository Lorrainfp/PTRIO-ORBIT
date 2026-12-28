#!/usr/bin/env python3
"""Historical Blogger backfill for PT-RIO: 1994-2018. Secondary archive only."""
import os,re,sys,json,time,hashlib,urllib.request,urllib.parse,urllib.robotparser,xml.etree.ElementTree as ET
from html.parser import HTMLParser
from datetime import datetime,timezone
from pathlib import Path

KEY=os.environ.get("SUPABASE_SERVICE_ROLE_KEY","");SUPA=os.environ.get("SUPABASE_URL","").rstrip();DRY=not(KEY and SUPA)
START=os.environ.get("ORBIT_BLOGGER_START","1994-01");END=os.environ.get("ORBIT_BLOGGER_END","2018-12")
UA="PT-RIO-ORBIT/1.0 (historical research archive)"
MONTHS=["Janeiro","Fevereiro","Março","Abril","Maio","Junho","Julho","Agosto","Setembro","Outubro","Novembro","Dezembro"]
NS={"a":"http://www.w3.org/2005/Atom"}
REPORT={"mode":"DRY_RUN" if DRY else "LIVE_IMPORT","months":0,"months_skipped":0,"feed_pages":0,"posts":0,"parsed_posts":0,"observations":0,"invalid_rows":0,"errors":[]}
def sha(b):return hashlib.sha256(b).hexdigest()
def month_range(a,b):
 y,m=map(int,a.split("-"));ey,em=map(int,b.split("-"))
 while (y,m)<=(ey,em):
  yield y,m
  m+=1
  if m==13:y+=1;m=1
def month_start(y,m):return f"{y:04d}-{m:02d}-01"
def rest(path,method="GET",payload=None,prefer=None):
 data=None if payload is None else json.dumps(payload,ensure_ascii=False).encode()
 headers={"apikey":KEY,"Authorization":"Bearer "+KEY,"Content-Type":"application/json"}
 if prefer:headers["Prefer"]=prefer
 req=urllib.request.Request(SUPA+"/rest/v1/"+path,data=data,headers=headers,method=method)
 with urllib.request.urlopen(req,timeout=90) as r:b=r.read()
 return json.loads(b) if b else []
def batches(xs,n):
 for i in range(0,len(xs),n):yield xs[i:i+n]
class Text(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.parts=[]
 def handle_starttag(self,tag,attrs):
  if tag in ("br","p","div","li","tr","h1","h2","h3","h4"):self.parts.append("\n")
 def handle_endtag(self,tag):
  if tag in ("p","div","li","tr","h1","h2","h3","h4"):self.parts.append("\n")
 def handle_data(self,data):self.parts.append(data)
def plain(html):
 p=Text();p.feed(html or "");return "\n".join(x.strip() for x in "".join(p.parts).splitlines() if x.strip())
def norm(s):
 import unicodedata
 return "".join(c for c in unicodedata.normalize("NFKD",s).upper() if not unicodedata.combining(c))
def slot_for(s):
 h=norm(s)
 if "FEDERAL" in h or re.search(r"\bFED\b",h):return None
 for key,slot in [("PPT","09:00"),("PTM","11:00"),("PTV","16:00"),("PTN","18:00")]:
  if re.search(r"\b"+key+r"\b",h):return slot
 if "CORUJA" in h or "CORUJINHA" in h or re.search(r"\bCOR\b",h):return "21:00"
 if re.search(r"\bPT[- ]?(?:RIO|RJ)\b",h) or "PARA TODOS" in h or re.search(r"\bPT\b",h):return "14:00"
 return None
def parse_date(text):
 m=re.search(r"(\d{2})[/-](\d{2})[/-](\d{2,4})",text)
 if not m:return None
 y=int(m.group(3));y=y+2000 if y<70 else (y+1900 if y<100 else y)
 try:return f"{y:04d}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
 except:return None
def parse_entry(title,html):
 text=plain(html);full=title+"\n"+text;draw_date=parse_date(full)
 if not draw_date:return [],[]
 default_slot=slot_for(title) or slot_for(text)
 current=default_slot;obs=[];bad=[]
 for line in text.splitlines():
  n=norm(line)
  if "FEDERAL" in n or re.search(r"\bFED\b",n):current=None;continue
  candidate=slot_for(line)
  if candidate:current=candidate
  m=re.match(r"^\s*([1-5])\s*(?:[º°.]|[-–])?\s*[-–]?\s*(\d{4})(?:\s*[-–]?\s*(\d{1,2})\b)?",line)
  if not m or not current:continue
  pos=int(m.group(1));milhar=m.group(2);last=int(milhar[-2:]);g=25 if last==0 else (last-1)//4+1
  if milhar=="0000":continue
  pg=int(m.group(3)) if m.group(3) else None
  if pg is not None and pg!=g:bad.append({"date":draw_date,"slot":current,"position":pos,"milhar":milhar,"published_group":pg,"derived_group":g});continue
  obs.append({"date":draw_date,"slot":current,"position":pos,"milhar":milhar,"group":g})
 # Deduplicate identical rows parsed twice from title/body formatting.
 uniq={(x["date"],x["slot"],x["position"],x["milhar"]):x for x in obs}
 return list(uniq.values()),bad
def robot_delay(base):
 req=urllib.request.Request(base+"/robots.txt",headers={"User-Agent":UA})
 try:
  with urllib.request.urlopen(req,timeout=20) as r:txt=r.read().decode("utf-8","replace")
 except urllib.error.HTTPError as e:
  if e.code==404:return 1.2,None
  raise
 rp=urllib.robotparser.RobotFileParser();rp.set_url(base+"/robots.txt");rp.parse(txt.splitlines())
 if not rp.can_fetch(UA,base+"/feeds/posts/default"):raise RuntimeError("robots.txt bloqueia feed "+base)
 return max(1.0,float(rp.crawl_delay(UA) or rp.crawl_delay("*") or 1.2)),rp
def fetch(url):
 req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"application/atom+xml,text/html"})
 with urllib.request.urlopen(req,timeout=45) as r:return r.read()
def entry_list(xml):
 root=ET.fromstring(xml);entries=root.findall("a:entry",NS);out=[]
 for e in entries:
  title=e.findtext("a:title",default="",namespaces=NS)
  node=e.find("a:content",NS)
  if node is None:node=e.find("a:summary",NS)
  content=node.text if node is not None else ""
  link=""
  for l in e.findall("a:link",NS):
   if l.attrib.get("rel")=="alternate":link=l.attrib.get("href","");break
  out.append((title,content,link))
 return out
def main():
 sources={
  "BLOG_ARQUIVOS_1994_2010":{"base":"https://arquivosdojogodobicho.blogspot.com","prefix":"Resultado do jogo do bicho " ,"years":range(1994,2011)},
  "OBICHEIRO_BLOGGER_2011_2018":{"base":"https://obicheiro.blogspot.com","prefix":"Resultados do Jogo do Bicho ","years":range(2011,2019)}
 }
 if DRY:
  delay_a,rp_a=robot_delay(sources["BLOG_ARQUIVOS_1994_2010"]["base"])
  delay_b,rp_b=robot_delay(sources["OBICHEIRO_BLOGGER_2011_2018"]["base"])
  REPORT["robots_allowed"]=True
 else:
  source_ids={}
  for code in sources:
   got=rest("orbit_sources?select=id&code=eq."+code)
   if not got:raise RuntimeError("Fonte não cadastrada: "+code)
   source_ids[code]=got[0]["id"]
  delay_a,rp_a=robot_delay(sources["BLOG_ARQUIVOS_1994_2010"]["base"])
  delay_b,rp_b=robot_delay(sources["OBICHEIRO_BLOGGER_2011_2018"]["base"])
 for y,m in month_range(START,END):
  code="BLOG_ARQUIVOS_1994_2010" if y<=2010 else "OBICHEIRO_BLOGGER_2011_2018"
  cfg=sources[code]
  if y not in cfg["years"]:continue
  base=cfg["base"];delay=delay_a if code.startswith("BLOG_") else delay_b;rp=rp_a if code.startswith("BLOG_") else rp_b
  label=cfg["prefix"]+MONTHS[m-1]+" "+str(y)
  feedbase=base+"/feeds/posts/default/-/"+urllib.parse.quote(label,safe="")
  REPORT["months"]+=1
  sid=source_ids[code] if not DRY else "dry:"+code
  if not DRY:
   state=rest("orbit_backfill_months?select=status&source_id=eq."+sid+"&month_start=eq."+month_start(y,m))
   if state and state[0]["status"]=="COMPLETED":REPORT["months_skipped"]+=1;continue
   rest("orbit_backfill_months?on_conflict=source_id,month_start","POST",{"source_id":sid,"month_start":month_start(y,m),"status":"RUNNING","started_at":datetime.now(timezone.utc).isoformat()},"resolution=merge-duplicates,return=minimal")
  try:
   feed_page=1;month_obs=0;month_posts=0;pages=0
   while True:
    params=urllib.parse.urlencode({"alt":"atom","max-results":"150","start-index":str((feed_page-1)*150+1)})
    url=feedbase+"?"+params
    if rp and not rp.can_fetch(UA,url):raise RuntimeError("robots.txt bloqueia "+url)
    xml=fetch(url);entries=entry_list(xml)
    if not entries:break
    pages+=1;REPORT["feed_pages"]+=1;REPORT["posts"]+=len(entries)
    captures=[];obs_by_hash={};bad_by_hash={}
    for title,html,link in entries:
     obs,bad=parse_entry(title,html)
     if not obs and not bad:continue
     entry_body=(title+"\n"+html).encode("utf-8","replace");h=sha(entry_body)
     captures.append({"source_id":sid,"requested_url":link or url+"#"+str(feed_page)+"-"+str(len(captures)),"captured_at":datetime.now(timezone.utc).isoformat(),"http_status":200,"content_type":"application/atom+xml","content_sha256":h,"byte_length":len(entry_body),"body_text":entry_body.decode("utf-8","replace"),"capture_status":"FETCHED" if obs else "PARSE_ERROR","parser_version":"blogger_archive_v1","error_text":None if obs else "Grupo publicado divergente"})
     obs_by_hash[h]=obs;bad_by_hash[h]=bad
    if captures:
     for cap in captures:
      if obs_by_hash.get(cap["content_sha256"]):REPORT["parsed_posts"]+=1
      REPORT["observations"]+=len(obs_by_hash.get(cap["content_sha256"],[]));REPORT["invalid_rows"]+=len(bad_by_hash.get(cap["content_sha256"],[]))
     if not DRY:
      hashes=[x["content_sha256"] for x in captures];existing={}
      for part in batches(hashes,25):
       q="orbit_raw_captures?select=id,content_sha256&source_id=eq."+sid+"&content_sha256=in.("+",".join(part)+")"
       for x in rest(q):existing[x["content_sha256"]]=x["id"]
      new={x["content_sha256"]:x for x in captures if x["content_sha256"] not in existing}
      for part in batches(list(new.values()),25):
       for x in rest("orbit_raw_captures","POST",part,"return=representation"):existing[x["content_sha256"]]=x["id"]
      rows=[];badrows=[]
      for cap in captures:
       h=cap["content_sha256"];rid=existing[h]
       for x in obs_by_hash[h]:
        rows.append({"raw_capture_id":rid,"source_id":sid,"universe":"PTI_REGULAR","draw_date":x["date"],"draw_slot":x["slot"],"position":x["position"],"milhar":x["milhar"],"animal_group":x["group"],"parser_version":"blogger_archive_v1"})
       for x in bad_by_hash[h]:
        badrows.append({"raw_capture_id":rid,"universe":"PTI_REGULAR","draw_date":x["date"],"draw_slot":x["slot"],"position":x["position"],"reason_code":"BLOGGER_GROUP_MISMATCH","dedupe_key":"blogger:"+h+":"+x["date"]+":"+x["slot"]+":"+str(x["position"]),"details":x})
      for part in batches(rows,500):rest("orbit_source_observations?on_conflict=raw_capture_id,draw_date,draw_slot,position","POST",part,"resolution=ignore-duplicates,return=minimal")
      for part in batches(badrows,250):rest("orbit_quarantine?on_conflict=dedupe_key","POST",part,"resolution=ignore-duplicates,return=minimal")
      month_obs+=len(rows)
    month_posts+=len(entries)
    feed_page+=1
    if feed_page>100:raise RuntimeError("Limite de 100 páginas por mês excedido")
    time.sleep(delay)
   if month_posts==0:
    status="NO_ARCHIVE"
   else:status="COMPLETED"
   if not DRY:
    if month_posts:
     last_day=__import__("calendar").monthrange(y,m)[1]
     rest("rpc/orbit_reconcile_month","POST",{"p_from":month_start(y,m),"p_to":f"{y:04d}-{m:02d}-{last_day:02d}","p_universe":"PTI_REGULAR"})
    rest("orbit_backfill_months?on_conflict=source_id,month_start","POST",{"source_id":sid,"month_start":month_start(y,m),"status":status,"pages_found":month_posts,"pages_parsed":pages,"observations_inserted":month_obs,"completed_at":datetime.now(timezone.utc).isoformat()},"resolution=merge-duplicates,return=minimal")
  except Exception as e:
   REPORT["errors"].append(f"{code}:{label}:{str(e)[:180]}")
   if not DRY:
    try:rest("orbit_backfill_months?on_conflict=source_id,month_start","POST",{"source_id":sid,"month_start":month_start(y,m),"status":"FAILED","error_text":str(e)[:500],"completed_at":datetime.now(timezone.utc).isoformat()},"resolution=merge-duplicates,return=minimal")
    except:pass
   if "robots" in str(e).lower():break
  time.sleep(delay)
 Path("blogger-backfill-report.json").write_text(json.dumps(REPORT,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print("BLOGGER_BACKFILL_REPORT_BEGIN");print(json.dumps(REPORT,ensure_ascii=False,indent=2));print("BLOGGER_BACKFILL_REPORT_END")
 if REPORT["errors"]:sys.exit(2)
 if DRY and REPORT["observations"]==0:sys.exit("Nenhuma observação histórica foi interpretada no teste")
if __name__=="__main__":main()
