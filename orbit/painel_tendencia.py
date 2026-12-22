"""Frequência histórica com direção da curva e indicador separado de ocorrência."""
from __future__ import annotations

import html
import json


def load_events(st):
    """Retorna sorteios completos, únicos e sem ambiguidade nas cinco posições."""
    rows = st.execute(
        "SELECT draw_date,draw_time,position,MIN(grupo) "
        "FROM v_clean_results WHERE banca='PT-RIO' GROUP BY draw_date,draw_time,position "
        "HAVING COUNT(DISTINCT milhar)=1 AND COUNT(DISTINCT grupo)=1 "
        "ORDER BY draw_date,draw_time,position"
    )
    grouped = {}
    for day, slot, position, group in rows:
        if group is None or not 1 <= int(group) <= 25:
            continue
        grouped.setdefault((str(day), str(slot)), {})[int(position)] = int(group)
    events = []
    for (day, slot), positions in sorted(grouped.items()):
        if set(positions) == {1, 2, 3, 4, 5}:
            events.append({"date": day, "time": slot,
                           "groups": [positions[p] for p in range(1, 6)]})
    return events


def _rolling_rates(events, target, window=20):
    if target not in ("G1", "G2", "G3", "G4", "G5", "X5"):
        raise ValueError("alvo invalido")
    if not events:
        return {g: [] for g in range(1, 26)}
    positions = range(5) if target == "X5" else (int(target[1:]) - 1,)
    denominator_per_draw = len(positions)
    out = {g: [] for g in range(1, 26)}
    for end in range(len(events)):
        start = max(0, end - window + 1)
        sample = events[start:end + 1]
        den = len(sample) * denominator_per_draw
        counts = [0] * 26
        for event in sample:
            for p in positions:
                counts[event["groups"][p]] += 1
        for group in range(1, 26):
            out[group].append(100.0 * counts[group] / den if den else 0.0)
    return out


