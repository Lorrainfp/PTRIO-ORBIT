"""Complemento 0049: métricas de rastreabilidade e dependência do painel; somente leitura."""
import hashlib, html, json, math, os, sqlite3, subprocess
from collections import defaultdict
from datetime import date, datetime, timedelta
E=html.escape

def ro(path):
    return sqlite3.connect("file:"+os.path.abspath(path)+"?mode=ro",uri=True)

def _hash(rows):
    h=hashlib.sha256()
    for row in rows: h.update(("|".join("" if x is None else str(x) for x in row)+"\n").encode())
    return h.hexdigest()[:12]

def seals(root):
    c=ro(os.path.join(root,"data/store/data.db"))
    try: a=_hash(c.execute("SELECT DISTINCT draw_date,draw_time,position,milhar,grupo FROM v_clean_results ORDER BY 1,2,3,4,5"))
    finally: c.close()
    c=ro(os.path.join(root,"data/lab/lab.db"))
    try: b=_hash(c.execute("SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.k,p.picks,p.created_at,COALESCE(o.actual,''),COALESCE(o.hit,'') FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' ORDER BY 1,2,3,4,5,6,7"))
    finally: c.close()
    return a,b

def code_version(root):
    try:
        r=subprocess.run(["git","log","-1","--format=%h (%cs)"],cwd=root,capture_output=True,text=True,timeout=5)
        return r.stdout.strip() or "sem-git"
    except (OSError,subprocess.SubprocessError): return "indisponível"

def complete_draws(root):
    c=ro(os.path.join(root,"data/store/data.db"))
    try:
        rows=c.execute("SELECT draw_date,draw_time,position,MIN(grupo) FROM v_clean_results GROUP BY draw_date,draw_time,position HAVING COUNT(DISTINCT milhar)=1 AND COUNT(DISTINCT grupo)=1 ORDER BY draw_date,draw_time,position").fetchall()
    finally: c.close()
    d=defaultdict(dict)
    for day,slot,pos,g in rows:
        if g is not None and 1<=int(g)<=25: d[(str(day),str(slot))][int(pos)]=int(g)
    return [(k,v) for k,v in sorted(d.items()) if set(v)=={1,2,3,4,5}]

def projection(n,goal,first_day,today,complete_count,active_days):
    missing=max(0,int(goal)-int(n))
    if not missing: return {"missing":0,"observed_rate":None,"max_rate":None,"observed_eta":today,"max_eta":today}
    first_day=date.fromisoformat(first_day) if isinstance(first_day,str) else first_day
    elapsed=max(1,(today-first_day).days)
    observed=n/elapsed if n>0 else 0.0
    maximum=complete_count/active_days if active_days>0 else 0.0
    return {"missing":missing,"observed_rate":observed,"max_rate":maximum,
            "observed_eta":today+timedelta(days=math.ceil(missing/observed)) if observed>0 else None,
            "max_eta":today+timedelta(days=math.ceil(missing/maximum)) if maximum>0 else None}

def minimum_detectable_effect(n,p0=.12):
    return None if n<=0 else 100*2.487*math.sqrt(p0*(1-p0)/n)

def h1_projection(root,D):
    c=ro(os.path.join(root,"data/lab/lab.db"))
    try:
        first=c.execute("SELECT MIN(p.draw_date) FROM preds p WHERE p.mode='LIVE' AND p.predictor='gap_v1' AND p.target='G1' AND p.k=3 AND p.created_at>(SELECT event_time FROM lab_log WHERE event='HIPOTESE' ORDER BY id LIMIT 1)").fetchone()[0]
    finally: c.close()
    draws=complete_draws(root); active=len({k[0] for k,_ in draws})
    if not first: return {"missing":max(0,D["h1"]["goal"]-D["h1"]["n"]),"observed_rate":None,"max_rate":None,"observed_eta":None,"max_eta":None}
    return projection(D["h1"]["n"],D["h1"]["goal"],first,D["generated"].date(),len(draws),active)

def stability(root):
    c=ro(os.path.join(root,"data/lab/lab.db"))
    try: rows=c.execute("SELECT draw_date,draw_slot,id,predictor,target,picks FROM preds WHERE mode='LIVE' ORDER BY draw_date,draw_slot,id").fetchall()
    finally: c.close()
    d=defaultdict(list)
    for day,slot,i,p,t,raw in rows:
        try: picks=tuple(sorted({int(x) for x in json.loads(raw) if 1<=int(x)<=25}))
        except (TypeError,ValueError,json.JSONDecodeError): continue
        d[(p,t)].append((day,slot,i,picks))
    out=[]
    for (p,t),v in sorted(d.items()):
        out.append((p,t,len(v),len({x[3] for x in v}),sum(a[3]!=b[3] for a,b in zip(v,v[1:]))))
    return out

def overlaps(root,minimum=10):
    c=ro(os.path.join(root,"data/lab/lab.db"))
    try: rows=c.execute("SELECT draw_date,draw_slot,predictor,target,picks FROM preds WHERE mode='LIVE' ORDER BY draw_date,draw_slot,id").fetchall()
    finally: c.close()
    slots=defaultdict(dict)
    for day,slot,p,t,raw in rows:
        try: picks={int(x) for x in json.loads(raw) if 1<=int(x)<=25}
        except (TypeError,ValueError,json.JSONDecodeError): continue
        if picks: slots[(day,slot,t)][p]=picks
    pairs=defaultdict(list)
    for (_,_,t),methods in slots.items():
        names=sorted(methods)
        for i,a in enumerate(names):
            for b in names[i+1:]:
                u=methods[a]|methods[b]
                if u: pairs[(t,a,b)].append(len(methods[a]&methods[b])/len(u))
    ranked=[(sum(v)/len(v),k,len(v)) for k,v in pairs.items() if len(v)>=minimum]
    return sorted(ranked,key=lambda x:(-x[0],x[1]))[:10]

