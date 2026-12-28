// Daily descriptive/statistical engine batch. Reads only OFFICIAL_CONFIRMED events.
import { isEventAvailableAtCutoff } from "../_shared/engine-temporal.ts";
import { ENGINE_IDS } from "../_shared/engine-catalog.ts";
const VERSION="orbit_engines_v5";
const LOG25=Math.log2(25);
const targets=["G1","G2","G3","G4","G5","TODOS"];
const engineIds: string[]=[...ENGINE_IDS];
function H(counts:number[]){const n=counts.reduce((a,b)=>a+b,0);return n?counts.filter(x=>x>0).reduce((s,x)=>{const p=x/n;return s-p*Math.log2(p)},0):0;}
function counts25(a:number[]){const c=Array(25).fill(0);a.forEach(g=>{if(Number.isInteger(g)&&g>=1&&g<=25)c[g-1]++});return c;}
function softmax(a:number[]){const finite=a.map(x=>Number.isFinite(x)?x:0);const m=Math.max(...finite);const ex=finite.map(x=>Math.exp(Math.max(-60,Math.min(60,x-m))));const z=ex.reduce((x,y)=>x+y,0);return z?ex.map(x=>x/z):Array(25).fill(1/25);}
function probabilityVector(engine:string,scores:number[],target?:string){
 if(target==="TODOS"&&engine!==engineIds[7])return softmax(scores);
 return [engineIds[0],engineIds[3],engineIds[6],engineIds[7]].includes(engine)?scores:softmax(scores);
}
function scoreType(engine:string,target?:string){if(engine===engineIds[7])return "UNIFORM_BASELINE";if(target==="TODOS"&&[engineIds[0],engineIds[3],engineIds[6]].includes(engine))return "EVENT_PRESENCE_SCORE";if([engineIds[0],engineIds[3],engineIds[6],engineIds[7]].includes(engine))return "PROBABILITY_ESTIMATE";if(engine===engineIds[1])return "TRAJECTORY_SLOPE";if(engine===engineIds[2])return "STANDARDIZED_DEVIATION";if(engine===engineIds[4])return "INFORMATION_WEIGHTED_SIGNAL";if(engine===engineIds[5])return "WINDOW_DIFFERENCE";return "DESCRIPTIVE_SCORE";}
function slope(a:number[]){const n=a.length;if(n<2)return 0;const xbar=(n-1)/2,ybar=a.reduce((x,y)=>x+y,0)/n;let num=0,den=0;a.forEach((y,i)=>{num+=(i-xbar)*(y-ybar);den+=(i-xbar)*(i-xbar)});return den?num/den:0;}
function transitions(a:number[]){const mat=Array.from({length:25},()=>Array(25).fill(0));for(let i=1;i<a.length;i++)mat[a[i-1]-1][a[i]-1]++;return mat;}
function entropyRate(mat:number[][]){let total=0,weighted=0;for(const row of mat){const n=row.reduce((a,b)=>a+b,0);if(n){weighted+=n*H(row);total+=n;}}return total?weighted/total:0;}
function binaryEntropy(p:number){const q=Math.max(1e-12,Math.min(1-1e-12,p));return-q*Math.log2(q)-(1-q)*Math.log2(1-q);}
function binaryPresenceSignals(rows:number[][]){
 const n=rows.length;
 return Array.from({length:25},(_,g)=>{
  let n00=0,n01=0,n10=0,n11=0;
  for(let i=1;i<n;i++){
   const prev=rows[i-1][g]>0?1:0,next=rows[i][g]>0?1:0;
   if(prev===0&&next===0)n00++;else if(prev===0&&next===1)n01++;else if(prev===1&&next===0)n10++;else n11++;
  }
  const n0=n00+n01,n1=n10+n11;
  const p0=(n01+0.5)/(n0+1),p1=(n11+0.5)/(n1+1);
  const probability=(rows.at(-1)?.[g]??0)>0?p1:p0;
  const conditionalEntropy=(n0*binaryEntropy(p0)+n1*binaryEntropy(p1))/Math.max(1,n-1);
  const reliability=Math.max(0,n-1)/(Math.max(0,n-1)+20);
  return{probability,conditionalEntropy,score:probability*Math.max(0,1-conditionalEntropy)*reliability};
 });
}
function balanceScores(rows:number[][]){
 const n=rows.length,w=Math.max(1,Math.min(20,Math.floor(n/3))),prior=rows.slice(0,Math.max(0,n-w)),recent=rows.slice(-w);
 return Array.from({length:25},(_,g)=>{
  const base=(prior.filter(row=>(row[g]||0)>0).length+0.5)/(prior.length+1);
  const observed=(recent.filter(row=>(row[g]||0)>0).length+0.5)/(recent.length+1);
  const se=Math.sqrt(Math.max(1e-6,base*(1-base)/Math.max(1,recent.length)));
  return(observed-base)/se;
 });
}
function trendScores(rows:number[][]){
 const n=rows.length,w=Math.max(1,Math.min(20,Math.floor(n/2))),recent=rows.slice(-w),prior=rows.slice(-2*w,-w);
 return Array.from({length:25},(_,g)=>(recent.filter(row=>(row[g]||0)>0).length/Math.max(1,recent.length))-(prior.filter(row=>(row[g]||0)>0).length/Math.max(1,prior.length)));
}
function mutualInfo(a:number[]){if(a.length<2)return 0;const prev=counts25(a.slice(0,-1)),next=counts25(a.slice(1)),mat=transitions(a),n=a.length-1;let joint=0;for(const row of mat){for(const x of row){if(x){const p=x/n;joint-=p*Math.log2(p)}}}return H(prev)+H(next)-joint;}
function seededOrder(seed:string){let h=2166136261;for(let i=0;i<seed.length;i++){h^=seed.charCodeAt(i);h=Math.imul(h,16777619);}const rand=()=>{h+=0x6D2B79F5;let t=h;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296;};const a=Array.from({length:25},(_,i)=>i+1);for(let i=24;i>0;i--){const j=Math.floor(rand()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;}
function recencyScores(a:number[],halfLife=20){const decay=Math.exp(Math.log(0.5)/halfLife);const w=Array(25).fill(0);for(const g of a){for(let i=0;i<25;i++)w[i]*=decay;w[g-1]+=1;}const total=w.reduce((x,y)=>x+y,0);return w.map(x=>(x+0.5)/(total+12.5));}
function scoresFor(engine:string,a:number[],mat:number[][],eventRows?:number[][]):number[]{
 const n=a.length,c=counts25(a),last=a.at(-1)??1,prob=mat[last-1].map(x=>(x+0.5)/(mat[last-1].reduce((u,v)=>u+v,0)+12.5));
 const rows=eventRows||a.map(g=>counts25([g]));
 if(engine===engineIds[0])return c.map(x=>(x+0.5)/(n+12.5));
 if(engine===engineIds[1])return Array.from({length:25},(_,g)=>slope(rows.map(row=>row[g]>0?1:0)));
 if(engine===engineIds[2])return balanceScores(rows);
 if(engine===engineIds[3])return prob;
 if(engine===engineIds[4])return binaryPresenceSignals(rows).map(x=>x.score);
 if(engine===engineIds[5])return trendScores(rows);
 if(engine===engineIds[6])return predictiveValidationScores(a);
 if(engine===engineIds[7])return Array(25).fill(1/25);
 return c.map(x=>(x+0.5)/(n+12.5));
}
function predictiveValidationScores(a:number[]):number[]{
 const min=20;if(a.length<=min)return scoresFor(engineIds[0],a,transitions(a));
 let frequencyLoss=0,recencyLoss=0,k=0;
 for(let i=min;i<a.length;i++){
  const prefix=a.slice(0,i),observed=a[i]-1;
  const fp=scoresFor(engineIds[0],prefix,transitions(prefix));
  const rp=recencyScores(prefix,20);
  frequencyLoss-=Math.log2(Math.max(1e-12,fp[observed]));
  recencyLoss-=Math.log2(Math.max(1e-12,rp[observed]));
  k++;
 }
 return recencyLoss<frequencyLoss?recencyScores(a,20):scoresFor(engineIds[0],a,transitions(a));
}
function predictivePresenceScores(rows:number[][]):number[]{
 const n=rows.length,min=20,decay=Math.exp(Math.log(0.5)/20);
 const frequency=Array(25).fill(0);
 rows.forEach(row=>row.forEach((v,g)=>{if(v>0)frequency[g]++;}));
 if(n<=min)return frequency.map(v=>(v+0.5)/(n+1));
 let frequencyLoss=0,recencyLoss=0;
 for(let i=min;i<n;i++){
  const weights=Array(25).fill(0),prefixFrequency=Array(25).fill(0);let totalWeight=0;
  for(let j=0;j<i;j++){for(let g=0;g<25;g++){weights[g]*=decay;if(rows[j][g]>0){weights[g]+=1;prefixFrequency[g]++;}}totalWeight=totalWeight*decay+1;}
  for(let g=0;g<25;g++){
   const y=rows[i][g]>0?1:0;
   const pf=(prefixFrequency[g]+0.5)/(i+1);
   const pr=(weights[g]+0.5)/(totalWeight+1);
   frequencyLoss-=y*Math.log(Math.max(1e-12,pf))+(1-y)*Math.log(Math.max(1e-12,1-pf));
   recencyLoss-=y*Math.log(Math.max(1e-12,pr))+(1-y)*Math.log(Math.max(1e-12,1-pr));
  }
 }
 if(recencyLoss<frequencyLoss){
  const weights=Array(25).fill(0);let totalWeight=0;
  for(const row of rows){for(let g=0;g<25;g++)weights[g]*=decay;for(let g=0;g<25;g++)if(row[g]>0)weights[g]+=1;totalWeight=totalWeight*decay+1;}
  return weights.map(v=>(v+0.5)/(totalWeight+1));
 }
 return frequency.map(v=>(v+0.5)/(n+1));
}
function scoresForTodos(engine:string,events:any[],flat:number[]):number[]{
 const per=events.map(ev=>counts25((ev.prizes||[]).map((p:any)=>Number(p.group)).filter((g:number)=>g>=1&&g<=25)));
 const n=per.length;
 if(engine===engineIds[0])return Array.from({length:25},(_,g)=>(per.filter(row=>row[g]>0).length+0.5)/(n+1));
 if(engine===engineIds[1])return Array.from({length:25},(_,g)=>slope(per.map(row=>row[g]>0?1:0)));
 if(engine===engineIds[2])return balanceScores(per);
 if(engine===engineIds[3])return binaryPresenceSignals(per).map(x=>x.probability);
 if(engine===engineIds[4])return binaryPresenceSignals(per).map(x=>x.score);
 if(engine===engineIds[5])return trendScores(per);
 if(engine===engineIds[6])return predictivePresenceScores(per);
 if(engine===engineIds[7])return Array(25).fill(1/25);
 return scoresFor(engine,flat,transitions(flat));
}
function logLossWalk(a:number[],maxFolds=100){const min=20;if(a.length<=min)return null;const start=Math.max(min,a.length-maxFolds);const c=counts25(a.slice(0,start));let loss=0,k=0;for(let i=start;i<a.length;i++){const den=i+12.5;loss-=Math.log2((c[a[i]-1]+0.5)/den);c[a[i]-1]++;k++;}return k?loss/k:null;}
function logLossRecency(a:number[],halfLife=20,maxFolds=100){const min=20;if(a.length<=min)return null;const decay=Math.exp(Math.log(0.5)/halfLife);const start=Math.max(min,a.length-maxFolds);const w=Array(25).fill(0);for(let i=0;i<start;i++){for(let j=0;j<25;j++)w[j]*=decay;w[a[i]-1]+=1;}let loss=0,k=0;for(let i=start;i<a.length;i++){const den=w.reduce((x,y)=>x+y,0)+12.5;loss-=Math.log2((w[a[i]-1]+0.5)/den);for(let j=0;j<25;j++)w[j]*=decay;w[a[i]-1]+=1;k++;}return k?loss/k:null;}
function logLossForEngine(a:number[],engine:string,maxFolds=100){const min=20;if(a.length<=min||![engineIds[0],engineIds[3],engineIds[6],engineIds[7]].includes(engine))return null;const start=Math.max(min,a.length-maxFolds);let loss=0,k=0;for(let i=start;i<a.length;i++){const prefix=a.slice(0,i);const mat=transitions(prefix);const probs=scoresFor(engine,prefix,mat);loss-=Math.log2(Math.max(1e-12,probs[a[i]-1]));k++;}return k?{bits:loss/k,folds:k,start_index:start}:null;}
async function api(base:string,key:string,path:string,method="GET",payload?:unknown,prefer?:string){
 const headers={apikey:key,Authorization:"Bearer "+key,"Content-Type":"application/json",...(prefer?{Prefer:prefer}:{})};
 const safeRetry=method.toUpperCase()==="GET"||(prefer||"").includes("resolution=ignore-duplicates");
 let last:unknown;
 for(let i=0;i<(safeRetry?2:1);i++){
  try{
   const r=await fetch(base+"/rest/v1/"+path,{method,headers,body:payload===undefined?undefined:JSON.stringify(payload),signal:AbortSignal.timeout(20000)});
   if(safeRetry&&i<1&&(r.status===429||r.status>=500)){await new Promise(ok=>setTimeout(ok,1000*(2**i)));continue;}
   const t=await r.text();if(!r.ok)throw new Error("REST "+r.status+" "+t.slice(0,300));return t?JSON.parse(t):[];
  }catch(e){last=e;if(!safeRetry||i===1)throw e;await new Promise(ok=>setTimeout(ok,1000*(2**i)));}
 }
 throw last;
}
async function digest(v:unknown){const b=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(JSON.stringify(v)));return [...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join("");}
async function uuidFromSeed(seed:string){const h=(await digest(seed)).slice(0,32).split("");h[12]="8";h[16]=((parseInt(h[16],16)&3)|8).toString(16);const s=h.join("");return s.slice(0,8)+"-"+s.slice(8,12)+"-"+s.slice(12,16)+"-"+s.slice(16,20)+"-"+s.slice(20,32);}
function brtNow(){const now=new Date();const p=Object.fromEntries(new Intl.DateTimeFormat("en-CA",{timeZone:"America/Sao_Paulo",year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",weekday:"short",hourCycle:"h23"}).formatToParts(now).map(x=>[x.type,x.value]));const wd:Record<string,number>={Sun:0,Mon:1,Tue:2,Wed:3,Thu:4,Fri:5,Sat:6};return{date:p.year+"-"+p.month+"-"+p.day,year:p.year,time:p.hour+":"+p.minute,weekday:wd[p.weekday]};}
function addDays(iso:string,days:number){const [y,m,d]=iso.split("-").map(Number);const x=new Date(Date.UTC(y,m-1,d+days));return x.toISOString().slice(0,10);}
Deno.serve(async(req)=>{
 const activeRunIds:string[]=[];
 const token=Deno.env.get("ORBIT_COLLECTOR_TOKEN")||"";
 if(!token||req.headers.get("x-orbit-collector-token")!==token)return new Response("Unauthorized",{status:401});
 const base=Deno.env.get("SUPABASE_URL")!,key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
 try{
  const universes=["PTI_REGULAR","FEDERAL_OFICIAL"];const summary:any={};
  for(const universe of universes){
   activeRunIds.length=0;
   const asOf=brtNow();
   const events=await api(base,key,"orbit_dashboard_events?select=id,universe,draw_date,draw_slot,confirmed_at,status,prizes&universe=eq."+universe+"&status=eq.OFFICIAL_CONFIRMED&draw_date=lte."+asOf.date+"&order=draw_date.asc,draw_slot.asc&limit=20000");
   const nowMs=Date.now();
   const eligibleEvents=events.filter((e:any)=>isEventAvailableAtCutoff(e,asOf.date,asOf.time,nowMs));
   const orderedEvents=eligibleEvents.map((e:any)=>({...e,prizes:(e.prizes||[]).slice().sort((a:any,b:any)=>Number(a.position)-Number(b.position))}));
   const normalized=orderedEvents.filter((e:any)=>e.prizes.length===5&&e.prizes.every((p:any,i:number)=>Number(p.position)===i+1&&Number.isInteger(Number(p.group))&&Number(p.group)>=1&&Number(p.group)<=25));
   const rejectedEvents=events.length-normalized.length;
   const validationAt=new Date().toISOString();
   await api(base,key,"orbit_stage_runs","POST",{component:"ENGINE_BATCH",stage:"VALIDATE_CONFIRMED_INPUT",universe,status:rejectedEvents?"PARTIAL":"SUCCESS",started_at:validationAt,finished_at:validationAt,records_in:events.length,records_out:normalized.length,records_rejected:rejectedEvents,details:{reason:"REQUIRE_EXACTLY_FIVE_DISTINCT_POSITIONS_AND_VALID_GROUPS",universe}},"return=minimal");
   if(!normalized.length){
    const skippedAt=new Date().toISOString();
    await api(base,key,"orbit_stage_runs","POST",{component:"ENGINE_BATCH",stage:"RUN_ENGINES",universe,status:"SKIPPED",started_at:skippedAt,finished_at:skippedAt,records_in:events.length,records_out:0,records_rejected:rejectedEvents,details:{reason:"NO_ELIGIBLE_CONFIRMED_HISTORY",universe}},"return=minimal");
    summary[universe]={events:0,rejected_events:rejectedEvents,status:"NO_CONFIRMED_HISTORY"};continue;
   }
   const datasetHash=await digest(normalized);const runDay=asOf.date;const slotValues:string[]=[...new Set<string>(normalized.map((e:any)=>String(e.draw_slot).slice(0,5)))].sort();const slots:(string|null)[]=[null,...slotValues];
   const runIds:string[]=[];const runPayloads:any[]=[];const scoreRows:any[]=[];const stageRows:any[]=[];const runMap:Record<string,any>={};const runMapById=new Map<string,any>();
   for(const slot of slots){
    const evs=slot?normalized.filter((e:any)=>String(e.draw_slot).slice(0,5)===slot):normalized;
    for(const target of targets){
     let series:number[]=[];
     for(const ev of evs){const gs=ev.prizes.map((p:any)=>Number(p.group));if(target==="TODOS")series.push(...gs);else{const pos=Number(target.slice(1))-1;series.push(gs[pos]);}}
     series=series.filter(x=>Number.isInteger(x)&&x>=1&&x<=25);if(target==="TODOS"?evs.length<2:series.length<2)continue;
     const eventRows:number[][]=evs.map((ev:any)=>counts25(target==="TODOS"?ev.prizes.map((p:any)=>Number(p.group)):[Number(ev.prizes[Number(target.slice(1))-1].group)]));
     const targetPopulation=evs.map((ev:any)=>({event_id:ev.id,draw_date:ev.draw_date,draw_slot:String(ev.draw_slot).slice(0,5),groups:target==="TODOS"?ev.prizes.map((p:any)=>Number(p.group)):[Number(ev.prizes[Number(target.slice(1))-1].group)]}));
     const runDatasetHash=await digest({universe,target,slot:slot||"ALL",engine_version:VERSION,population:targetPopulation});
     const eventPresenceCounts=Array.from({length:25},(_,g)=>eventRows.filter(row=>row[g]>0).length);
     const sampleSize=target==="TODOS"?evs.length:series.length;
     const c=counts25(series),mat=transitions(series),h=target==="TODOS"?null:H(c),mi=mutualInfo(series),hr=entropyRate(mat);
     const ll=target==="TODOS"?null:logLossWalk(series,100),recencyLl=target==="TODOS"?null:logLossRecency(series,20,100),uniform=target==="TODOS"?null:LOG25,gain=ll===null||uniform===null?null:uniform-ll;
     const perEventGroups=target==="TODOS"?evs.map((e:any)=>e.prizes.map((p:any)=>Number(p.group)).filter((g:number)=>Number.isInteger(g)&&g>=1&&g<=25)):[];
     const repeatRate=perEventGroups.length?perEventGroups.filter((gs:number[])=>new Set(gs).size<gs.length).length/perEventGroups.length:null;
     const distinctMean=perEventGroups.length?perEventGroups.reduce((s:number,gs:number[])=>s+new Set(gs).size,0)/perEventGroups.length:null;
     const observedMetrics:any={entropy_marginal_ratio:h===null?null:h/LOG25,entropy_rate_bits:target==="TODOS"?null:hr,entropy_rate_ratio:target==="TODOS"?null:hr/LOG25,conditional_mi_bits:target==="TODOS"?null:mi,conditional_information_rate_percent:target==="TODOS"?null:mi/LOG25*100,uniform_logloss_bits:uniform,frequency_baseline_logloss_bits:ll,frequency_gain_vs_uniform_bits:gain,frequency_gain_rate_percent:gain===null?null:gain/LOG25*100,recency_walkforward_logloss_bits:recencyLl,recency_gain_vs_uniform_bits:recencyLl===null||uniform===null?null:uniform-recencyLl,recency_gain_rate_percent:recencyLl===null||uniform===null?null:(uniform-recencyLl)/LOG25*100};
     if(target==="TODOS"){observedMetrics.repeat_rate_real=repeatRate;observedMetrics.distinct_groups_real=distinctMean;}
     const refs=await api(base,key,"orbit_synthetic_references?select=id,study_id,method,sample_size,metric,metric_value,ci_low,ci_high,parameters,source_document,version&engine_id=eq.synthetic_to_real_v1&universe=eq."+universe+"&target=eq."+target+"&limit=100");
     const referenceComparisons=refs.map((r:any)=>{const observed=observedMetrics[r.metric];const reference=Number(r.metric_value);return{study_id:r.study_id,metric:r.metric,reference_value:reference,observed_value:observed??null,delta_observed_minus_reference:typeof observed==="number"?observed-reference:null,method:r.method,sample_size:r.sample_size,ci_low:r.ci_low,ci_high:r.ci_high,parameters:r.parameters,version:r.version};});
     for(const engine of engineIds){
      const engineStartedAt=Date.now();
      const score=target==="TODOS"?scoresForTodos(engine,evs,series):scoresFor(engine,series,mat,eventRows);const wf=target!=="TODOS"?logLossForEngine(series,engine,100):null;
      const semantics=scoreType(engine,target);const summaryJson={sample_size:sampleSize,position_observations:target==="TODOS"?series.length:null,events:evs.length,entropy_marginal_bits:h,entropy_marginal_ratio:h===null?null:h/LOG25,entropy_rate_bits:target==="TODOS"?null:hr,entropy_rate_ratio:target==="TODOS"?null:hr/LOG25,conditional_mutual_information_bits:target==="TODOS"?null:mi,conditional_information_rate_percent:target==="TODOS"?null:mi/LOG25*100,temporal_metrics_applicable:target!=="TODOS",uniform_logloss_bits:uniform,frequency_walkforward_logloss_bits:ll,uniform_minus_model_gain_bits:gain,model_walkforward_logloss_bits:wf?.bits??null,model_walkforward_folds:wf?.folds??0,model_walkforward_start_index:wf?.start_index??null,model_predictive_advantage_rate_percent:wf&&uniform!==null?((uniform-wf.bits)/LOG25*100):null,frequency_predictive_advantage_rate_percent:gain===null?null:gain/LOG25*100,recency_walkforward_logloss_bits:recencyLl,recency_uniform_minus_model_gain_bits:recencyLl===null||uniform===null?null:uniform-recencyLl,recency_predictive_advantage_rate_percent:recencyLl===null||uniform===null?null:(uniform-recencyLl)/LOG25*100,observed_event_metrics:target==="TODOS"?{repeat_rate:repeatRate,mean_distinct_groups:distinctMean}:null,reference_available:refs.length>0,reference_count:refs.length,reference_comparisons:referenceComparisons,synthetic_layer_status:refs.length?"DIAGNOSTIC_ONLY_NOT_CALIBRATION":"REFERENCE_MISSING",calibration_status:"NOT_CALIBRATED",probability_status:"NORMALIZED_NOT_CALIBRATED",score_semantics:semantics,comparison_note:"Distribuição matematicamente normalizada; não equivale a calibração empírica. Sinais descritivos não demonstram vantagem preditiva."};
      const cutoffAt=new Date().toISOString();const runId=await uuidFromSeed([engine,VERSION,"LIVE",universe,target,slot||"ALL",runDay,runDatasetHash].join("|"));runIds.push(runId);activeRunIds.push(runId);const runEntry={id:runId,scores:score,cutoffAt,sampleSize,datasetHash:runDatasetHash};runMap[engine+"|"+target+"|"+(slot||"ALL")]=runEntry;runMapById.set(runId,runEntry);
      runPayloads.push({id:runId,engine_id:engine,engine_version:VERSION,mode:"LIVE",universe,target,slot:slot?slot:null,date_from:evs[0].draw_date,date_to:evs.at(-1).draw_date,cutoff_at:cutoffAt,dataset_sha256:runDatasetHash,execution_status:"STARTED",parameters:{version:VERSION,window:20,laplace_alpha:0.5,recency_half_life:20,walkforward_max_folds:100,source:"OFFICIAL_CONFIRMED_ONLY",todos_unit:"EVENT_PRESENCE_PER_EVENT",trajectory_signal:"EVENT_INDICATOR_SLOPE",balance_signal:"RECENT_VS_PRIOR_STANDARDIZED_RESIDUAL",entropy_signal:"GROUP_BINARY_CONDITIONAL_ENTROPY",predictive_todos:"BERNOULLI_WALKFORWARD_FREQUENCY_VS_RECENCY"},result_summary:summaryJson});
      const probabilities=probabilityVector(engine,score,target);const ordered=engine===engineIds[7]?seededOrder(runDatasetHash+"|"+target+"|"+(slot||"ALL")+"|"+engine).map(g=>({animal_group:g,score:1/25,probability:1/25})):score.map((v:number,i:number)=>({animal_group:i+1,score:Number.isFinite(v)?v:0,probability:probabilities[i]})).sort((a:any,b:any)=>b.score-a.score||a.animal_group-b.animal_group);
      const rankMap=new Map(ordered.map((x:any,i:number)=>[x.animal_group,i+1]));
      score.forEach((v:number,i:number)=>scoreRows.push({engine_run_id:runId,animal_group:i+1,score:Number.isFinite(v)?v:0,probability:probabilities[i],score_type:semantics,probability_status:"NORMALIZED_NOT_CALIBRATED",rank:rankMap.get(i+1),details:engine===engineIds[7]?{baseline:"UNIFORM_1_25",deterministic_seed:runDatasetHash+"|"+target+"|"+(slot||"ALL")+"|"+engine}:target==="TODOS"?{event_presence_count:eventPresenceCounts[i],event_presence_rate:eventPresenceCounts[i]/Math.max(1,evs.length)}:{count:c[i],proportion:c[i]/series.length}}));
      const finishedAt=new Date().toISOString();stageRows.push({correlation_id:runId,component:"ENGINE",stage:engine,engine_id:engine,universe,target,slot:slot||null,status:"SUCCESS",started_at:new Date(engineStartedAt).toISOString(),finished_at:finishedAt,duration_ms:Date.now()-engineStartedAt,records_in:sampleSize,records_out:25,details:{score_semantics:semantics,probability_status:"NORMALIZED_NOT_CALIBRATED"}});
     }
    }
   }
   for(let i=0;i<runPayloads.length;i+=100)await api(base,key,"orbit_engine_runs?on_conflict=id","POST",runPayloads.slice(i,i+100),"resolution=ignore-duplicates,return=minimal");
   for(let i=0;i<runIds.length;i+=100){const chunk=runIds.slice(i,i+100);const q=encodeURIComponent("("+chunk.join(",")+")");const saved=await api(base,key,"orbit_engine_runs?select=id,cutoff_at&id=in."+q);for(const row of saved){const entry=runMapById.get(row.id);if(entry)entry.cutoffAt=row.cutoff_at;}}
   for(let i=0;i<scoreRows.length;i+=500)await api(base,key,"orbit_engine_scores?on_conflict=engine_run_id,animal_group","POST",scoreRows.slice(i,i+500),"resolution=ignore-duplicates,return=minimal");
   // Read back the persisted ledger before marking any engine run successful.
   const persistedCounts=new Map<string,number>();
   for(let i=0;i<runIds.length;i+=30){
    const chunk=runIds.slice(i,i+30);const q=encodeURIComponent("("+chunk.join(",")+")");
    const persisted=await api(base,key,"orbit_engine_scores?select=engine_run_id&engine_run_id=in."+q+"&limit=1000");
    for(const row of persisted)persistedCounts.set(row.engine_run_id,(persistedCounts.get(row.engine_run_id)||0)+1);
   }
   const incompleteRuns=runIds.filter(id=>persistedCounts.get(id)!==25);
   if(incompleteRuns.length)throw new Error("Persistência incompleta dos 25 scores nos motores: "+incompleteRuns.join(","));
   for(let i=0;i<runIds.length;i+=100){
    const chunk=runIds.slice(i,i+100);const q=encodeURIComponent("("+chunk.join(",")+")");
    await api(base,key,"orbit_engine_runs?execution_status=eq.STARTED&id=in."+q,"PATCH",{execution_status:"SUCCESS",diagnostic:{scores_persisted:25,verified_at:new Date().toISOString()}});
   }
   for(let i=0;i<stageRows.length;i+=500)await api(base,key,"orbit_stage_runs","POST",stageRows.slice(i,i+500),"return=minimal");
   const rules=await api(base,key,"orbit_calendar_rules?select=universe,source_code,effective_from,effective_to,weekday,draw_slot&universe=eq."+universe+"&status=eq.VALIDATED&order=effective_from.desc&limit=2000");
   const local=brtNow();const usedSlots=new Set<string>();const forecastRows:any[]=[];const forecastScoreRows:any[]=[];const forecastStartedAt=Date.now();
   const scheduleRules:any[]=rules.map((r:any)=>({...r,calendar_status:"VALIDATED"}));
   const observed=await api(base,key,"orbit_observed_calendar?select=universe,source_code,observed_year,weekday,draw_slot,first_observed_date,last_observed_date,dates_observed,source_captures,prize_observations&universe=eq."+universe+"&last_observed_date=gte."+addDays(local.date,-30)+"&dates_observed=gte.3&order=last_observed_date.desc&limit=2000");
   // PT-RIO may use a clearly marked provisional observed calendar.
   // Federal forecasts require an explicitly validated Federal calendar rule.
   if(universe==="PTI_REGULAR"){
    for(const o of observed){
     scheduleRules.push({...o,effective_from:o.first_observed_date,effective_to:null,calendar_status:"PROVISIONAL",calendar_evidence:{source_code:o.source_code,observed_year:o.observed_year,first_observed_date:o.first_observed_date,last_observed_date:o.last_observed_date,dates_observed:o.dates_observed,source_captures:o.source_captures,prize_observations:o.prize_observations}});
    }
   }
   for(const rule of scheduleRules){
    if(rule.weekday===null||rule.weekday===undefined)continue;
    const slotKey=String(rule.draw_slot).slice(0,5);const dedupe=String(rule.weekday)+"|"+slotKey;
    if(usedSlots.has(dedupe))continue;
    let delta=(Number(rule.weekday)-local.weekday+7)%7;if(delta===0&&slotKey<=local.time)delta=7;
    const targetDate=addDays(local.date,delta);
    if(targetDate<rule.effective_from||(rule.effective_to&&targetDate>rule.effective_to))continue;
    usedSlots.add(dedupe);
    const existing=await api(base,key,"orbit_forecast_dashboard?select=id,engine_id,engine_version,target,calendar_status,universe&universe=eq."+universe+"&target_date=eq."+targetDate+"&target_slot=eq."+slotKey+"&limit=1000");
    const existingKeys=new Set(existing.map((x:any)=>x.engine_id+"|"+x.engine_version+"|"+x.target+"|"+x.calendar_status));
    for(const engine of engineIds)for(const target of targets){
     
     const keyRun=runMap[engine+"|"+target+"|"+slotKey];const identity=engine+"|"+VERSION+"|"+target+"|"+rule.calendar_status;
     if(!keyRun){await api(base,key,"orbit_stage_runs","POST",{correlation_id:null,component:"FORECAST",stage:engine,engine_id:engine,universe,target,slot:slotKey,status:"SKIPPED",started_at:new Date().toISOString(),finished_at:new Date().toISOString(),records_in:0,records_out:0,details:{reason:"MISSING_ENGINE_RUN",target_date:targetDate,calendar_status:rule.calendar_status}},"return=minimal");continue;}if(existingKeys.has(identity))continue;
     const pvec=probabilityVector(engine,keyRun.scores,target);const ordered=engine===engineIds[7]?seededOrder(keyRun.datasetHash+"|"+targetDate+"|"+slotKey+"|"+target+"|"+engine).map(g=>({animal_group:g,score:1/25,probability:1/25})):keyRun.scores.map((v:number,i:number)=>({animal_group:i+1,score:Number.isFinite(v)?v:0,probability:pvec[i]})).sort((a:any,b:any)=>b.score-a.score||a.animal_group-b.animal_group);
     const selected=ordered[0].animal_group;const picks=target==="TODOS"?ordered.slice(0,2).map((x:any)=>x.animal_group):[selected];const top3=ordered.slice(0,3).map((x:any)=>x.animal_group);const forecastId=await uuidFromSeed(["forecast",engine,VERSION,universe,target,targetDate,slotKey,rule.calendar_status].join("|"));
     forecastRows.push({id:forecastId,engine_run_id:keyRun.id,engine_id:engine,engine_version:VERSION,universe,event_id:null,target,target_date:targetDate,target_slot:slotKey,calendar_status:rule.calendar_status,registered_at:new Date().toISOString(),cutoff_at:keyRun.cutoffAt,dataset_sha256:keyRun.datasetHash,selected_group:selected,selected_groups:picks,probability_status:"NORMALIZED_NOT_CALIBRATED",score_semantics:scoreType(engine,target),baseline_name:engine===engineIds[7]?"uniform_1_25":"engine_specific_score",rationale:{engine_id:engine,engine_version:VERSION,sample_size:keyRun.sampleSize,selection_size:picks.length,selection_semantics:target==="TODOS"?"TWO_GROUPS_BOTH_REQUIRED":"ONE_POSITIONAL_GROUP",selected_score:ordered[0],top3_alternative_groups:top3,top3_alternative_scores:ordered.slice(0,3),random_seed:engine===engineIds[7]?keyRun.datasetHash+"|"+targetDate+"|"+slotKey+"|"+target+"|"+engine:null,calendar_status:rule.calendar_status,calendar_evidence:rule.calendar_evidence||null,preregistration:"Palpite principal único por motor, distribuição normalizada não calibrada; sem alegação de vantagem preditiva."}});
     ordered.forEach((x:any,i:number)=>forecastScoreRows.push({forecast_id:forecastId,animal_group:x.animal_group,score:x.score,probability:x.probability,rank:i+1}));
    }
   }
   const insertedForecastIds=new Set<string>();
   for(let i=0;i<forecastRows.length;i+=100){const inserted=await api(base,key,"orbit_forecasts?on_conflict=universe,engine_id,engine_version,target_date,target_slot,target,calendar_status","POST",forecastRows.slice(i,i+100),"resolution=ignore-duplicates,return=representation");inserted.forEach((x:any)=>insertedForecastIds.add(x.id));}
   const newForecastScores=forecastScoreRows.filter(x=>insertedForecastIds.has(x.forecast_id));
   for(let i=0;i<newForecastScores.length;i+=500)await api(base,key,"orbit_forecast_scores?on_conflict=forecast_id,animal_group","POST",newForecastScores.slice(i,i+500),"resolution=ignore-duplicates,return=minimal");
   await api(base,key,"orbit_stage_runs","POST",{correlation_id:runIds[0]||null,component:"FORECAST",stage:"PREREGISTRATION",universe,status:forecastRows.length?"SUCCESS":"SKIPPED",started_at:new Date(forecastStartedAt).toISOString(),finished_at:new Date().toISOString(),duration_ms:Date.now()-forecastStartedAt,records_in:forecastRows.length,records_out:insertedForecastIds.size,details:{calendar_rules:scheduleRules.length,forecast_score_rows:newForecastScores.length}},"return=minimal");
   const snapshot={event_count:normalized.length,date_from:normalized[0].draw_date,date_to:normalized.at(-1).draw_date,dataset_sha256:datasetHash,engine_runs:runIds.length,engines:engineIds,synthetic_layer:"TRANSVERSAL_NOT_A_FORECAST_ENGINE",targets,slots_processed:slots.length};
   await api(base,key,"orbit_daily_snapshots?on_conflict=snapshot_date,universe,dataset_sha256","POST",{snapshot_date:new Date().toISOString().slice(0,10),universe,dataset_sha256:datasetHash,metrics:snapshot,engine_run_ids:runIds},"resolution=ignore-duplicates,return=minimal");
   summary[universe]={...snapshot,forecasts_preregistered:insertedForecastIds.size,status:"SNAPSHOT_WRITTEN"};
  }
  return Response.json({ok:true,summary});
 }catch(e){try{
  for(let i=0;i<activeRunIds.length;i+=100){const chunk=activeRunIds.slice(i,i+100);const q=encodeURIComponent("("+chunk.join(",")+")");await api(base,key,"orbit_engine_runs?execution_status=eq.STARTED&id=in."+q,"PATCH",{execution_status:"FAILED",diagnostic:{error:String(e).slice(0,2000),failed_at:new Date().toISOString()}});}
  await api(base,key,"orbit_stage_runs","POST",{component:"ENGINE_BATCH",stage:"RUN_ENGINES",status:"FAILED",finished_at:new Date().toISOString(),error_code:"RUN_FAILED",error_message:String(e).slice(0,2000),details:{function:"run-engines"}},"return=minimal");}catch(_){ }return Response.json({ok:false,error:String(e)},{status:500});}
});
