const $=s=>document.querySelector(s),h=window.ORBIT_SECURITY.escapeHtml,S={rows:[],filtered:[],universe:"PTI_REGULAR",target:"TODOS",cloudReady:false,cloudIssues:[],windowMeta:null,cloudHealth:null,historicalCoverage:[],calendarEvidence:[],backfillCoverage:[],engineRuns:[],engineScores:[],forecasts:[],forecastScores:[],forecastPerformanceByEngine:[],forecastPerformanceSystem:[],forecastPerformanceByEngineSlot:[],forecastPerformanceSystemSlot:[],stageHealth:[],forecastTarget:'TODOS'};const DB="ptrio-orbit-local-v1",STORE="records";
function dbopen(){return new Promise((ok,no)=>{let r=indexedDB.open(DB,1);r.onupgradeneeded=()=>r.result.createObjectStore(STORE,{keyPath:"id"});r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)})}
async function save(rows){let d=await dbopen();await new Promise((ok,no)=>{let t=d.transaction(STORE,"readwrite");rows.forEach(x=>t.objectStore(STORE).put(x));t.oncomplete=ok;t.onerror=()=>no(t.error)});d.close()}
async function loadCloud(){
const cfg=window.ORBIT_CONFIG||{};if(!cfg.url||!cfg.anonKey)return null;
const headers={apikey:cfg.anonKey};
const url=cfg.url.replace(/\/$/,"");
const dp=Object.fromEntries(new Intl.DateTimeFormat("en-CA",{timeZone:"America/Sao_Paulo",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date()).map(x=>[x.type,x.value]));const today=dp.year+"-"+dp.month+"-"+dp.day;
const [events,health,coverage,calendar,backfill,engineRuns,forecasts,performanceByEngine,performanceSystem,performanceByEngineSlot,performanceSystemSlot,stageHealth]=await Promise.all([
fetch(url+"/rest/v1/orbit_dashboard_events?select=id,universe,draw_date,draw_slot,status,prizes&universe=in.(PTI_REGULAR,FEDERAL_OFICIAL)&status=eq.OFFICIAL_CONFIRMED&order=draw_date.asc,draw_slot.asc&limit=40000",{headers}),
fetch(url+"/rest/v1/orbit_service_health_complete?select=*",{headers}),
fetch(url+"/rest/v1/orbit_historical_coverage?select=*",{headers}),
fetch(url+"/rest/v1/orbit_observed_calendar?select=*&order=observed_year.asc,weekday.asc,draw_slot.asc&limit=1000",{headers}),
fetch(url+"/rest/v1/orbit_backfill_coverage?select=*",{headers}),
fetch(url+"/rest/v1/orbit_engine_dashboard?select=*&slot=is.null&order=created_at.desc&limit=500",{headers}),
fetch(url+"/rest/v1/orbit_forecast_dashboard?select=*&target_date=gte."+today+"&order=target_date.asc,target_slot.asc&limit=2000",{headers}),
fetch(url+"/rest/v1/orbit_forecast_performance_by_engine?select=*&order=universe.asc,engine_id.asc,target.asc",{headers}),
fetch(url+"/rest/v1/orbit_forecast_performance_system?select=*&order=universe.asc,target.asc",{headers}),
fetch(url+"/rest/v1/orbit_forecast_performance_by_engine_slot?select=*&order=universe.asc,engine_id.asc,target.asc,target_slot.asc",{headers}),
fetch(url+"/rest/v1/orbit_forecast_performance_system_slot?select=*&order=universe.asc,target.asc,target_slot.asc",{headers}),
fetch(url+"/rest/v1/orbit_stage_health?select=*&order=component.asc,stage.asc",{headers})
]);
const critical=[["eventos",events],["saúde",health],["cobertura histórica",coverage],["calendário",calendar],["backfill",backfill],["motores",engineRuns],["previsões",forecasts],["desempenho por motor",performanceByEngine],["desempenho geral",performanceSystem],["desempenho por horário",performanceByEngineSlot],["desempenho geral por horário",performanceSystemSlot],["telemetria",stageHealth]];S.cloudIssues=critical.filter(([name,response])=>!response.ok).map(([name,response])=>name+" (HTTP "+response.status+")");S.cloudReady=S.cloudIssues.length===0;
if(!events.ok)throw new Error("Banco central: "+events.status);
const raw=await events.json();S.cloudHealth=health.ok?(await health.json())[0]||null:null;S.historicalCoverage=coverage.ok?await coverage.json():[];S.calendarEvidence=calendar.ok?await calendar.json():[];S.backfillCoverage=backfill.ok?await backfill.json():[];
S.engineRuns=engineRuns.ok?await engineRuns.json():[];S.engineScores=[];
if(S.engineRuns.length){const ids=S.engineRuns.map(x=>x.id);const q=encodeURIComponent("("+ids.join(",")+")");const sr=await fetch(url+"/rest/v1/orbit_engine_score_dashboard?select=*&engine_run_id=in."+q+"&order=engine_id.asc,rank.asc&limit=5000",{headers});S.engineScores=sr.ok?await sr.json():[];if(!sr.ok)S.cloudIssues.push("classificação dos motores (HTTP "+sr.status+")");}
const future=forecasts.ok?await forecasts.json():[];S.forecasts=future;S.forecastScores=[];S.forecastPerformanceByEngine=performanceByEngine.ok?await performanceByEngine.json():[];S.forecastPerformanceSystem=performanceSystem.ok?await performanceSystem.json():[];S.forecastPerformanceByEngineSlot=performanceByEngineSlot.ok?await performanceByEngineSlot.json():[];S.forecastPerformanceSystemSlot=performanceSystemSlot.ok?await performanceSystemSlot.json():[];S.stageHealth=stageHealth.ok?await stageHealth.json():[];
if(S.forecasts.length){const ids=S.forecasts.map(x=>x.id);const chunks=[];for(let i=0;i<ids.length;i+=100)chunks.push(ids.slice(i,i+100));const pages=await Promise.all(chunks.map(async chunk=>{const q=encodeURIComponent("("+chunk.join(",")+")");const r=await fetch(url+"/rest/v1/orbit_forecast_score_dashboard?select=*&forecast_id=in."+q+"&order=engine_id.asc,target.asc,rank.asc&limit=2500",{headers});return{ok:r.ok,status:r.status,rows:r.ok?await r.json():[]};}));if(pages.some(x=>!x.ok))S.cloudIssues.push("ranking dos palpites (consulta parcial)");S.forecastScores=pages.flatMap(x=>x.rows);}S.cloudReady=S.cloudIssues.length===0;
return raw.map(e=>{const p=Array(5).fill(null);(e.prizes||[]).forEach(x=>{if(x.position>=1&&x.position<=5)p[x.position-1]=x});
const prizes=p.map(x=>x?.milhar||"");const groups=p.map(x=>x?.group??null);
return{id:"cloud:"+e.id,date:e.draw_date,time:String(e.draw_slot).slice(0,5),universe:e.universe,source:"Histórico central homologado",prizes,groups,valid:groups.every(g=>g>=1&&g<=25)&&prizes.every(x=>/^\d{4}$/.test(x)&&x!=="0000"),status:"OFFICIAL_CONFIRMED"};});
}
async function load(){try{let d=await dbopen();const local=await new Promise((ok,no)=>{let r=d.transaction(STORE).objectStore(STORE).getAll();r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});d.close();S.rows=local;
try{const cloud=await loadCloud();if(cloud){S.rows=cloud.concat(local)}}catch(e){console.warn("Falha no banco central",e);S.cloudReady=false}
}catch(e){console.warn(e)}apply();const active=document.querySelector("[data-page].active");if(active&&active.dataset.page!=="overview")show(active.dataset.page);}
function csv(text){
let lines=text.replace(/^\uFEFF/,"").split(/\r?\n/).filter(Boolean);
if(!lines.length)return [];
let sep=(lines[0].match(/;/g)||[]).length>(lines[0].match(/,/g)||[]).length?";":",";
function split(s){let a=[],v="",q=false;for(let i=0;i<s.length;i++){let c=s[i];if(c==='"'){if(q&&s[i+1]==='"'){v+='"';i++}else q=!q}else if(c===sep&&!q){a.push(v.trim());v=""}else v+=c}a.push(v.trim());return a}
let h=split(lines.shift()).map(x=>x.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9]/g,""));
return lines.map((line,i)=>{
let a=split(line),get=keys=>{let n=h.findIndex(x=>keys.includes(x));return n<0?"":a[n]||""};
let rawDate=get(["data","date"]),date=/^\d{2}\/\d{2}\/\d{4}$/.test(rawDate)?rawDate.slice(6)+"-"+rawDate.slice(3,5)+"-"+rawDate.slice(0,2):rawDate;
let time=get(["horario","hora","time"]),univ=get(["universo","universe"]).toLowerCase();
let universe=/fed/.test(univ)?"FEDERAL_OFICIAL":/(pti|regular)/.test(univ)?"PTI_REGULAR":S.universe;
let prizes=[1,2,3,4,5].map(n=>{let x=get(["g"+n,"p"+n,"premio"+n]),m=String(x).match(/^\s*\d{1,4}\s*$/);return m?m[0].trim().padStart(4,"0"):""});
let groups=prizes.map(x=>x?((Number(x)%100)===0?25:Math.floor(((Number(x)%100)-1)/4)+1):null);
return {id:date+"|"+time+"|"+universe+"|"+i+"|"+prizes.join(""),date,time,universe,source:get(["fonte","source"]),prizes,groups,valid:/^\d{4}-\d{2}-\d{2}$/.test(date)&&groups.every(g=>g>=1&&g<=25)&&prizes.every(x=>x!=="0000"),status:"IMPORTED_UNREVIEWED"}
}).filter(x=>x.date)
}
function vals(r){return S.target==="TODOS"?r.groups.filter(Boolean):[r.groups[Number(S.target.slice(1))-1]].filter(Boolean)}
function H(a){let n=a.reduce((x,y)=>x+y,0);return n?-a.filter(Boolean).reduce((s,c)=>{let p=c/n;return s+p*Math.log2(p)},0):0}
function apply(){S.universe=$("#universe").value;S.target=$("#target").value;let f=$("#date-from").value,t=$("#date-to").value;const base=S.rows.filter(r=>r.universe===S.universe&&r.status==="OFFICIAL_CONFIRMED"&&r.valid&&(!f||r.date>=f)&&(!t||r.date<=t)).sort((a,b)=>(a.date+a.time).localeCompare(b.date+b.time));const size=$("#window-size")?.value||"all",position=Number($("#window-position")?.value||100),length=size==="all"?base.length:Math.min(base.length,Math.max(1,Number(size)||base.length)),start=Math.round((base.length-length)*Math.max(0,Math.min(100,position))/100);S.filtered=base.slice(start,start+length);S.windowMeta={size:length,total:base.length,position};const out=$("#window-position-value");if(out)out.textContent=position+"%";render()}
function renderOperational(){
 const today=new Intl.DateTimeFormat("en-CA",{timeZone:"America/Sao_Paulo",year:"numeric",month:"2-digit",day:"2-digit"}).format(new Date());
 const current=S.rows.filter(r=>r.universe===S.universe&&r.status==="OFFICIAL_CONFIRMED"&&r.valid).sort((a,b)=>(b.date+b.time).localeCompare(a.date+a.time));
 const latest=current[0];
 const todayRows=current.filter(r=>r.date===today);
 const resultHost=$("#today-results");
 if(resultHost)resultHost.innerHTML=latest?"<p><b>"+h(latest.date)+" · "+h(latest.time)+"</b></p><p>"+(latest.prizes||[]).map((p,i)=>"G"+(i+1)+": "+h(p||"—")).join("<br>")+"</p><small>"+(todayRows.length?todayRows.length+" resultado(s) confirmado(s) hoje":"Último resultado disponível; ainda sem evento confirmado hoje")+"</small>":"<p>Sem resultado oficial carregado para este universo.</p>";
 const upcoming=(S.forecasts||[]).filter(f=>f.universe===S.universe&&f.target===S.target&&f.target_date>=today).sort((a,b)=>(a.target_date+a.target_slot).localeCompare(b.target_date+b.target_slot));
 const nextHost=$("#next-forecasts");
 if(nextHost){
  if(!upcoming.length)nextHost.innerHTML="<p>Nenhum pré-registro disponível para este alvo e universo.</p>";
  else{
   const first=upcoming[0],same=upcoming.filter(f=>f.target_date===first.target_date&&f.target_slot===first.target_slot);
   nextHost.innerHTML="<p><b>"+h(first.target_date)+" · "+h(String(first.target_slot).slice(0,5))+"</b></p><ul>"+same.map(f=>"<li>"+h(ENGINE_LABELS[f.engine_id]||f.engine_id)+": <b>"+(f.target==="TODOS"?"Grupos "+(f.selected_groups||[]).map(g=>String(g).padStart(2,"0")).join(" + "):"Grupo "+String(f.selected_group||"—").padStart(2,"0"))+"</b></li>").join("")+"</ul><small>"+same.length+"/8 motores pré-registrados · "+(first.calendar_status==="VALIDATED"?"agenda validada":"agenda provisória")+"</small>";
  }
 }
 const perf=(S.forecastPerformanceSystem||[]).find(x=>x.universe===S.universe&&x.target===S.target);
 const engineCount=new Set((S.engineRuns||[]).filter(x=>x.universe===S.universe&&x.target===S.target).map(x=>x.engine_id)).size;
 const perfHost=$("#overall-performance");
 if(perfHost)perfHost.innerHTML=perf?"<p><b>"+perf.hits+"/"+perf.evaluable+" acertos</b> · taxa por palpite: "+(perf.hit_rate==null?"—":(100*Number(perf.hit_rate)).toFixed(2)+"%")+"</p><p>"+perf.misses+" erros · "+(perf.partials??0)+" parciais · "+perf.pending+" pendentes · "+perf.void+" anulados</p><p>Conjuntos completos 8/8: "+(perf.complete_engine_sets??0)+" · conjuntos com pelo menos um acerto: "+(perf.engine_sets_with_any_hit??0)+" · taxa do conjunto: "+(perf.engine_set_hit_rate==null?"—":(100*Number(perf.engine_set_hit_rate)).toFixed(2)+"%")+"</p><p>"+engineCount+"/8 motores distintos entre as execuções mais recentes carregadas.</p><small>Desempenho acumulado do banco; não acompanha a janela histórica selecionada acima.</small>":"<p class='muted'>Ainda não há previsões apuradas para "+h(S.universe)+" / "+h(S.target)+".</p>";
 const alertHost=$("#operational-alerts");
 if(alertHost){
  const failures=(S.stageHealth||[]).filter(x=>Number(x.failures_24h)>0||x.last_status==="FAILED");
  const partial=(S.stageHealth||[]).filter(x=>Number(x.partial_24h)>0||x.last_status==="PARTIAL");
  const collector=S.cloudHealth?.last_collector_status;
  const items=[];
  if(S.universe==="FEDERAL_OFICIAL")items.push("Coleta Federal independente ainda não está configurada; este universo não está em operação contínua.");
  if(collector==="FAILED")items.push("Coletor com falha na última execução.");
  if(failures.length)items.push(failures.length+" etapa(s) com falha nas últimas 24 horas.");
  if(partial.length)items.push(partial.length+" etapa(s) com execução parcial.");
  if(!S.cloudReady)items.push(S.cloudIssues?.length?"Integração parcial: "+S.cloudIssues.join("; ")+".":"Banco central indisponível; dados locais não entram na apuração oficial.");
  if(!S.stageHealth?.length)items.push("Telemetria ainda sem execução registrada.");
  alertHost.innerHTML=items.length?"<ul>"+items.map(x=>"<li>"+h(x)+"</li>").join("")+"</ul>":"<p>Nenhuma falha registrada pelos sensores disponíveis.</p>";
 }
}
function render(){let c=Array(25).fill(0),n=0,d=0,rep=0;S.filtered.forEach(r=>{let v=vals(r);v.forEach(g=>c[g-1]++);n+=v.length;d+=new Set(v).size;rep+=v.length-new Set(v).size});$("#total-records").textContent=S.rows.filter(r=>r.status==="OFFICIAL_CONFIRMED").length;$("#events-count").textContent=S.filtered.length;$("#distinct-mean").textContent=S.filtered.length?(d/S.filtered.length).toFixed(2):"—";$("#repeat-rate").textContent=n?(100*rep/n).toFixed(2)+"%":"—";$("#entropy-value").textContent=n?H(c).toFixed(4):"—";$("#period-label").textContent=S.filtered.length?S.filtered[0].date+" → "+S.filtered.at(-1).date+" · janela "+S.windowMeta.size+"/"+S.windowMeta.total+" eventos · posição "+S.windowMeta.position+"%":"Sem registros válidos";$("#db-status").textContent=S.cloudReady?"BANCO CENTRAL · INTEGRAÇÃO COMPLETA":(S.cloudIssues?.length?"CENTRAL · INTEGRAÇÃO PARCIAL":(S.rows.length?"CANDIDATOS LOCAIS · NÃO HOMOLOGADOS":"SEM BANCO CENTRAL"));const operationalStatus=$("#db-status-operational");if(operationalStatus)operationalStatus.textContent=$("#db-status").textContent;let rank=c.map((v,i)=>({g:i+1,v})).sort((a,b)=>b.v-a.v);$("#ranking tbody").innerHTML=rank.map((x,i)=>"<tr><td>Grupo "+String(x.g).padStart(2,"0")+"</td><td>"+x.v+"</td><td>"+(n?100*x.v/n:0).toFixed(2)+"%</td><td>"+(i+1)+"º</td></tr>").join("");draw();renderOperational();const raceDetails=$("#app details");if(raceDetails&&!raceDetails.dataset.bound){raceDetails.dataset.bound="1";raceDetails.addEventListener("toggle",()=>{if(raceDetails.open)draw()});}}
const GROUP_NAMES=["Avestruz","Águia","Burro","Borboleta","Cachorro","Cabra","Carneiro","Camelo","Cobra","Coelho","Cavalo","Elefante","Galo","Gato","Jacaré","Leão","Macaco","Porco","Pavão","Peru","Touro","Tigre","Urso","Veado","Vaca"];
function draw(){
 const canvas=$("#race-chart");
 const legend=$("#race-legend");
 if(!canvas)return;
 const colors=GROUP_NAMES.map((_,i)=>"hsl("+Math.round(i*360/25)+", 72%, 58%)");
 if(legend)legend.innerHTML=GROUP_NAMES.map((name,i)=>"<span class='race-legend-item'><i class='race-legend-swatch' style='--race-color:"+colors[i]+"'></i><b>"+String(i+1).padStart(2,"0")+"</b><span>"+name+"</span></span>").join("");
 const ctx=canvas.getContext("2d");
 if(!ctx)return;
 const w=canvas.clientWidth,h=canvas.clientHeight,d=window.devicePixelRatio||1;
 canvas.width=w*d;canvas.height=h*d;ctx.scale(d,d);ctx.clearRect(0,0,w,h);
 if(!S.filtered.length){ctx.fillStyle="#92a6bd";ctx.font="12px system-ui";ctx.fillText("Importe histórico oficial para visualizar os 25 grupos.",14,25);return;}
 const series=Array.from({length:25},()=>[]),cumulative=Array(25).fill(0);
 S.filtered.forEach(row=>{vals(row).forEach(group=>cumulative[group-1]++);cumulative.forEach((value,index)=>series[index].push(value));});
 const max=Math.max(1,...cumulative),left=34,bottom=h-25;
 ctx.strokeStyle="#293d54";ctx.fillStyle="#92a6bd";ctx.font="10px system-ui";
 for(let k=0;k<=4;k++){const y=10+(bottom-10)*k/4;ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(w-8,y);ctx.stroke();ctx.fillText(String(Math.round(max*(1-k/4))),3,y+3);}
 series.forEach((values,index)=>{ctx.beginPath();values.forEach((value,j)=>{const x=left+(w-left-8)*(values.length===1?0:j/(values.length-1)),y=bottom-(bottom-10)*value/max;j?ctx.lineTo(x,y):ctx.moveTo(x,y);});ctx.strokeStyle=colors[index];ctx.lineWidth=1.5;ctx.globalAlpha=.92;ctx.stroke();});
 ctx.globalAlpha=1;ctx.fillStyle="#92a6bd";ctx.fillText(S.filtered[0].date,left,bottom+17);ctx.fillText(S.filtered.at(-1).date,w-75,bottom+17);
}
const ENGINE_LABELS={frequency_distribution_v1:"1 · Frequência e distribuição",trajectory_race_v1:"2 · Trajetória e inclinações",equilibrium_deviation_v1:"3 · Equilíbrio e desvios",conditional_dependence_v1:"4 · Dependência condicional",entropy_rate_v1:"5 · Entropia e informação",trend_windows_v1:"6 · Tendências e janelas",predictive_validation_v1:"7 · Validação preditiva",uniform_control_v1:"8 · Controle uniforme"};
function renderEngineCards(){
 if(!S.engineRuns.length)return "<p class='warning'>Nenhuma execução registrada. A ativação do backend e do agendador ainda é necessária.</p>";
 const newestDay=S.engineRuns[0].created_at.slice(0,10);
 const currentRuns=S.engineRuns.filter(r=>r.created_at.slice(0,10)===newestDay);
 const latest={};for(const r of currentRuns){const k=r.engine_id+"|"+r.universe+"|"+r.target;if(!latest[k])latest[k]=r;}
 const rows=Object.values(latest);
 const cards=[...new Set(rows.map(r=>r.engine_id+"|"+r.universe))];
 return "<div class='view-grid'>"+cards.map(key=>{
  const [id,universe]=key.split("|");
  const rs=rows.filter(r=>r.engine_id===id&&r.universe===universe);
  const all=rs.find(r=>r.target==="TODOS"),z=all?.result_summary||{};
  const pos=rs.filter(r=>r.target!=="TODOS").sort((a,b)=>a.target.localeCompare(b.target));
  const detail=rs.map(p=>{
   const sc=S.engineScores.filter(x=>x.engine_run_id===p.id).sort((a,b)=>a.rank-b.rank);
   const q=p.result_summary||{};
   return "<details><summary>"+h(p.target)+" · amostra "+(q.sample_size??"—")+" · "+h(q.probability_status||"score descritivo")+"</summary><p>Entropia: "+(q.entropy_rate_bits==null?"não aplicável neste alvo":Number(q.entropy_rate_bits).toFixed(4)+" bits")+" · CMI: "+(q.conditional_mutual_information_bits==null?"não aplicável":Number(q.conditional_mutual_information_bits).toFixed(4)+" bits")+"</p><ol>"+sc.map(x=>"<li>Grupo "+String(x.animal_group).padStart(2,"0")+" · score "+Number(x.score).toFixed(6)+" · p "+(x.probability==null?"não calculada":(100*Number(x.probability)).toFixed(3)+"%")+" · "+h(x.score_type||"LEGADO")+"</li>").join("")+"</ol></details>";
  }).join("");
  return "<article class='motor'><b>"+h(ENGINE_LABELS[id]||id)+" · "+h(universe==="PTI_REGULAR"?"PT-RIO":"Federal")+"</b><p>Saídas por alvo: "+rs.length+"/6 · posições G1–G5 e agregado TODOS.</p><p>Estado de probabilidade: "+h(z.probability_status||"LEGADO / NÃO CLASSIFICADO")+"</p><p>Walk-forward disponível somente para saídas com distribuição probabilística apropriada; métricas descritivas não são vantagem preditiva.</p>"+detail+"</article>";
 }).join("")+"</div>";
}
function renderPerformance(){
 const rows=S.forecastPerformanceByEngine||[],sys=S.forecastPerformanceSystem||[];
 const fmt=x=>x==null?"—":(100*Number(x)).toFixed(2)+"%";
 const system="<h3>Desempenho geral</h3><p>A taxa mede acertos completos sobre todos os resultados avaliados; parciais são contabilizados separadamente e não viram acerto completo.</p><div class='table-wrap'><table><thead><tr><th>Universo</th><th>Alvo</th><th>Acertos completos</th><th>Erros</th><th>Parciais</th><th>Avaliáveis</th><th>Pendentes</th><th>Taxa de acerto completo</th><th>Eventos avaliados</th><th>Conjuntos 8/8</th><th>Conjuntos com acerto</th><th>Taxa do conjunto</th></tr></thead><tbody>"+sys.map(x=>"<tr><td>"+h(x.universe)+"</td><td>"+h(x.target)+"</td><td>"+x.hits+"</td><td>"+x.misses+"</td><td>"+(x.partials??0)+"</td><td>"+x.evaluable+"</td><td>"+x.pending+"</td><td>"+fmt(x.hit_rate)+"</td><td>"+(x.evaluated_events??0)+"</td><td>"+(x.complete_engine_sets??0)+"</td><td>"+(x.engine_sets_with_any_hit??0)+"</td><td>"+fmt(x.engine_set_hit_rate)+"</td></tr>").join("")+"</tbody></table></div>";
 const engines="<h3>Desempenho por motor</h3><div class='table-wrap'><table><thead><tr><th>Universo</th><th>Motor</th><th>Alvo</th><th>Acertos completos</th><th>Erros</th><th>Parciais</th><th>Avaliáveis</th><th>Pendentes</th><th>Taxa de acerto completo</th></tr></thead><tbody>"+rows.map(x=>"<tr><td>"+h(x.universe)+"</td><td>"+h(ENGINE_LABELS[x.engine_id]||x.engine_id)+"</td><td>"+h(x.target)+"</td><td>"+x.hits+"</td><td>"+x.misses+"</td><td>"+(x.partials??0)+"</td><td>"+x.evaluable+"</td><td>"+x.pending+"</td><td>"+fmt(x.hit_rate)+"</td></tr>").join("")+"</tbody></table></div>";
 const bySlot=S.forecastPerformanceByEngineSlot||[];
 const slots="<h3>Desempenho por horário e motor</h3><div class='table-wrap'><table><thead><tr><th>Universo</th><th>Horário</th><th>Motor</th><th>Alvo</th><th>Acertos completos</th><th>Erros</th><th>Parciais</th><th>Avaliáveis</th><th>Pendentes</th><th>Taxa de acerto completo</th></tr></thead><tbody>"+bySlot.map(x=>"<tr><td>"+h(x.universe)+"</td><td>"+h(String(x.target_slot).slice(0,5))+"</td><td>"+h(ENGINE_LABELS[x.engine_id]||x.engine_id)+"</td><td>"+h(x.target)+"</td><td>"+x.hits+"</td><td>"+x.misses+"</td><td>"+(x.partials??0)+"</td><td>"+x.evaluable+"</td><td>"+x.pending+"</td><td>"+fmt(x.hit_rate)+"</td></tr>").join("")+"</tbody></table></div>";
 const systemBySlot=S.forecastPerformanceSystemSlot||[];
 const systemSlots="<h3>Desempenho geral por horário</h3><div class='table-wrap'><table><thead><tr><th>Universo</th><th>Horário</th><th>Alvo</th><th>Acertos completos</th><th>Erros</th><th>Parciais</th><th>Avaliáveis</th><th>Pendentes</th><th>Taxa de acerto completo</th><th>Eventos avaliados</th><th>Conjuntos 8/8</th><th>Conjuntos com acerto</th><th>Taxa do conjunto</th></tr></thead><tbody>"+systemBySlot.map(x=>"<tr><td>"+h(x.universe)+"</td><td>"+h(String(x.target_slot).slice(0,5))+"</td><td>"+h(x.target)+"</td><td>"+x.hits+"</td><td>"+x.misses+"</td><td>"+(x.partials??0)+"</td><td>"+x.evaluable+"</td><td>"+x.pending+"</td><td>"+fmt(x.hit_rate)+"</td><td>"+(x.evaluated_events??0)+"</td><td>"+(x.complete_engine_sets??0)+"</td><td>"+(x.engine_sets_with_any_hit??0)+"</td><td>"+fmt(x.engine_set_hit_rate)+"</td></tr>").join("")+"</tbody></table></div>";
 return sys.length||rows.length?system+systemSlots+engines+slots:"<p class='muted'>A apuração será exibida após a aplicação da migração de pontuação e a confirmação de resultados futuros. Previsões antigas sem seleção única não são reescritas.</p>";
}
function renderForecastCards(target){
 const fs=S.forecasts.filter(x=>x.target===target);
 if(!fs.length)return "<p>Sem previsão para este alvo. É necessário histórico elegível e uma agenda observada recente ou uma regra VALIDATED.</p>";
 return "<div class='view-grid'>"+fs.map(f=>{const sc=S.forecastScores.filter(x=>x.forecast_id===f.id).sort((a,b)=>a.rank-b.rank);const ev=f.evaluation_metrics;return "<article class='motor'><b>"+h(ENGINE_LABELS[f.engine_id]||f.engine_id)+" · "+h(f.target)+" · "+h(f.universe)+"</b><p><strong>"+(f.target==="TODOS"?"Grupos selecionados: "+(f.selected_groups||[]).map(g=>String(g).padStart(2,"0")).join(" + "):"Palpite: Grupo "+String(f.selected_group||"—").padStart(2,"0"))+"</strong></p><p>Estado probabilístico: "+h(f.probability_status||"LEGADO / NÃO CLASSIFICADO")+"</p><p>Agenda: "+(f.calendar_status==="VALIDATED"?"VALIDADA":"PROVISÓRIA · inferida do histórico")+"</p><p>Pré-registro: "+h(f.registered_at)+" · corte: "+h(f.cutoff_at)+"</p><p>Hash do histórico: "+h(String(f.dataset_sha256||"").slice(0,16))+"…</p><p>"+(ev?"Avaliação: "+h(JSON.stringify(ev)):"Aguardando resultado confirmado")+"</p><details><summary>Ranking dos 25 grupos (score e probabilidade por grupo, não calibrada)</summary><ol>"+sc.map(x=>"<li>Grupo "+x.animal_group+" · score "+Number(x.score).toFixed(6)+" · p "+(x.probability==null?"—":(100*Number(x.probability)).toFixed(3)+"%")+" · rank "+x.rank+"</li>").join("")+"</ol></details></article>";}).join("")+"</div>";
}
function renderImportCandidates(){
 const host=$("#import-candidates");if(!host)return;
 const rows=S.rows.filter(r=>r.universe===S.universe&&r.status==="IMPORTED_UNREVIEWED").sort((a,b)=>(b.date+b.time).localeCompare(a.date+a.time));
 if(!rows.length){host.innerHTML="<h3>Registros candidatos neste navegador</h3><p class='muted'>Nenhum candidato local para este universo. Os dados oficiais do banco central permanecem separados.</p>";return;}
 host.innerHTML="<h3>"+rows.length+" candidato(s) local(is) · "+h(S.universe)+"</h3><p class='warning'>Estes registros ainda não foram revisados, reconciliados nem confirmados. Não entram em resultados oficiais, palpites ou desempenho.</p><div class='table-wrap'><table><thead><tr><th>Data</th><th>Horário</th><th>Fonte informada</th><th>G1</th><th>G2</th><th>G3</th><th>G4</th><th>G5</th><th>Grupos</th><th>Estado</th></tr></thead><tbody>"+rows.map(r=>"<tr><td>"+h(r.date)+"</td><td>"+h(r.time||"—")+"</td><td>"+h(r.source||"—")+"</td>"+(r.prizes||[]).map(x=>"<td>"+h(x||"—")+"</td>").join("")+"<td>"+(r.groups||[]).map(x=>x==null?"—":String(x).padStart(2,"0")).join(" · ")+"</td><td>CANDIDATO LOCAL</td></tr>").join("")+"</tbody></table></div>";
}
function show(k){let names={overview:"Início",motors:"Palpites",performance:"Desempenho",studies:"Análises",more:"Mais",real:"Resultados",pti:"PT-RIO",federal:"Federal",import:"Importação",calendar:"Agenda",audit:"Dados e auditoria"};$("#page-title").textContent=names[k];$("#app").classList.toggle("hidden",k!=="overview");$("#view").classList.toggle("hidden",k==="overview");document.querySelectorAll("[data-page]").forEach(b=>b.classList.toggle("active",b.dataset.page===k||(b.dataset.page==="more"&&["real","pti","federal","import","calendar","audit"].includes(k))));if(k==="overview")return;let v=$("#view"),m=H(Array(25).fill(0));let content={
more:"<h2>Mais áreas do sistema</h2><p>As áreas abaixo preservam os recursos operacionais e de auditoria sem sobrecarregar a navegação principal.</p><div class='view-grid'><button class='view-card route-card' data-route='real'><b>Resultados</b><span>Histórico confirmado e recortes.</span></button><button class='view-card route-card' data-route='pti'><b>PT-RIO</b><span>Universo regular e fontes.</span></button><button class='view-card route-card' data-route='federal'><b>Federal oficial</b><span>Base independente e isolada.</span></button><button class='view-card route-card' data-route='import'><b>Importação</b><span>Entrada CSV como candidata local.</span></button><button class='view-card route-card' data-route='calendar'><b>Agenda</b><span>Calendário observado e regras.</span></button><button class='view-card route-card' data-route='audit'><b>Dados e auditoria</b><span>Saúde, telemetria e cobertura.</span></button></div>",
performance:"<h2>Desempenho dos palpites</h2><p>Resultados avaliados apenas contra eventos oficiais confirmados. Sempre confira acertos, avaliáveis, erros e pendentes juntos; percentuais isolados não demonstram vantagem.</p>"+renderPerformance(),
real:"<h2>Modo REAL</h2><p>Recorte histórico real por universo, posição e datas. A corrida dos 25 grupos e ranking estão na Visão geral. Comparações entre períodos devem ser descritivas até validação fora da amostra.</p><div class='view-grid'><article class='view-card'><b>Entropia marginal</b><p>"+(S.filtered.length?H(Array.from({length:25},(_,i)=>S.filtered.reduce((a,r)=>a+vals(r).filter(g=>g===i+1).length,0))).toFixed(4):"Sem amostra")+" bits no recorte atual.</p></article><article class='view-card'><b>Dinâmica</b><p>Trajetória, ranking, cruzamentos, velocidade e aceleração por janela, para G1–G5 e TODOS.</p></article></div>",
motors:"<h2>Oito motores — execução no banco central</h2><p>Oito saídas independentes por universo, horário e alvo. Scores descritivos não são probabilidades calibradas.</p>"+renderEngineCards()+"<h2>Próximos palpites pré-registrados</h2>"+(S.forecasts.length?"<p>"+h(S.forecasts[0].target_date)+" · "+h(String(S.forecasts[0].target_slot).slice(0,5))+" · previsões imutáveis antes do resultado.</p><label for='forecast-target'>Posição avaliada</label><select id='forecast-target'><option value='TODOS'>TODOS</option><option value='G1'>G1</option><option value='G2'>G2</option><option value='G3'>G3</option><option value='G4'>G4</option><option value='G5'>G5</option></select><div id='forecast-list'></div>":"<p class='warning'>Ainda não há previsões futuras. Elas só são criadas depois que uma regra de calendário for homologada e o motor diário for ativado.</p>"),
pti:"<h2>PTI regular</h2><p>Universo primário isolado. Slots são horários/bancas, fontes são entidades distintas. Referência de slots: 09, 11, 14, 16, 18, 19 e 21, sujeitos à vigência documentada.</p><p class='warning'>Sem importação oficial homologada nesta entrega.</p>",
federal:"<h2>Federal oficial</h2><p>Universo separado, com histórico, calendário e avaliações próprios. Não misturar Federal com PTI regular nem usar CAIXA como fonte regular do PTI.</p><p class='warning'>Sem base Federal homologada nesta entrega.</p>",
import:"<h2>Importação CSV</h2><p>Cabeçalho: data,horario,universo,fonte,g1,g2,g3,g4,g5. Data AAAA-MM-DD. Esta versão interpreta G1–G5 como milhares e calcula grupo pela dezena (01–00 → grupos 01–25). Revise antes de homologar.</p><div class='actions'><input type='file' id='csv-file' accept='.csv,text/csv'><button class='primary' id='do-import'>Ler e importar</button><button id='clear-data'>Apagar dados locais deste universo</button></div><p id='import-msg' class='muted'>Candidatos locais no navegador; não são dados oficiais nem entram nos indicadores homologados.</p><div id='import-candidates'></div>",
calendar:"<h2>Calendário histórico observado</h2><p>Horários abaixo são evidência empírica extraída das fontes, não regras homologadas. A agenda validada é a única que poderá gerar previsões futuras.</p><div class='view-grid'>"+(S.calendarEvidence.length?S.calendarEvidence.slice(0,120).map(x=>"<article class='view-card'><b>"+h(x.source_code)+" · "+h((["Dom","Seg","Ter","Qua","Qui","Sex","Sáb"][x.weekday]||"?"))+" · "+h(String(x.draw_slot).slice(0,5))+"</b><p>"+h(x.first_observed_date)+" a "+h(x.last_observed_date)+"</p><p>"+x.dates_observed+" datas · "+x.prize_observations+" posições observadas</p></article>").join(""):"<p>Sem calendário observado carregado. O acervo será analisado após a migração.</p>")+"</div><p class='warning'>Cada regra precisa de vigência, exceções e homologação humana. Consenso estatístico não transforma agenda em regra oficial.</p>",
studies:"<h2>Laboratório estatístico</h2><p>O sintético já calculado entra como referência fixa versionada. Não haverá geração recorrente de mundos artificiais na rotina.</p><div class='view-grid'><article class='view-card'><b>Variação sintético → real</b><p>Δ = T_real − T_sintético. Variação relativa = 100 × (T_real − T_sintético) / T_sintético, se denominador ≠ 0.</p></article><article class='view-card'><b>Corrente de entropia</b><p>Estimativa sequencial corrigida por viés; entropia marginal não é taxa de entropia.</p></article><article class='view-card'><b>Dependência condicional</b><p>Informação mútua condicional por posição/slot, permutações e incerteza.</p></article><article class='view-card'><b>Vantagem preditiva superficial</b><p>Ganho de log-loss contra uniforme e baselines simples, em walk-forward.</p></article></div><p class='warning'>Os parâmetros numéricos dos estudos anteriores ainda precisam ser vinculados aos relatórios originais; nenhum valor ausente será inventado.</p>",
audit:"<h2>Auditoria operacional</h2><p>Importado não significa homologado. Estados: observado, simulado, previsto, confirmado, quarentena e conflito. Preservar original, hash, fonte, versão e trilha de correções.</p><div class='view-grid'><article class='view-card'><b>Banco central</b><p>"+(S.cloudReady?"Conectado":"Ainda não configurado")+"</p></article><article class='view-card'><b>Última coleta concluída</b><p>"+(h(S.cloudHealth?.last_collector_success||"Sem execução registrada"))+"</p></article><article class='view-card'><b>Última tentativa de coleta</b><p>"+(h(S.cloudHealth?.last_collector_run||"Sem tentativa registrada"))+" · "+(h(S.cloudHealth?.last_collector_status||"sem estado"))+"</p></article><article class='view-card'><b>Última execução dos motores</b><p>"+(h(S.cloudHealth?.last_engine_run||"Sem execução registrada"))+"</p></article><article class='view-card'><b>Último snapshot diário</b><p>"+(h(S.cloudHealth?.latest_snapshot_date||"Sem snapshot registrado"))+"</p></article><article class='view-card'><b>Eventos em conflito</b><p>"+(S.cloudHealth?.conflict_count??"—")+"</p></article><article class='view-card'><b>Fonte única</b><p>"+(S.cloudHealth?.single_source_events??"—")+"</p></article><article class='view-card'><b>Pendentes</b><p>"+(S.cloudHealth?.pending_events??"—")+"</p></article><article class='view-card'><b>Confirmados</b><p>"+(S.cloudHealth?.confirmed_events??"—")+"</p></article><article class='view-card'><b>Quarentena</b><p>"+(S.cloudHealth?.quarantine_count??"—")+"</p></article><article class='view-card'><b>Período histórico</b><p>"+(S.historicalCoverage[0]?(h(S.historicalCoverage[0].date_from+" a "+S.historicalCoverage[0].date_to)):"Sem histórico")+"</p></article><article class='view-card'><b>Backfill por fonte</b><p>"+(S.backfillCoverage.length?h(S.backfillCoverage.map(x=>x.source_code+": "+x.months_completed+"/"+x.months_attempted+" meses; ausentes "+x.months_without_archive).join(" · ")):"Ainda não executado")+"</p></article></div><p class='warning'>A interface só mostra dados oficiais confirmados. Candidatos locais e consensos de fontes secundárias não entram nos indicadores oficiais.</p>"
};v.innerHTML=content[k]||"";v.querySelectorAll("[data-route]").forEach(b=>b.onclick=()=>show(b.dataset.route));if(k==="audit"){const stages=S.stageHealth||[];v.innerHTML+="<h2>Monitoramento por etapa</h2>"+(stages.length?"<div class='table-wrap'><table><thead><tr><th>Componente</th><th>Etapa</th><th>Último estado</th><th>Execuções 24h</th><th>Falhas</th><th>Parciais</th><th>Última execução</th></tr></thead><tbody>"+stages.map(x=>"<tr><td>"+h(x.component)+"</td><td>"+h(x.stage)+"</td><td>"+h(x.last_status)+"</td><td>"+x.runs_24h+"</td><td>"+x.failures_24h+"</td><td>"+x.partial_24h+"</td><td>"+h(x.last_finished_at||"—")+"</td></tr>").join("")+"</tbody></table></div>":"<p class='warning'>Nenhuma telemetria de etapa registrada ainda. As etapas dos motores e do pré-registro começam a aparecer após a migração 0009 e a próxima execução.</p>");}if(k==="motors"&&S.forecasts.length){const t=$("#forecast-target");$("#forecast-list").innerHTML=renderForecastCards("TODOS");t.onchange=()=>{$("#forecast-list").innerHTML=renderForecastCards(t.value);};}if(k==="import"){renderImportCandidates();$("#do-import").onclick=async()=>{let f=$("#csv-file").files[0];if(!f){$("#import-msg").textContent="Selecione um CSV.";return}let a=csv(await f.text()),good=a.filter(r=>r.valid).map(r=>({...r,source:r.source||f.name,importedAt:new Date().toISOString()}));await save(good);S.rows=S.rows.filter(r=>!good.some(x=>x.id===r.id)).concat(good);apply();renderImportCandidates();$("#import-msg").textContent="Lidos "+a.length+"; estruturalmente válidos "+good.length+"; rejeitados "+(a.length-good.length)+". Os válidos foram salvos apenas neste navegador como candidatos locais."};$("#clear-data").onclick=async()=>{if(!confirm("Apagar os registros deste universo neste navegador?"))return;let d=await dbopen();await new Promise(ok=>{let t=d.transaction(STORE,"readwrite"),s=t.objectStore(STORE);S.rows.filter(r=>r.universe===S.universe).forEach(r=>s.delete(r.id));t.oncomplete=ok});d.close();S.rows=S.rows.filter(r=>r.universe!==S.universe);apply();renderImportCandidates()}}}
let installPrompt=null;
const installButton=$("#install-app");
window.addEventListener("beforeinstallprompt",event=>{
  event.preventDefault();
  installPrompt=event;
  if(installButton)installButton.hidden=false;
});
window.addEventListener("appinstalled",()=>{
  installPrompt=null;
  if(installButton)installButton.hidden=true;
});
if(installButton)installButton.onclick=async()=>{
  if(!installPrompt)return;
  installPrompt.prompt();
  await installPrompt.userChoice;
  installPrompt=null;
  installButton.hidden=true;
};
if("serviceWorker" in navigator && (location.protocol==="https:"||location.hostname==="localhost")){
  window.addEventListener("load",()=>navigator.serviceWorker.register("./sw.js",{scope:"./"}).catch(error=>console.warn("ORBIT offline shell:",error)));
}
$("#apply-filter").onclick=apply;$("#universe").onchange=apply;$("#target").onchange=apply;$("#window-size").onchange=apply;$("#window-position").oninput=apply;$("#export-data").onclick=()=>{let a=document.createElement("a"),u=URL.createObjectURL(new Blob([JSON.stringify({exportedAt:new Date().toISOString(),records:S.rows},null,2)],{type:"application/json"}));a.href=u;a.download="ptrio-orbit-export.json";a.click();URL.revokeObjectURL(u)};document.querySelectorAll("[data-page]").forEach(b=>b.onclick=()=>show(b.dataset.page));window.addEventListener("resize",draw);load();