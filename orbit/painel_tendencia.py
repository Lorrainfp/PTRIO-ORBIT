"""Tendencia descritiva do grafico de frequencia por alvo e filtros cronologicos.

G1..G5 = uma posicao especifica; X5 = cinco observacoes por sorteio.
A seta descreve a inclinacao da frequencia movel historica. Nao estima
probabilidade de ocorrencia nem trata atraso como evento devido.
"""
from __future__ import annotations

import html
import json
import math
from datetime import date


def load_events(st):
    """Retorna somente sorteios completos, unicos e sem ambiguidade por posicao."""
    rows = st.execute(
        "SELECT draw_date,draw_time,position,MIN(grupo) "
        "FROM v_clean_results GROUP BY draw_date,draw_time,position "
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
    denominator_per_draw = 5 if target == "X5" else 1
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
    """Compara medias do primeiro e ultimo quarto da janela recente da serie movel."""
    if len(series) < 8:
        return {"arrow": "→", "label": "amostra insuficiente", "delta_pp": None}
    width = max(8, math.ceil(len(series) * 0.60))
    recent = series[-width:]
    q = max(2, len(recent) // 4)
    early = sum(recent[:q]) / q
    late = sum(recent[-q:]) / q
    delta = late - early
    if delta > threshold_pp:
        arrow, label = "↑", "frequencia fortalecendo"
    elif delta < -threshold_pp:
        arrow, label = "↓", "frequencia enfraquecendo"
    else:
        arrow, label = "→", "sem direcao consistente"
    return {"arrow": arrow, "label": label, "delta_pp": delta}


def summarize(events, target, window=20):
    rates = _rolling_rates(events, target, window)
    denom = len(events) * (5 if target == "X5" else 1)
    counts = [0] * 26
    positions = range(5) if target == "X5" else (int(target[1:]) - 1,)
    for event in events:
        for p in positions:
            counts[event["groups"][p]] += 1
    recent = events[-min(20, len(events)):]
    recent_den = len(recent) * (5 if target == "X5" else 1)
    recent_counts = [0] * 26
    for event in recent:
        for p in positions:
            recent_counts[event["groups"][p]] += 1
    rows = []
    for group in range(1, 26):
        last_seen = next((i for i in range(len(events) - 1, -1, -1)
                          if group in [events[i]["groups"][p] for p in positions]), None)
        delay = len(events) if last_seen is None else len(events) - 1 - last_seen
        trend = _direction(rates[group])
        rows.append({
            "group": group, "count": counts[group],
            "rate": counts[group] / denom if denom else None,
            "recent_count": recent_counts[group],
            "recent_rate": recent_counts[group] / recent_den if recent_den else None,
            "delay": delay, "trend": trend,
        })
    rows.sort(key=lambda x: (-(x["rate"] or 0), x["group"]))
    return {
        "target": target, "n_draws": len(events), "denominator": denom,
        "window": min(window, len(events)), "start": events[0]["date"] if events else None,
        "end": events[-1]["date"] if events else None, "rows": rows,
    }


def render(st):
    events = load_events(st)
    payload = json.dumps(events, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    safe = html.escape
    hours = sorted({x["time"] for x in events})
    hour_options = "".join(
        f'<label class="trend-chip"><input type="checkbox" value="{safe(h)}"><span>{safe(h)}</span></label>'
        for h in hours
    )
    body = """
      <p class=n>Indicador descritivo da direcao da frequencia movel no historico filtrado. ↑ fortalece; → sem direcao consistente; ↓ enfraquece. A seta nao significa que o grupo esta mais ou menos propenso a sair no proximo sorteio. Atraso e frequencia passada nao tornam um evento devido.</p>
      <div class="trend-controls">
        <label>Alvo <select id=trend-target><option value=G1>G1 · 1º prêmio</option><option value=G2>G2 · 2º prêmio</option><option value=G3>G3 · 3º prêmio</option><option value=G4>G4 · 4º prêmio</option><option value=G5>G5 · 5º prêmio</option><option value=X5>X5 · agregado dos cinco</option></select></label>
        <label>Janela móvel <select id=trend-window><option value=10>10 sorteios</option><option value=20 selected>20 sorteios</option><option value=50>50 sorteios</option><option value=107>107 sorteios</option></select></label>
        <div class=trend-filter><b>Horários</b><div id=trend-hours class=trend-chips>__HOURS__</div><small>Sem seleção = todos os horários observados.</small></div>
        <div class=trend-filter><b>Dias da semana</b><div id=trend-week class=trend-chips></div><small>Sem seleção = todos os dias.</small></div>
        <div class=trend-filter><b>Dias do mês</b><div id=trend-month class=trend-chips></div><small>Sem seleção = todos os dias.</small></div>
        <label>Início do histórico filtrado <output id=trend-start-out>0%</output><input id=trend-start type=range min=0 max=100 value=0 step=1></label>
        <label>Fim do histórico filtrado <output id=trend-end-out>100%</output><input id=trend-end type=range min=0 max=100 value=100 step=1></label>
      </div>
      <div id=trend-meta class=g></div><div id=trend-table style="overflow-x:auto"></div>
      <p class=n id=trend-note></p>
      <script>
      (function(){
        const DATA=__DATA__, $=id=>document.getElementById(id);
        const weekdays=['domingo','segunda-feira','terça-feira','quarta-feira','quinta-feira','sexta-feira','sábado'];
        const makeChips=(id,values,labels)=>{$(id).innerHTML=values.map((v,i)=>'<label class="trend-chip"><input type="checkbox" value="'+v+'"><span>'+labels[i]+'</span></label>').join('');};
        makeChips('trend-week',[0,1,2,3,4,5,6],weekdays);
        makeChips('trend-month',Array.from({length:31},(_,i)=>i+1),Array.from({length:31},(_,i)=>String(i+1).padStart(2,'0')));
        const checked=id=>Array.from($(id).querySelectorAll('input:checked')).map(x=>x.value);
        const pct=x=>x==null?'—':(100*x).toFixed(2)+'%';
        const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
        function direction(series){
          if(series.length<8)return {arrow:'→',label:'amostra insuficiente',delta:null};
          const width=Math.max(8,Math.ceil(series.length*.60)),r=series.slice(-width),q=Math.max(2,Math.floor(r.length/4));
          const avg=a=>a.reduce((s,x)=>s+x,0)/a.length,delta=avg(r.slice(-q))-avg(r.slice(0,q));
          return {arrow:delta>.5?'↑':delta<-.5?'↓':'→',label:delta>.5?'fortalecendo':delta<-.5?'enfraquecendo':'sem direção consistente',delta};
        }
        function render(){
          const target=$('trend-target').value,window=Number($('trend-window').value);
          let rows=DATA.filter(e=>{
            const d=new Date(e.date+'T12:00:00Z'),h=checked('trend-hours'),w=checked('trend-week'),m=checked('trend-month');
            return (!h.length||h.includes(e.time))&&(!w.length||w.includes(String(d.getUTCDay())))&&(!m.length||m.includes(String(d.getUTCDate())));
          });
          const lo=Number($('trend-start').value),hi=Number($('trend-end').value);
          $('trend-start-out').textContent=lo+'%';$('trend-end-out').textContent=hi+'%';
          const a=Math.floor(rows.length*lo/100),b=Math.ceil(rows.length*hi/100);
          rows=lo>=hi?[]:rows.slice(a,b);
          const positions=target==='X5'?[0,1,2,3,4]:[Number(target.slice(1))-1],perDraw=positions.length;
          const recent=rows.slice(-Math.min(20,rows.length)),counts=Array(26).fill(0),recentCounts=Array(26).fill(0);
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
            const g=i+1,last=rows.map((e,j)=>positions.some(p=>e.groups[p]===g)?j:-1).filter(x=>x>=0).pop();
            return {g,count:counts[g],rate:den?counts[g]/den:null,recent:recentCounts[g],recentRate:rden?recentCounts[g]/rden:null,delay:last==null?rows.length:rows.length-1-last,trend:direction(series[g])};
          }).sort((x,y)=>(y.rate??-1)-(x.rate??-1)||x.g-y.g);
          $('trend-meta').innerHTML=[['Sorteios completos',rows.length],['Observações',den],['Período',rows.length?rows[0].date+' a '+rows[rows.length-1].date:'sem amostra'],['Janela móvel',Math.min(window,rows.length)+' sorteios']].map(x=>'<div class=k><span>'+x[0]+'</span><b>'+x[1]+'</b></div>').join('');
          $('trend-table').innerHTML='<table><thead><tr><th>Rank</th><th>Grupo</th><th>Frequência</th><th>Últimos 20</th><th>Atraso</th><th>Tendência</th><th>Variação</th></tr></thead><tbody>'+items.map((x,i)=>'<tr><td>'+(i+1)+'</td><td><b>'+String(x.g).padStart(2,'0')+'</b></td><td>'+x.count+' · '+pct(x.rate)+'</td><td>'+x.recent+' · '+pct(x.recentRate)+'</td><td>'+x.delay+' sorteios</td><td><b>'+x.trend.arrow+'</b> '+esc(x.trend.label)+'</td><td>'+(x.trend.delta==null?'—':(x.trend.delta>0?'+':'')+x.trend.delta.toFixed(2)+' p.p.')+'</td></tr>').join('')+'</tbody></table>';
          $('trend-note').textContent=rows.length?'Denominador: '+den+' observações ('+rows.length+' sorteios × '+perDraw+' posição(ões)). A taxa recente usa até 20 sorteios. A tendência compara médias da primeira e última quarta parte da série de frequências móveis; limite de 0,5 ponto percentual. O atraso conta sorteios sem ocorrência e não aumenta a chance teórica de saída.':'Sem dados para esta combinação de filtros; o painel não completa a amostra com outros horários ou posições.';
        }
        ['trend-target','trend-window','trend-start','trend-end'].forEach(id=>$(id).addEventListener('input',render));
        ['trend-hours','trend-week','trend-month'].forEach(id=>$(id).addEventListener('change',render));
        render();
      })();
      </script>
    """
    body = body.replace("__DATA__", payload).replace("__HOURS__", hour_options)
    css = """
    <style>
    .trend-controls{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:12px 0}
    .trend-filter{border:1px solid var(--line);border-radius:10px;padding:10px;min-width:0}
    .trend-chips{display:flex;flex-wrap:wrap;gap:6px;margin:7px 0}
    .trend-chip{display:inline-flex;align-items:center;gap:4px;padding:5px 7px;border:1px solid var(--line);border-radius:8px;background:var(--surface-2);font-size:11px}
    .trend-chip input{width:auto;margin:0}
    .trend-controls input[type=range]{width:100%}
    </style>
    """
    return f'<section id="tendencia-frequencia"><h2>Tendência da frequência · estudo descritivo</h2>{css}{body.replace("__DATA__", payload)}</section>'