def _direction(series, threshold_pp=0.5):
    """Seta descritiva pela primeira e última quarta parte da curva completa."""
    if len(series) < 30:
        return {"arrow": "→", "label": "evidência insuficiente", "delta_pp": None}
    q = max(5, len(series) // 4)
    early = sum(series[:q]) / q
    late = sum(series[-q:]) / q
    delta = late - early
    if delta > threshold_pp:
        arrow, label = "↑", "tendendo a subir"
    elif delta < -threshold_pp:
        arrow, label = "↓", "tendendo a descer"
    else:
        arrow, label = "→", "mantendo"
    return {"arrow": arrow, "label": label, "delta_pp": delta}


def summarize(events, target, window=20):
    rates = _rolling_rates(events, target, window)
    positions = range(5) if target == "X5" else (int(target[1:]) - 1,)
    denom = len(events) * len(positions)
    counts = [0] * 26
    for event in events:
        for p in positions:
            counts[event["groups"][p]] += 1
    rows = []
    for group in range(1, 26):
        last_seen = next((i for i in range(len(events) - 1, -1, -1)
                          if group in [events[i]["groups"][p] for p in positions]), None)
        delay = len(events) if last_seen is None else len(events) - 1 - last_seen
        rows.append({
            "group": group, "count": counts[group],
            "rate": counts[group] / denom if denom else None,
            "delay": delay, "trend": _direction(rates[group]),
        })
    rows.sort(key=lambda x: (-(x["rate"] or 0), x["group"]))
    return {
        "target": target, "n_draws": len(events), "denominator": denom,
        "window": min(window, len(events)), "start": events[0]["date"] if events else None,
        "end": events[-1]["date"] if events else None, "rows": rows,
    }


def render(st, names=None, emojis=None):
    events = load_events(st)
    names = list(names or [f"Grupo {i:02d}" for i in range(1, 26)])
    emojis = list(emojis or [""] * 25)
    payload = json.dumps(events, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    safe = html.escape
    hours = sorted({x["time"] for x in events})
    hour_options = "".join(
        f'<label class="trend-chip"><input type="checkbox" value="{safe(h)}"><span>{safe(h)}</span></label>'
        for h in hours
    )
    names_json = json.dumps(names, ensure_ascii=False)
    emojis_json = json.dumps(emojis, ensure_ascii=False)
    body = """
      <p class=n>O gráfico azul mostra a frequência no histórico selecionado. A seta descreve somente a direção da curva completa: ↑ tendendo a subir, → mantendo, ↓ tendendo a descer. A bolinha vermelha (ON) é outro cálculo: só acende quando o modelo combinado melhora em validação temporal walk-forward contra todas as referências e estima probabilidade acima da base. OFF não significa impossível; significa que não há vantagem comprovada. Atraso sozinho nunca liga o sinal.</p>
      <div class="trend-controls">
        <label>Prêmio <select id=trend-target><option value=G1>1º prêmio</option><option value=G2>2º prêmio</option><option value=G3>3º prêmio</option><option value=G4>4º prêmio</option><option value=G5>5º prêmio</option><option value=X5>1º ao 5º</option></select></label>
        <label>Janela móvel / recente <select id=trend-window><option value=10>10 sorteios</option><option value=20 selected>20 sorteios</option><option value=50>50 sorteios</option><option value=107>107 sorteios</option></select></label>
        <div class=trend-filter><b>Horários</b><div id=trend-hours class=trend-chips>__HOURS__</div><small>Sem seleção = todos os horários observados.</small></div>
        <div class=trend-filter><b>Dias da semana</b><div id=trend-week class=trend-chips></div><small>Sem seleção = todos os dias.</small></div>
        <div class=trend-filter><b>Dias do mês</b><div id=trend-month class=trend-chips></div><small>Sem seleção = todos os dias.</small></div>
        <label>Início do histórico filtrado <output id=trend-start-out>0%</output><input id=trend-start type=range min=0 max=100 value=0 step=1></label>
        <label>Fim do histórico filtrado <output id=trend-end-out>100%</output><input id=trend-end type=range min=0 max=100 value=100 step=1></label>
      </div>
      <div id=trend-meta class=g></div>
      <div class=trend-legend><span><i class=trend-blue></i> frequência histórica</span><span>↑ / → / ↓ direção da curva</span><span>🔴 ON = vantagem validada</span><span>⚪ OFF = sem vantagem demonstrada</span></div>
      <div id=trend-table class=trend-list></div>
      <p class=n id=trend-note></p>
      <script>
      (function(){
        const DATA=__DATA__, NAMES=__NAMES__, EMOJIS=__EMOJIS__, $=id=>document.getElementById(id);
        const weekdays=['domingo','segunda-feira','terça-feira','quarta-feira','quinta-feira','sexta-feira','sábado'];
        const makeChips=(id,values,labels)=>{$(id).innerHTML=values.map((v,i)=>'<label class="trend-chip"><input type="checkbox" value="'+v+'"><span>'+labels[i]+'</span></label>').join('');};
        makeChips('trend-week',[0,1,2,3,4,5,6],weekdays);
        makeChips('trend-month',Array.from({length:31},(_,i)=>i+1),Array.from({length:31},(_,i)=>String(i+1).padStart(2,'0')));
        const checked=id=>Array.from($(id).querySelectorAll('input:checked')).map(x=>x.value);
        const pct=x=>x==null?'—':(100*x).toFixed(2)+'%';
        const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
        const positionsFor=target=>target==='X5'?[0,1,2,3,4]:[Number(target.slice(1))-1];
        function direction(series){
          if(series.length<30)return {arrow:'→',label:'evidência insuficiente',delta:null};
          const q=Math.max(5,Math.floor(series.length/4));
          const avg=a=>a.reduce((s,x)=>s+x,0)/a.length;
          const delta=avg(series.slice(-q))-avg(series.slice(0,q));
          return {arrow:delta>.5?'↑':delta<-.5?'↓':'→',
            label:delta>.5?'tendendo a subir':delta<-.5?'tendendo a descer':'mantendo',delta};
        }
        function posterior(values,a,b){
          if(!values.length)return a/(a+b);
          return (a+values.reduce((s,x)=>s+x,0))/(a+b+values.length);
        }
        function delayBucket(values){
          let d=0;
          for(let i=values.length-1;i>=0&&!values[i];i--)d++;
          return d<5?0:d<10?1:d<20?2:3;
        }
        function brier(pairs){
          if(!pairs.length)return null;
          return pairs.reduce((s,x)=>s+(x.p-x.y)*(x.p-x.y),0)/pairs.length;
        }
        function blockStats(diffs,seed){
          const n=diffs.length,block=5,reps=800;
          if(n<50)return null;
          let state=seed>>>0;
          const rand=()=>{state=(1664525*state+1013904223)>>>0;return state/4294967296;};
          const samples=[];
          for(let r=0;r<reps;r++){
            let sum=0,count=0;
            while(count<n){
              const start=Math.floor(rand()*Math.max(1,n-block+1));
              for(let k=0;k<block&&count<n;k++){sum+=diffs[start+k];count++;}
            }
            samples.push(sum/n);
          }
          samples.sort((a,b)=>a-b);
          return {lower:samples[Math.floor(.025*(samples.length-1))],
            p:(samples.filter(x=>x<=0).length+1)/(samples.length+1)};
        }
        function clamp(x){return Math.min(1,Math.max(0,x));}
        function blockVol(values){
          const rates=[];for(let i=0;i+4<values.length;i+=5)rates.push(values.slice(i,i+5).reduce((s,x)=>s+x,0)/5);
          if(rates.length<3)return 0;
          const avg=rates.reduce((s,x)=>s+x,0)/rates.length;
          return Math.sqrt(rates.reduce((s,x)=>s+(x-avg)*(x-avg),0)/rates.length);
        }
        function acceleration(values){
          if(values.length<30)return 0;
          const avg=a=>a.reduce((s,x)=>s+x,0)/a.length;
          const recent=avg(values.slice(-10)),medium=avg(values.slice(-20,-10)),older=avg(values.slice(-30,-20));
          return (recent-medium)-(medium-older);
        }
        function occurrence(rows,g,positions,window,target){
          const p0=target==='X5'?1-Math.pow(24/25,5):1/25;
          const alpha=p0*25,beta=(1-p0)*25;
          const hits=rows.map(e=>positions.some(p=>e.groups[p]===g)?1:0);
          const delayHistory=[[],[],[],[]],transitionHistory=[[],[]],forecasts=[];
          for(let i=0;i<hits.length;i++){
            const past=hits.slice(0,i),bucket=delayBucket(past),previous=past.length?past[past.length-1]:0;
            if(i>=40){
              const cumulative=posterior(past,alpha,beta);
              const medium=posterior(past.slice(-Math.min(50,past.length)),alpha,beta);
              const recent=posterior(past.slice(-Math.min(window,past.length)),alpha,beta);
              const delay=posterior(delayHistory[bucket],alpha,beta);
              const persistence=posterior(transitionHistory[previous],alpha,beta);
              const momentum=clamp(recent+(recent-medium));
              const accel=clamp(recent+acceleration(past));
              const vol=blockVol(past);
              const volatility=clamp(cumulative+(recent-cumulative)/(1+10*vol));
              const combined=.50*cumulative+.30*medium+.20*recent;
              forecasts.push({y:hits[i],chance:p0,cumulative,medium,recent,delay,
                momentum,acceleration:accel,volatility,persistence,combined});
            }
            if(past.length)transitionHistory[previous].push(hits[i]);
            delayHistory[bucket].push(hits[i]);
          }
          const cumulative=posterior(hits,alpha,beta);
          const medium=posterior(hits.slice(-Math.min(50,hits.length)),alpha,beta);
          const recent=posterior(hits.slice(-Math.min(window,hits.length)),alpha,beta);
          const probability=.50*cumulative+.30*medium+.20*recent;
          const names=['chance','cumulative','medium','recent','delay','momentum','acceleration','volatility','persistence'];
          const comboPairs=forecasts.map(x=>({p:x.combined,y:x.y}));
          const comboScore=brier(comboPairs),comparison={},pvalues={},scores={combined:comboScore};
          for(const name of names){
            scores[name]=brier(forecasts.map(x=>({p:x[name],y:x.y})));
            const diffs=forecasts.map(x=>(x[name]-x.y)*(x[name]-x.y)-(x.combined-x.y)*(x.combined-x.y));
            const stats=blockStats(diffs,20261222+g*97+positions.length*13+name.length);
            comparison[name]=stats?stats.lower:null;pvalues[name]=stats?stats.p:null;
          }
          const positives=forecasts.reduce((s,x)=>s+x.y,0),negatives=forecasts.length-positives;
          const enough=forecasts.length>=50&&positives>=8&&negatives>=8&&
            Object.values(comparison).every(x=>x!==null)&&Object.values(pvalues).every(x=>x!==null);
          const validatedRaw=enough&&Object.values(comparison).every(x=>x>0);
          const baseline=Math.max(cumulative,p0),delta=probability-baseline;
          return {indicator:'OFF',reason:'aguardando correção FDR',validated:false,validatedRaw,enough,
            probability,baseline,p0,delta,n:forecasts.length,positives,negatives,
            brier:comboScore,scores,comparison,pvalues};
        }
        function applyFdr(items){
          const names=['chance','cumulative','medium','recent','delay','momentum','acceleration','volatility','persistence'];
          const qmaps={};
          for(const name of names){
            const ranked=items.map(x=>({g:x.g,p:Number.isFinite(x.occ.pvalues[name])?x.occ.pvalues[name]:1})).sort((a,b)=>a.p-b.p);
            const map={};let q=1;
            for(let i=ranked.length-1;i>=0;i--){
              q=Math.min(q,ranked[i].p*ranked.length/(i+1));
              map[ranked[i].g]=Math.min(1,q);
            }
            qmaps[name]=map;
          }
          for(const item of items){
            const qvalues={};for(const name of names)qvalues[name]=qmaps[name][item.g]??null;
            const fdrOk=names.every(name=>qvalues[name]!==null&&qvalues[name]<.05);
            const validated=item.occ.enough&&item.occ.validatedRaw&&fdrOk;
            item.occ.qvalues=qvalues;item.occ.validated=validated;
            if(!item.occ.enough){item.occ.indicator='OFF';item.occ.reason='evidência insuficiente';}
            else if(!validated){item.occ.indicator='OFF';item.occ.reason='sem vantagem após correção entre 25 grupos';}
            else if(item.occ.delta<=.01){item.occ.indicator='OFF';item.occ.reason='sem aumento acima da referência';}
            else{item.occ.indicator='ON';item.occ.reason='vantagem walk-forward validada após correção';}
          }
        }
        function volatility(rows,g,positions){
          const rates=[];
          for(let i=0;i+4<rows.length;i+=5){
            let count=0;
            for(let j=i;j<i+5;j++)for(const p of positions)if(rows[j].groups[p]===g)count++;
            rates.push(100*count/(5*positions.length));
          }
          if(rates.length<3)return null;
          const avg=rates.reduce((s,x)=>s+x,0)/rates.length;
          return Math.sqrt(rates.reduce((s,x)=>s+(x-avg)*(x-avg),0)/rates.length);
        }
        function render(){
          const target=$('trend-target').value,window=Number($('trend-window').value);
          let rows=DATA.filter(e=>{
            const d=new Date(e.date+'T12:00:00Z'),h=checked('trend-hours'),w=checked('trend-week'),m=checked('trend-month');
            return (!h.length||h.includes(e.time))&&(!w.length||w.includes(String(d.getUTCDay())))&&(!m.length||m.includes(String(d.getUTCDate())));
          });
          let lo=Number($('trend-start').value),hi=Number($('trend-end').value);
          if(lo>hi){if(document.activeElement===$('trend-start')){$('trend-end').value=lo;hi=lo;}else{$('trend-start').value=hi;lo=hi;}}
          $('trend-start-out').textContent=lo+'%';$('trend-end-out').textContent=hi+'%';
          const a=Math.floor(rows.length*lo/100),b=Math.ceil(rows.length*hi/100);
          rows=lo===hi?[]:rows.slice(a,b);
          const positions=positionsFor(target),perDraw=positions.length;
          const recent=rows.slice(-Math.min(window,rows.length)),counts=Array(26).fill(0),recentCounts=Array(26).fill(0);
          const series=Array.from({length:26},()=>[]);
          for(let i=0;i<rows.length;i++){
            const sample=rows.slice(Math.max(0,i-window+1),i+1),den=sample.length*perDraw,local=Array(26).fill(0);
            sample.forEach(e=>positions.forEach(p=>local[e.groups[p]]++));
            for(let g=1;g<=25;g++)series[g].push(den?100*local[g]/den:0);
          }
          rows.forEach(e=>positions.forEach(p=>counts[e.groups[p]]++));
          recent.forEach(e=>positions.forEach(p=>recentCounts[e.groups[p]]++));
          const den=rows.length*perDraw,rden=recent.length*perDraw;
          const items=Array.from({length:25},(_,i)=>{
            const g=i+1,groupHits=rows.map(e=>positions.some(p=>e.groups[p]===g)?1:0);
            let delay=0;for(let j=groupHits.length-1;j>=0&&!groupHits[j];j--)delay++;
            let streak=0;if(groupHits.length){const last=groupHits[groupHits.length-1];for(let j=groupHits.length-1;j>=0&&groupHits[j]===last;j--)streak++;}
            const medium=rows.slice(-Math.min(50,rows.length)),mediumHits=medium.reduce((s,e)=>s+(positions.some(p=>e.groups[p]===g)?1:0),0);
            const recentEvents=recent.reduce((s,e)=>s+(positions.some(p=>e.groups[p]===g)?1:0),0);
            const momentum=rden&&medium.length?100*(recentEvents/recent.length-mediumHits/medium.length):null;
            const accel=100*acceleration(groupHits);
            const occ=occurrence(rows,g,positions,window,target);
            return {g,count:counts[g],rate:den?counts[g]/den:null,recent:recentCounts[g],recentRate:rden?recentCounts[g]/rden:null,
              delay,streak,streakState:groupHits.length&&groupHits[groupHits.length-1]?'ocorrências':'ausências',
              trend:direction(series[g]),momentum,accel,volatility:volatility(rows,g,positions),occ};
          }).sort((x,y)=>(y.rate??-1)-(x.rate??-1)||x.g-y.g);
          applyFdr(items);
          const maxRate=Math.max(0,...items.map(x=>x.rate||0));
          $('trend-meta').innerHTML=[['Sorteios completos',rows.length],['Observações posicionais',den],
            ['Período',rows.length?rows[0].date+' a '+rows[rows.length-1].date:'sem amostra'],
            ['Janela móvel',Math.min(window,rows.length)+' sorteios'],
            ['Previsões walk-forward',items[0]?.occ.n??0]].map(x=>'<div class=k><span>'+x[0]+'</span><b>'+x[1]+'</b></div>').join('');
          $('trend-table').innerHTML='<div class=trend-head><span>Rank / grupo</span><span>Frequência histórica</span><span>Últimos '+window+'</span><span>Sequência</span><span>Direção</span><span>Ocorrência</span><span>Diagnóstico</span></div>'+
            items.map((x,i)=>{
              const bar=maxRate?100*(x.rate||0)/maxRate:0,animal=NAMES[x.g-1]||('Grupo '+x.g),emoji=EMOJIS[x.g-1]||'';
              const dot=x.occ.indicator==='ON'?'🔴':'⚪',delta=x.trend.delta==null?'—':(x.trend.delta>0?'+':'')+x.trend.delta.toFixed(2)+' p.p.';
              const moment=x.momentum==null?'—':(x.momentum>0?'+':'')+x.momentum.toFixed(2)+' p.p.';
              const vol=x.volatility==null?'—':x.volatility.toFixed(2)+' p.p.';
              const qmax=x.occ.qvalues?Math.max(...Object.values(x.occ.qvalues)):null;
              return '<div class=trend-row><div class=trend-animal><b>'+(i+1)+'. '+String(x.g).padStart(2,'0')+' · '+esc(animal)+'</b><span>'+esc(emoji)+'</span></div>'+
                '<div class=trend-frequency><div class=trend-bar><i style="width:'+bar.toFixed(1)+'%"></i></div><small>'+x.count+' · '+pct(x.rate)+'</small></div>'+
                '<div><b>'+x.recent+'</b><small>'+pct(x.recentRate)+'</small></div>'+
                '<div><b>'+x.delay+' sorteios</b><small>'+x.streak+' '+x.streakState+' seguidas</small></div>'+
                '<div class=trend-direction><b>'+x.trend.arrow+'</b><small>'+esc(x.trend.label)+'</small><small>'+delta+'</small></div>'+
                '<div class=trend-occ><b>'+dot+' '+x.occ.indicator+'</b><small>'+esc(x.occ.reason)+'</small><small>'+pct(x.occ.probability)+' · base '+pct(x.occ.baseline)+'</small>'+
                '<details class=trend-validation><summary>Comparações OOS</summary>'+[['chance','acaso'],['cumulative','cumulativa'],['medium','média 50'],['recent','recente'],['delay','atraso'],['momentum','momentum'],['acceleration','aceleração'],['volatility','volatilidade'],['persistence','persistência']].map(([key,label])=>'<small>'+label+': Brier '+(x.occ.scores[key]==null?'—':x.occ.scores[key].toFixed(4))+' · q '+(x.occ.qvalues[key]==null?'—':x.occ.qvalues[key].toFixed(3))+'</small>').join('')+'</details></div>'+
                '<div><small>Momentum '+moment+'</small><small>Aceleração '+(x.accel>0?'+':'')+x.accel.toFixed(2)+' p.p.</small><small>Volatilidade '+vol+'</small><small>OOS n='+x.occ.n+' · Brier '+(x.occ.brier==null?'—':x.occ.brier.toFixed(4))+'</small><small>FDR qmax '+(qmax==null?'—':qmax.toFixed(3))+'</small></div></div>';
            }).join('');
          const enough=items.some(x=>x.occ.validated&&x.occ.indicator==='ON');
          $('trend-note').textContent=rows.length?
            'Todos os indicadores usam o mesmo recorte de datas, horários, dias e prêmio. A seta compara a primeira e a última quarta parte da curva móvel completa; abaixo de 30 sorteios fica neutra por evidência insuficiente. O sinal ON exige pelo menos 50 previsões fora da amostra, 8 ocorrências e 8 ausências, e limite inferior do bootstrap em blocos de 5 sorteios acima de zero contra acaso, frequência acumulada, média de 50, frequência recente, atraso, momentum, aceleração, volatilidade e persistência, com correção FDR de 5% entre os 25 grupos. O modelo combinado usa apenas taxas cumulativa, média de 50 e recente; atraso é somente referência comparativa. '+(enough?'Há pelo menos um grupo com vantagem validada neste recorte.':'Nenhum grupo atingiu critério de sinal ON neste recorte.')+' Para 1º ao 5º, a chance teórica usa independência entre posições como referência; a taxa acumulada observada também é exibida. OFF não significa que o grupo não possa sair.':
            'Sem dados para esta combinação de filtros; o painel não completa a amostra com outros horários ou posições.';
        }
        ['trend-target','trend-window','trend-start','trend-end'].forEach(id=>$(id).addEventListener('input',render));
        ['trend-hours','trend-week','trend-month'].forEach(id=>$(id).addEventListener('change',render));
        render();
      })();
      </script>
    """
    body = (body.replace("__DATA__", payload).replace("__HOURS__", hour_options)
            .replace("__NAMES__", names_json).replace("__EMOJIS__", emojis_json))
    css = """
    <style>
    .trend-controls{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:12px 0}
    .trend-filter{border:1px solid var(--line);border-radius:10px;padding:10px;min-width:0}
    .trend-chips{display:flex;flex-wrap:wrap;gap:6px;margin:7px 0}
    .trend-chip{display:inline-flex;align-items:center;gap:4px;padding:5px 7px;border:1px solid var(--line);border-radius:8px;background:var(--surface-2);font-size:11px}
    .trend-chip input{width:auto;margin:0}
    .trend-controls input[type=range]{width:100%}
    .trend-legend{display:flex;flex-wrap:wrap;gap:12px;font-size:11px;margin:8px 0;color:var(--muted)}
    .trend-blue{display:inline-block;width:14px;height:7px;background:#2563eb;border-radius:4px}
    .trend-list{overflow-x:auto;min-width:0}
    .trend-head,.trend-row{display:grid;grid-template-columns:minmax(135px,1.2fr) minmax(130px,1.3fr) minmax(80px,.7fr) minmax(95px,.8fr) minmax(110px,.9fr) minmax(175px,1.3fr) minmax(150px,1.1fr);gap:9px;align-items:center;min-width:920px}
    .trend-head{font-size:11px;font-weight:750;color:var(--muted);padding:8px;border-bottom:1px solid var(--line)}
    .trend-row{padding:9px 8px;border-bottom:1px solid var(--line);font-size:12px}
    .trend-row small{display:block;color:var(--muted);font-size:10px;margin-top:2px}
    .trend-animal{display:flex;gap:6px;align-items:center}
    .trend-frequency{min-width:0}
    .trend-bar{height:9px;background:var(--surface-2);border-radius:8px;overflow:hidden}
    .trend-bar i{display:block;height:100%;background:#2563eb;border-radius:8px}
    .trend-direction b{font-size:19px}
    .trend-occ b{font-size:13px}.trend-validation{margin-top:4px}.trend-validation summary{cursor:pointer;font-size:10px;color:var(--muted)}
    @media(max-width:650px){.trend-head,.trend-row{min-width:900px}}
    </style>
    """
    return f'<section id="tendencia-frequencia"><h2>Frequência histórica · direção da curva e ocorrência</h2>{css}{body}</section>'
