// Daily descriptive/statistical engine batch. Reads only OFFICIAL_CONFIRMED events.
const VERSION="orbit_engines_v1";
const targets=["G1","G2","G3","G4","G5","TODOS"];
const engineIds=["frequency_distribution_v1","trajectory_race_v1","equilibrium_deviation_v1","conditional_dependence_v1","entropy_rate_v1","trend_windows_v1","synthetic_to_real_v1","walkforward_validation_v1"];
function H(counts:number[]){const n=counts.reduce((a,b)=>a+b,0);return n?counts.filter(x=>x>0).reduce((s,x)=>{const p=x/n;return s-p*Math.log2(p)},0):0;}
function counts25(a:number[]){const c=Array(25).fill(0);a.forEach(g=>{if(Number.isInteger(g)&&g>=1&&g<=25)c[g-1]++});return c;}
function slope(a:number[]){const n=a.length;if(n<2)return 0;const xbar=(n-1)/2,ybar=a.reduce((x,y)=>x+y,0)/n;let num=0,den=0;a.forEach((y,i)=>{num+=(i-xbar)*(y-ybar);den+=(i-xbar)*(i-xbar)});return den?num/den:0;}
function transitions(a:number[]){const mat=Array.from({length:25},()=>Array(25).fill(0));for(let i=1;i<a.length;i++)mat[a[i-1]-1][a[i]-1]++;return mat;}
function entropyRate(mat:number[][]){let total=0,weighted=0;for(const row of mat){const n=row.reduce((a,b)=>a+b,0);if(n){weighted+=n*H(row);total+=n;}}return total?weighted/total:0;}
function mutualInfo(a:number[]){if(a.length<2)return 0;const prev=counts25(a.slice(0,-1)),next=counts25(a.slice(1)),mat=transitions(a),n=a.length-1;let joint=0;for(const row of mat){for(const x of row){if(x){const p=x/n;joint-=p*Math.log2(p)}}}return H(prev)+H(next)-joint;}
function scoresFor(engine:string,a:number[],mat:number[][]){
 const n=a.length,c=counts25(a),last=a.at(-1)??1,prob=mat[last-1].map(x=>(x+0.5)/(mat[last-1].reduce((u,v)=>u+v,0)+12.5));
 if(engine===engineIds[0])return c.map(x=>(x+0.5)/(n+12.5));
 if(engine===engineIds[1]){const cum=Array.from({length:25},()=>[] as number[]),run=Array(25).fill(0);a.forEach(g=>{run[g-1]++;run.forEach((v,i)=>cum[i].push(v))});return cum.map(x=>slope(x));}
 if(engine===engineIds[2]){const exp=n/25,sd=Math.sqrt(Math.max(1e-9,n*(1/25)*(24/25)));return c.map(x=>(x-exp)/sd);}
 if(engine===engineIds[3])return prob;
 if(engine===engineIds[4]){const hr=entropyRate(mat);return prob.map(p=>p*(1-hr/Math.log2(25)));}
 if(engine===engineIds[5]){const w=Math.max(1,Math.min(20,Math.floor(n/2)));const recent=counts25(a.slice(-w)),prior=counts25(a.slice(-2*w,-w));return recent.map((x,i)=>x/w-prior[i]/w);}
 if(engine===engineIds[6])return c.map(x=>(x+0.5)/(n+12.5));
 return c.map(x=>(x+0.5)/(n+12.5));
}
function logLossWalk(a:number[]){const min=20;if(a.length<=min)return null;let loss=0,k=0;const c=Array(25).fill(0);for(let i=0;i<a.length;i++){const g=a[i];if(i>=min){const den=i+12.5;loss-=Math.log2((c[g-1]+0.5)/den);k++;}c[g-1]++;}return k?loss/k:null;}
async function api(base:string,key:string,path:string,method="GET",payload?:unknown,prefer?:string){
 const r=await fetch(base+"/rest/v1/"+path,{method,headers:{apikey:key,Authorization:"Bearer "+key,"Content-Type":"application/json",...(prefer?{Prefer:prefer}:{})},body:payload===undefined?undefined:JSON.stringify(payload)});
 const t=await r.text();if(!r.ok)throw new Error("REST "+r.status+" "+t.slice(0,300));return t?JSON.parse(t):[];
}
async function digest(v:unknown){const b=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(JSON.stringify(v)));return [...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join("");}
Deno.serve(async(req)=>{
 const token=Deno.env.get("ORBIT_COLLECTOR_TOKEN")||"";
 if(!token||req.headers.get("x-orbit-collector-token")!==token)return new Response("Unauthorized",{status:401});
 const base=Deno.env.get("SUPABASE_URL")!,key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
 try{
  const universes=["PTI_REGULAR"];const summary:any={};
  for(const universe of universes){
   const events=await api(base,key,"orbit_dashboard_events?select=id,universe,draw_date,draw_slot,status,prizes&universe=eq."+universe+"&status=eq.OFFICIAL_CONFIRMED&order=draw_date.asc,draw_slot.asc&limit=20000");
   const normalized=events.map((e:any)=>({...e,prizes:(e.prizes||[]).sort((a:any,b:any)=>a.position-b.position)})).filter((e:any)=>e.prizes.length===5);
   if(!normalized.length){summary[universe]={events:0,status:"NO_CONFIRMED_HISTORY"};continue;}
   const datasetHash=await digest(normalized);const slotValues:string[]=[...new Set<string>(normalized.map((e:any)=>String(e.draw_slot).slice(0,5)))].sort();const slots:(string|null)[]=[null,...slotValues];
   const runIds:string[]=[];const runPayloads:any[]=[];const scoreRows:any[]=[];
   for(const slot of slots){
    const evs=slot?normalized.filter((e:any)=>String(e.draw_slot).slice(0,5)===slot):normalized;
    for(const target of targets){
     let series:number[]=[];
     for(const ev of evs){const gs=ev.prizes.map((p:any)=>Number(p.group));if(target==="TODOS")series.push(...gs);else{const pos=Number(target.slice(1))-1;series.push(gs[pos]);}}
     series=series.filter(x=>Number.isInteger(x)&&x>=1&&x<=25);if(series.length<2)continue;
     const c=counts25(series),mat=transitions(series),h=H(c),mi=mutualInfo(series),hr=entropyRate(mat);
     const ll=logLossWalk(series),uniform=Math.log2(25),gain=ll===null?null:uniform-ll;
     for(const engine of engineIds){
      const score=scoresFor(engine,series,mat);
      const refs=engine===engineIds[6]?await api(base,key,"orbit_synthetic_references?select=id,metric,metric_value,version&engine_id=eq."+engine+"&universe=eq."+universe+"&target=eq."+target+"&limit=100"):[];
      const summaryJson={sample_size:series.length,events:evs.length,entropy_marginal_bits:h,entropy_rate_bits:hr,conditional_mutual_information_bits:mi,uniform_logloss_bits:uniform,frequency_walkforward_logloss_bits:ll,uniform_minus_model_gain_bits:gain,reference_available:refs.length>0,reference_count:refs.length,score_semantics:engine===engineIds[6]&&!refs.length?"DESCRIPTIVE_FALLBACK_REFERENCE_MISSING":"DESCRIPTIVE_SCORE_NOT_HOMOLOGATED"};
      const runId=crypto.randomUUID();runIds.push(runId);
      runPayloads.push({id:runId,engine_id:engine,engine_version:VERSION,mode:"LIVE",universe,target,slot:slot?slot:null,date_from:evs[0].draw_date,date_to:evs.at(-1).draw_date,cutoff_at:new Date().toISOString(),dataset_sha256:datasetHash,parameters:{version:VERSION,window:20,laplace_alpha:0.5,source:"OFFICIAL_CONFIRMED_ONLY"},result_summary:summaryJson});
      const ordered=score.map((v:number,i:number)=>({animal_group:i+1,score:Number.isFinite(v)?v:0})).sort((a:any,b:any)=>b.score-a.score||a.animal_group-b.animal_group);
      const rankMap=new Map(ordered.map((x:any,i:number)=>[x.animal_group,i+1]));
      score.forEach((v:number,i:number)=>scoreRows.push({engine_run_id:runId,animal_group:i+1,score:Number.isFinite(v)?v:0,rank:rankMap.get(i+1),details:{count:c[i],proportion:c[i]/series.length}}));
     }
    }
   }
   for(let i=0;i<runPayloads.length;i+=100)await api(base,key,"orbit_engine_runs","POST",runPayloads.slice(i,i+100),"return=minimal");
   for(let i=0;i<scoreRows.length;i+=500)await api(base,key,"orbit_engine_scores","POST",scoreRows.slice(i,i+500),"return=minimal");
   const snapshot={event_count:normalized.length,date_from:normalized[0].draw_date,date_to:normalized.at(-1).draw_date,dataset_sha256:datasetHash,engine_runs:runIds.length,engines:engineIds,targets,slots_processed:slots.length};
   await api(base,key,"orbit_daily_snapshots?on_conflict=snapshot_date,universe,dataset_sha256","POST",{snapshot_date:new Date().toISOString().slice(0,10),universe,dataset_sha256:datasetHash,metrics:snapshot,engine_run_ids:runIds},"resolution=ignore-duplicates,return=minimal");
   summary[universe]={...snapshot,status:"SNAPSHOT_WRITTEN"};
  }
  return Response.json({ok:true,summary});
 }catch(e){return Response.json({ok:false,error:String(e)},{status:500});}
});
