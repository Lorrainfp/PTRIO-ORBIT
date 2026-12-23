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
    _,complete=draws(store); a=[0]*25;b=[0]*25
    for _,pos in complete:
        a[pos[1]-1]+=1
        for p in range(1,6):b[pos[p]-1]+=1
    return {"draws":len(complete),"g1":chisquare_uniform(a),"g5":chisquare_uniform(b)}
def export_csv(root,store,lab,outdir):
    os.makedirs(outdir,exist_ok=True); p=os.path.join(outdir,"previsoes_live.csv"); r=os.path.join(outdir,"resultados_limpos.csv")
    c=ro(lab)
    try:
        with open(p,"w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f,delimiter=";");w.writerow(["data","horario","estrategia","alvo","k","grupos","criado_em","hit"])
            for x in c.execute(
                "SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.k,p.picks,p.created_at,o.hit "
                "FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' "
                "AND NOT (p.target='TODOS' AND p.k=3 AND EXISTS ("
                "SELECT 1 FROM preds p2 WHERE p2.mode=p.mode AND p2.draw_date=p.draw_date "
                "AND p2.draw_slot=p.draw_slot AND p2.predictor=p.predictor AND p2.target='TODOS' AND p2.k=2)) "
                "ORDER BY p.draw_date,p.draw_slot,p.predictor,p.target"
            ):w.writerow(x)
    finally:c.close()
    c=ro(store)
    try:
        with open(r,"w",newline="",encoding="utf-8-sig") as f:
            w=csv.writer(f,delimiter=";");w.writerow(["data","horario","posicao","milhar","grupo","fonte"])
            for x in c.execute("SELECT o.draw_date,o.draw_time,o.position,o.milhar,o.grupo,r.source_name FROM v_clean_results o LEFT JOIN raw_sources r ON r.id=o.raw_id ORDER BY o.draw_date,o.draw_time,o.position,o.milhar"):w.writerow(x)
    finally:c.close()
    return os.path.relpath(p,root),os.path.relpath(r,root)
def _epoch(record):
    """Lê timestamps reais dos dois JSONL sem confundir epoch com data ISO."""
    for key in ("ts", "created_at", "started_at", "timestamp", "time"):
        value = record.get(key)
        if value in (None, ""):
            continue
        try:
            if isinstance(value, (int, float)) or str(value).strip().replace(".", "", 1).isdigit():
                return float(value)
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=SP)
            return dt.timestamp()
        except (ValueError, TypeError, OverflowError, OSError):
            continue
    return None


def health(root, now=None):
    """Execuções Actions e tentativas/capturas de fonte são métricas distintas."""
    runs, b1 = jsonl(os.path.join(root, "data", "runs.jsonl"))
    logs, b2 = jsonl(os.path.join(root, "data", "raw_in", "COLETA_AUTOMATICA", "COLETA_LOG.jsonl"))
    now = datetime.now(SP).timestamp() if now is None else float(now)
    cutoff = now - 86400
    recent_runs = [x for x in runs if (_epoch(x) is not None and cutoff <= _epoch(x) <= now)]
    recent_logs = [x for x in logs if (_epoch(x) is not None and cutoff <= _epoch(x) <= now + 300)]
    saved = [x for x in recent_logs if str(x.get("resultado", "")).strip().lower() == "salvo"]
    mins = 0.0
    for x in recent_runs:
        if x.get("duration_minutes", x.get("minutes")) is not None:
            try:
                mins += max(0.0, float(x.get("duration_minutes", x.get("minutes"))))
            except (ValueError, TypeError):
                pass
        else:
            seconds = x.get("duration_seconds", x.get("seg"))
            try:
                if seconds is not None:
                    mins += max(0.0, float(seconds) / 60.0)
            except (ValueError, TypeError):
                pass
    return {
        "runs24": len(recent_runs), "minutes24": mins,
        "attempts24": len(recent_logs), "captures24": len(saved),
        "bad": b1 + b2, "runs": len(runs), "logs": len(logs),
    }
def render(root,D):
    h=health(root); blocks=['<div id="pacote-0048"></div>']
    blocks.append('<section><h2>Saúde da rotina · últimas 24 horas</h2><p>Execuções do GitHub Actions: <b>%d</b> · capturas salvas: <b>%d</b> · tentativas de coleta: <b>%d</b></p><p>Tempo registrado: <b>%.1f min</b> · histórico de execuções: %d · registros de coleta: %d · linhas JSONL inválidas: %d.</p><p class="note">Execução é uma rotina registrada em data/runs.jsonl; captura é uma consulta de fonte registrada em COLETA_LOG.jsonl. São contadores independentes. Minutos usam duração registrada, sem estimar tempo não informado.</p></section>'%(h["runs24"],h["captures24"],h["attempts24"],h["minutes24"],h["runs"],h["logs"],h["bad"]))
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
    blocks.append('<section><h2>Teste de uniformidade dos grupos</h2><p>1º prêmio G1: <b>%s</b></p><p>TODOS (agregado dos cinco prêmios): <b>%s</b></p><p class=note>Qui-quadrado de aderência com 25 categorias equiprováveis. Compatibilidade não prova aleatoriedade nem capacidade preditiva.</p></section>'%(fmt(u["g1"]),fmt(u["g5"])))
    a,b=export_csv(root,store,lab,os.path.join(root,"site","exports"))
    # O index.html esta dentro de site/: os links devem ser relativos a essa pasta,
    # nao a raiz do repositorio (site/exports/... criaria site/site/exports/...).
    a=os.path.relpath(os.path.join(root,a),os.path.join(root,"site"))
    b=os.path.relpath(os.path.join(root,b),os.path.join(root,"site"))
    blocks.append('<section><h2>Exportar CSV</h2><p><a download href="%s">Previsões LIVE</a> · <a download href="%s">Resultados limpos</a></p><p class=note>Arquivos derivados; bancos consultados em modo somente leitura.</p></section>'%(E(a),E(b)))
    return "".join(blocks)
