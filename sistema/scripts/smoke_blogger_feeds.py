#!/usr/bin/env python3
"""Network smoke test for public Blogger archive feeds; read-only."""
import urllib.request,urllib.parse,xml.etree.ElementTree as ET,json
UA="PT-RIO-ORBIT/1.0 (historical archive verification)"
feeds=[
 ("BLOG_ARQUIVOS_1994_2010","https://arquivosdojogodobicho.blogspot.com/feeds/posts/default/-/resultados"),
 ("OBICHEIRO_2011_2018","https://obicheiro.blogspot.com/feeds/posts/default/-/Resultados%20do%20Jogo%20do%20Bicho%20Janeiro%202012")
]
ns={"a":"http://www.w3.org/2005/Atom"}
out=[]
for code,base in feeds:
 url=base+"?"+urllib.parse.urlencode({"alt":"atom","max-results":"5","start-index":"1"})
 req=urllib.request.Request(url,headers={"User-Agent":UA,"Accept":"application/atom+xml"})
 with urllib.request.urlopen(req,timeout=30) as r: data=r.read()
 root=ET.fromstring(data)
 entries=root.findall("a:entry",ns)
 titles=[(x.findtext("a:title",default="",namespaces=ns)) for x in entries]
 out.append({"source":code,"url":url,"entries":len(entries),"titles":titles})
print("BLOGGER_FEED_SMOKE_BEGIN")
print(json.dumps(out,ensure_ascii=False,indent=2))
print("BLOGGER_FEED_SMOKE_END")
if any(x["entries"]==0 for x in out):raise SystemExit("Feed vazio ou inacessível")