def _table(head,rows):
    h="".join("<th>"+E(str(x))+"</th>" for x in head)
    b="".join("<tr>"+"".join("<td>"+E(str(x))+"</td>" for x in row)+"</tr>" for row in rows)
    if not b: b='<tr><td colspan="'+str(len(head))+'">Sem dados suficientes</td></tr>'
    return "<div style='overflow-x:auto'><table><thead><tr>"+h+"</tr></thead><tbody>"+b+"</tbody></table></div>"

def _section(title,body):
    return "<section><details><summary>"+E(title)+"</summary>"+body+"</details></section>"

def render(root,D):
    out=[]
    try:
        a,b=seals(root)
        out.append(_section("Rastreabilidade · código e dados",_table(["Item","Valor","Interpretação"],[
            ("Versão do código",code_version(root),"commit que gerou o painel"),
            ("Selo dos resultados limpos",a,"muda quando os resultados limpos mudam"),
            ("Selo dos palpites LIVE",b,"muda quando previsões ou outcomes LIVE mudam")])))
    except Exception as e: out.append(_section("Rastreabilidade · código e dados","<p>Indisponível: "+E(type(e).__name__)+"</p>"))
    try:
        p=h1_projection(root,D); fmt=lambda x:x.strftime("%d/%m/%Y") if x else "sem estimativa"
        rate=lambda x:f"{x:.2f}/dia" if x is not None else "sem base"
        body=_table(["Cenário","Ritmo estimado","Meta n="+str(D["h1"]["goal"])],[
            ("Avaliações H1 observadas",rate(p["observed_rate"]),fmt(p["observed_eta"])),
            ("Teto se todos os sorteios completos forem avaliados",rate(p["max_rate"]),fmt(p["max_eta"]))])
        a=minimum_detectable_effect(D["h1"]["n"]); b=minimum_detectable_effect(D["h1"]["goal"])
        body+="<p class=n>Faltam "+str(p["missing"])+" avaliações. Efeito mínimo detectável aproximado: "+(f"{a:.1f} p.p." if a is not None else "indisponível")+" na amostra atual e "+(f"{b:.1f} p.p." if b is not None else "indisponível")+" na meta. Cenários descritivos, não prazos garantidos.</p>"
        out.append(_section("Projeção da H1",body))
    except Exception as e: out.append(_section("Projeção da H1","<p>Indisponível: "+E(type(e).__name__)+"</p>"))
    try:
        draws=complete_draws(root); days=sorted({k[0] for k,_ in draws})
        if days:
            a,b=date.fromisoformat(days[0]),date.fromisoformat(days[-1]); period=(b-a).days+1
            unique=sum((D.get("audit",{}).get("unica") or {}).values()); comp=len(draws)
            body=_table(["Indicador","Valor","Leitura"],[
                ("Período",f"{a:%d/%m/%Y} a {b:%d/%m/%Y} ({period} dias)","primeiro ao último sorteio completo"),
                ("Dias com sorteio completo",f"{len(days)} de {period} ({100*len(days)/period:.1f}%)","cobertura observada"),
                ("Dias sem sorteio completo no intervalo",period-len(days),"não prova que havia sorteio esperado"),
                ("Sorteios completos",comp,"cinco posições sem ambiguidade"),
                ("Idade do último dia observado",max(0,(D["generated"].date()-b).days),"dias até a geração do painel"),
                ("Sorteios com fonte única (auditoria)",unique,"sem confirmação independente"),
                ("Divergências ativas",D.get("audit",{}).get("div",0),"não confundir com histórico em quarentena"),
                ("Linhas em quarentena",D.get("audit",{}).get("quar",0),"preservadas no histórico")])
        else: body="<p>Sem sorteios completos para medir a cobertura.</p>"
        out.append(_section("Qualidade e cobertura dos dados",body))
    except Exception as e: out.append(_section("Qualidade e cobertura dos dados","<p>Indisponível: "+E(type(e).__name__)+"</p>"))
    try:
        out.append(_section("Estabilidade dos palpites",_table(["Estratégia","Alvo","Previsões","Conjuntos distintos","Trocas consecutivas"],stability(root))+"<p class=n>Conjuntos repetidos tornam os acertos correlacionados; n de previsões não equivale necessariamente a n de evidências independentes.</p>"))
    except Exception as e: out.append(_section("Estabilidade dos palpites","<p>Indisponível: "+E(type(e).__name__)+"</p>"))
    try:
        rows=[(k[0],k[1],k[2],f"{100*m:.1f}%",n) for m,k,n in overlaps(root)]
        out.append(_section("Sobreposição entre estratégias",_table(["Alvo","Estratégia A","Estratégia B","Jaccard médio","Slots comparados"],rows)+"<p class=n>Jaccard = interseção ÷ união dos grupos previstos. Sobreposição alta indica estratégias semelhantes; não mede capacidade preditiva.</p>"))
    except Exception as e: out.append(_section("Sobreposição entre estratégias","<p>Indisponível: "+E(type(e).__name__)+"</p>"))
    return "".join(out)
