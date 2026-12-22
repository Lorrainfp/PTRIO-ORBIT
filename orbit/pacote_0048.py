"""Package 0048: read-only operational diagnostics, chi-square and CSV exports."""
import csv, html, json, math, os, sqlite3
from datetime import datetime, timedelta, timezone
E=html.escape
SP=timezone(timedelta(hours=-3))
def ro(p): return sqlite3.connect("file:"+os.path.abspath(p)+"?mode=ro",uri=True)
def jsonl(p):
    out=[]; bad=0
    if not os.path.isfile(p): return out,bad
    with open(p,encoding="utf-8") as f:
        for line in f:
            if not line.strip(): continue
            try:
                x=json.loads(line)
                if isinstance(x,dict): out.append(x)
                else: bad+=1
            except (ValueError,TypeError): bad+=1
    return out,bad
def gamma_q(a,x):
    if x<0 or a<=0: raise ValueError("argumentos invalidos")
    if x==0:return 1.0
    gln=math.lgamma(a); eps=3e-14; tiny=1e-300
    if x<a+1:
        ap=a; term=total=1/a
        for _ in range(10000):
            ap+=1; term*=x/ap; total+=term
            if abs(term)<abs(total)*eps: break
        return max(0.,min(1.,1-total*math.exp(-x+a*math.log(x)-gln)))
    b=x+1-a; c=1/tiny; d=1/max(b,tiny); h=d
    for i in range(1,10001):
        an=-i*(i-a); b+=2; d=an*d+b
        if abs(d)<tiny:d=tiny
        c=b+an/c
        if abs(c)<tiny:c=tiny
        d=1/d; delta=d*c; h*=delta
        if abs(delta-1)<eps:break
    return max(0.,min(1.,math.exp(-x+a*math.log(x)-gln)*h))
def chisquare_uniform(counts):
    v=[int(x) for x in counts]
    if len(v)<2 or any(x<0 for x in v): raise ValueError("contagens invalidas")
    n=sum(v)
    if not n:return {"n":0,"chi2":None,"df":len(v)-1,"p":None}
    e=n/len(v); x=sum((z-e)**2/e for z in v); df=len(v)-1
    return {"n":n,"chi2":x,"df":df,"p":gamma_q(df/2,x/2)}
def draws(store):
    c=ro(store)
    try: rows=c.execute("SELECT draw_date,draw_time,position,MIN(grupo) FROM v_clean_results GROUP BY draw_date,draw_time,position HAVING COUNT(DISTINCT milhar)=1 AND COUNT(DISTINCT grupo)=1 ORDER BY draw_date,draw_time,position").fetchall()
    finally:c.close()
    d={}
    for day,slot,pos,g in rows:
        if g is not None and 1<=int(g)<=25:d.setdefault((day,slot),{})[int(pos)]=int(g)
    complete=[(k,v) for k,v in sorted(d.items()) if set(v)=={1,2,3,4,5}]
    return d,complete
def uniformity(store):
    _,complete=draws(store)
    counts={f"G{p}":[0]*25 for p in range(1,6)}
    counts["X5"]=[0]*25
    for _,pos in complete:
        for p in range(1,6):
            group=int(pos[p])
            counts[f"G{p}"][group-1]+=1
            counts["X5"][group-1]+=1
    return {"draws":len(complete),**{target:chisquare_uniform(values) for target,values in counts.items()}}
def export_csv(root,store,lab,outdir):
    os.makedirs(outdir,exist_ok=True); p=os.path.join(outdir,"previsoes_live.csv"); r=os.path.join(outdir,"resultados_limpos.csv")
    c=ro(lab)
    try:
        with open(p,"w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f,delimiter=";");w.writerow(["data","horario","estrategia","alvo","k","grupos","criado_em","hit"])
            for x in c.execute("SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.k,p.picks,p.created_at,o.hit FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' ORDER BY p.draw_date,p.draw_slot,p.predictor,p.target"):w.writerow(x)
    finally:c.close()
    c=ro(store)
    try:
        with open(r,"w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f,delimiter=";");w.writerow(["data","horario","posicao","milhar","grupo","fonte"])
            for x in c.execute("SELECT o.draw_date,o.draw_time,o.position,o.milhar,o.grupo,r.source_name FROM v_clean_results o LEFT JOIN raw_sources r ON r.id=o.raw_id ORDER BY o.draw_date,o.draw_time,o.position,o.milhar"):w.writerow(x)
    finally:c.close()
    return os.path.relpath(p,root),os.path.relpath(r,root)
def health(root):
    runs,b1=jsonl(os.path.join(root,"data","runs.jsonl")); logs,b2=jsonl(os.path.join(root,"data","raw_in","COLETA_AUTOMATICA","COLETA_LOG.jsonl"))
    now=datetime.now(SP).timestamp(); recent=[]
    for x in runs:
        stamp=x.get("created_at") or x.get("started_at") or x.get("timestamp") or x.get("time")
        try:
            ts=float(stamp) if isinstance(stamp,(int,float)) else datetime.fromisoformat(str(stamp).replace("Z","+00:00")).timestamp()
            if ts>=now-86400:recent.append(x)
        except (ValueError,TypeError,OverflowError):pass
    mins=0.
    for x in recent:
        v=x.get("duration_minutes",x.get("minutes"))
        if v is not None:
            try:mins+=max(0,float(v))
            except (ValueError,TypeError):pass
        elif x.get("duration_seconds") is not None:
            try:mins+=max(0,float(x["duration_seconds"])/60)
            except (ValueError,TypeError):pass
    return {"runs24":len(recent),"minutes24":mins,"bad":b1+b2,"runs":len(runs),"logs":len(logs)}
def render(root,D):
    h=health(root); blocks=['<div id="pacote-0048"></div>']
    blocks.append('<section><h2>Pacote 0048 · Saúde da rotina</h2><p>Execuções em 24 h: <b>%d</b> · minutos explicitamente registrados: <b>%.1f</b></p><p>Registros runs: %d · coleta: %d · JSONL inválido: %d.</p><p class="note">Minutos são estimativa baseada apenas em duração presente nos logs; não substitui faturamento do Actions.</p></section>'%(h["runs24"],h["minutes24"],h["runs"],h["logs"],h["bad"]))
    fr=[]
    for name,v in (D.get("sources") or {}).items():
        last=v[3] if len(v)>3 else None; age=None
        try:age=max(0,(datetime.now(SP).date()-datetime.strptime(str(last)[:10],"%Y-%m-%d").date()).days)
        except (ValueError,TypeError):pass
        label="sem data" if age is None else "%d dia(s)%s"%(age," · PARADA" if age>2 else "")
        fr.append("<tr><td>%s</td><td>%s</td><td class=%s>%s</td></tr>"%(E(name),E(last or "-"),"no" if age is None or age>2 else "ok",E(label)))
    blocks.append('<section><h2>Frescor das fontes</h2><table><tr><th>Fonte</th><th>Último registro</th><th>Idade</th></tr>%s</table></section>'%("".join(fr) or "<tr><td colspan=3>Sem fontes disponíveis</td></tr>"))
    store=os.path.join(root,"data","store","data.db"); lab=os.path.join(root,"data","lab","lab.db")
    _,complete=draws(store); days=sorted({k[0] for k,_ in complete}); missing=[]
    if days:
        cur=datetime.strptime(days[0],"%Y-%m-%d").date(); end=datetime.strptime(days[-1],"%Y-%m-%d").date(); seen=set(days)
        while cur<=end:
            if cur.isoformat() not in seen:missing.append(cur.isoformat())
            cur+=timedelta(days=1)
    blocks.append('<section><h2>Lacunas candidatas de coleta</h2><p>Dias sem sorteio completo no intervalo observado: <b>%s</b></p><p class=note>Ausência de registro completo não prova que havia sorteio esperado; validar calendário oficial antes de classificar falha.</p></section>'%E(", ".join(missing) if missing else "Nenhum dia ausente no intervalo."))
    u=uniformity(store)
    def fmt(x):return "sem amostra" if x["p"] is None else "χ²=%.3f; gl=%d; p=%.4f; n=%d"%(x["chi2"],x["df"],x["p"],x["n"])
    target_labels = {
        "G1": "1º prêmio", "G2": "2º prêmio", "G3": "3º prêmio",
        "G4": "4º prêmio", "G5": "5º prêmio", "X5": "1º ao 5º",
    }
    rows_uniformity="".join(
        "<tr><td>%s</td><td>%s</td></tr>"%(E(target_labels[target]),fmt(u[target]))
        for target in ("G1","G2","G3","G4","G5","X5")
    )
    blocks.append('<section><h2>Uniformidade por posição e agregado</h2><table><tr><th>Alvo</th><th>Qui-quadrado · 25 grupos</th></tr>'+rows_uniformity+'</table><p class=note>G1–G5 são posições individuais; X5 agrega as cinco posições (denominador n × 5). O G5 do laboratório legado é agregado e não é interpretado como quinto prêmio. Compatibilidade com uniformidade não prova aleatoriedade nem capacidade preditiva.</p></section>')
    a,b=export_csv(root,store,lab,os.path.join(root,"site","exports"))
    # O index.html esta dentro de site/: os links devem ser relativos a essa pasta,
    # nao a raiz do repositorio (site/exports/... criaria site/site/exports/...).
    a=os.path.relpath(os.path.join(root,a),os.path.join(root,"site"))
    b=os.path.relpath(os.path.join(root,b),os.path.join(root,"site"))
    blocks.append('<section><h2>Exportar CSV</h2><p><a download href="%s">Previsões LIVE</a> · <a download href="%s">Resultados limpos</a></p><p class=note>Arquivos derivados; bancos consultados em modo somente leitura.</p></section>'%(E(a),E(b)))
    return "".join(blocks)
