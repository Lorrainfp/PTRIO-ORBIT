// PT-RIO collector. The function is invoked by Supabase Cron; a private token is required.
const VERSION = "orbit_collector_v1";
const UA = "PT-RIO-ORBIT/1.0 (research collector; contact: repository owner)";
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
async function fetchRetry(url:string,init:RequestInit={},attempts=2){
 let last:unknown;
 for(let i=0;i<attempts;i++){
  try{const r=await fetch(url,{...init,signal:init.signal||AbortSignal.timeout(12000)});if(i<attempts-1&&(r.status===429||r.status>=500)){await wait(1000*(2**i));continue;}return r;}
  catch(e){last=e;if(i<attempts-1){await wait(1000*(2**i));continue;}throw e;}
 }
 throw last;
}
import { parseOjogo, parseResult, parsePix, type Obs } from "../_shared/pt-rio-parsers.ts";
async function allowedByRobots(base:string,path:string){
 try{
  const r=await fetchRetry(base+"/robots.txt",{headers:{"user-agent":UA}});
  if(!r.ok&&r.status!==404)return false;
  if(r.status===404)return true;
  const txt=await r.text(); let applies=false,blocked:string[]=[];
  for(const line of txt.split(/\r?\n/)){const [k0,...rest]=line.split(":");const k=(k0||"").trim().toLowerCase(),v=rest.join(":").trim();if(k==="user-agent"){applies=v==="*"||UA.toLowerCase().includes(v.toLowerCase());}else if(applies&&k==="disallow"&&v)blocked.push(v);}
  return !blocked.some(x=>path.startsWith(x));
 }catch{return false;}
}
async function rest(base:string,key:string,path:string,init:RequestInit={}){
 const headers=new Headers({"apikey":key,"authorization":"Bearer "+key,"content-type":"application/json"});
 if(init.headers)new Headers(init.headers).forEach((v,k)=>headers.set(k,v));
 const method=(init.method||"GET").toUpperCase();const safeRetry=method==="GET"||(headers.get("Prefer")||"").includes("resolution=ignore-duplicates");let r:Response|undefined;for(let i=0;i<(safeRetry?2:1);i++){try{r=await fetch(base+"/rest/v1/"+path,{...init,headers,signal:AbortSignal.timeout(15000)});if(safeRetry&&i<1&&(r.status===429||r.status>=500)){await wait(1000*(2**i));continue;}break;}catch(e){if(!safeRetry||i===1)throw e;await wait(1000*(2**i));}}if(!r)throw new Error("Supabase REST sem resposta");
 const body=await r.text(); if(!r.ok)throw new Error("Supabase REST "+r.status+": "+body.slice(0,400));
 return body?JSON.parse(body):null;
}
async function stage(base:string,key:string,payload:Record<string,unknown>):Promise<boolean>{
 try{await rest(base,key,"orbit_stage_runs",{method:"POST",body:JSON.stringify(payload)});return true;}
 catch(e){console.error("Falha ao registrar telemetria",String(e));return false;}
}
async function readTextLimited(response:Response,maxBytes=5*1024*1024):Promise<string>{
 const declared=Number(response.headers.get("content-length")||0);
 if(declared>maxBytes)throw new Error("Resposta acima de 5 MB");
 if(!response.body){const text=await response.text();if(new TextEncoder().encode(text).length>maxBytes)throw new Error("Resposta acima de 5 MB");return text;}
 const reader=response.body.getReader();const chunks:Uint8Array[]=[];let total=0;
 try{
  while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>maxBytes){await reader.cancel();throw new Error("Resposta acima de 5 MB");}chunks.push(value);}
 }finally{reader.releaseLock();}
 const merged=new Uint8Array(total);let offset=0;for(const chunk of chunks){merged.set(chunk,offset);offset+=chunk.byteLength;}
 return new TextDecoder().decode(merged);
}
async function sha(text:string){const b=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(text));return [...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join("");}
Deno.serve(async(req)=>{
 const token=Deno.env.get("ORBIT_COLLECTOR_TOKEN")||"", supplied=req.headers.get("x-orbit-collector-token")||"";
 if(!token||supplied!==token)return new Response("Unauthorized",{status:401});
 const base=Deno.env.get("SUPABASE_URL")!, key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
 const started=Date.now();
 let run:any=null; const sourceResults:Record<string,unknown>={}; let captures=0,observations=0,duplicates=0,errors=0;
 try{
  run=(await rest(base,key,"orbit_collector_runs",{method:"POST",headers:{Prefer:"return=representation"},body:JSON.stringify({status:"RUNNING"})}))[0];
  const sources=await rest(base,key,"orbit_sources?select=id,code,base_url&enabled=eq.true&universe=eq.PTI_REGULAR");
  if(!sources.length){errors++;sourceResults.NO_ENABLED_SOURCES={status:"FAILED",reason:"Nenhuma fonte PT-RIO habilitada"};}
  const today=new Date(new Date().toLocaleString("en-US",{timeZone:"America/Sao_Paulo"}));
  const iso=(d:Date)=>d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");
  const candidates:{source_id:string;date:string;slot:string;position:number;milhar:string;group:number;raw_id:string}[]=[];
  for(const src of sources){
   const dates=src.code==="OJOGODOBICHO"?[new Date(today)]:[new Date(today),new Date(today.getTime()-86400000)];
   for(const d of dates){
    const sourceStageStarted=Date.now();let sourceInserted=0,sourceDuplicates=0;
    const br=String(d.getDate()).padStart(2,"0")+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+d.getFullYear();
    const path=src.code==="OJOGODOBICHO"?"/deu_no_poste.htm":src.code==="RESULTADO_FACIL"?"/resultados-pt-rio-do-dia-"+iso(d):"/resultados/deu-no-poste/"+br;
    const url=src.base_url+path;
    if(!await allowedByRobots(src.base_url,path)){errors++;sourceResults[src.code+"_"+iso(d)]={status:"ROBOTS_BLOCKED"};if(!await stage(base,key,{correlation_id:run?.id||null,component:"COLLECTOR",stage:"ROBOTS_CHECK",universe:"PTI_REGULAR",status:"FAILED",started_at:new Date(sourceStageStarted).toISOString(),finished_at:new Date().toISOString(),duration_ms:Date.now()-sourceStageStarted,records_rejected:1,error_code:"ROBOTS_BLOCKED",error_message:"Fonte não autorizou coleta conforme robots.txt",details:{source:src.code,date:iso(d),path}}))errors++;continue;}
    try{
     const response=await fetchRetry(url,{headers:{"user-agent":UA,"accept":"text/html"},redirect:"follow"});
     const html=await readTextLimited(response);
     const digest=await sha(html);
     if(!response.ok)errors++;
     let parsed:Obs[]=response.ok?(src.code==="OJOGODOBICHO"?parseOjogo(html):src.code==="RESULTADO_FACIL"?parseResult(html):parsePix(html)):[];
     if(response.ok&&!parsed.length)errors++;
     const capture=await rest(base,key,"orbit_raw_captures?on_conflict=source_id,content_sha256",{method:"POST",headers:{Prefer:"return=representation,resolution=ignore-duplicates"},body:JSON.stringify({source_id:src.id,requested_url:url,http_status:response.status,content_type:response.headers.get("content-type"),content_sha256:digest,byte_length:new TextEncoder().encode(html).length,body_text:html,capture_status:response.ok?(parsed.length?"FETCHED":"PARSE_ERROR"):"HTTP_ERROR",parser_version:VERSION,error_text:parsed.length?null:"Nenhuma linha reconhecida"})});
     let raw=capture?.[0];
     if(!raw){const existing=await rest(base,key,"orbit_raw_captures?select=id&source_id=eq."+src.id+"&content_sha256=eq."+digest);raw=existing[0];}
     if(raw&&response.ok&&parsed.length){
      captures++;
      const rows=parsed.map(x=>({raw_capture_id:raw.id,source_id:src.id,universe:"PTI_REGULAR",draw_date:x.date,draw_slot:x.slot,position:x.position,milhar:x.milhar,animal_group:x.group,parser_version:VERSION}));
      const inserted=await rest(base,key,"orbit_source_observations?on_conflict=raw_capture_id,draw_date,draw_slot,position",{method:"POST",headers:{Prefer:"resolution=ignore-duplicates,return=representation"},body:JSON.stringify(rows)});
      const insertedCount=Array.isArray(inserted)?inserted.length:0;
      observations+=insertedCount;
      sourceInserted=insertedCount;
      sourceDuplicates=Math.max(0,rows.length-insertedCount);
      duplicates+=sourceDuplicates;
      for(const x of parsed)candidates.push({...x,source_id:src.id,raw_id:raw.id});
     }
     sourceResults[src.code+"_"+iso(d)]={http:response.status,status:response.ok?(parsed.length?"PARSED":"PARSE_EMPTY"):"HTTP_ERROR",parsed:parsed.length,sha256:digest};
     if(!await stage(base,key,{correlation_id:run?.id||null,component:"COLLECTOR",stage:"CAPTURE_PARSE_PERSIST",universe:"PTI_REGULAR",status:response.ok?(parsed.length?"SUCCESS":"PARTIAL"):"FAILED",started_at:new Date(sourceStageStarted).toISOString(),finished_at:new Date().toISOString(),duration_ms:Date.now()-sourceStageStarted,records_in:new TextEncoder().encode(html).length,records_out:sourceInserted,error_code:parsed.length?null:"PARSE_EMPTY",error_message:parsed.length?null:"Nenhum resultado reconhecido",details:{source:src.code,date:iso(d),http_status:response.status,capture_sha256:digest,parsed_rows:parsed.length,observations_written:sourceInserted,duplicates_ignored:sourceDuplicates}}))errors++;
    }catch(e){errors++;sourceResults[src.code+"_"+iso(d)]={error:String(e)};if(!await stage(base,key,{correlation_id:run?.id||null,component:"COLLECTOR",stage:"CAPTURE_PARSE_PERSIST",universe:"PTI_REGULAR",status:"FAILED",started_at:new Date(sourceStageStarted).toISOString(),finished_at:new Date().toISOString(),duration_ms:Date.now()-sourceStageStarted,records_rejected:1,error_code:"SOURCE_EXCEPTION",error_message:String(e).slice(0,2000),details:{source:src.code,date:iso(d),path}}))errors++;}
    await wait(4000);
   }
  }
  const keys=new Map<string,boolean>(); for(const x of candidates)keys.set(x.date+"|"+x.slot,true);
  const reconciliations=[];
  for(const k of keys.keys()){const [d,t]=k.split("|");const reconcileStarted=Date.now();const result=await rest(base,key,"rpc/orbit_reconcile_event",{method:"POST",body:JSON.stringify({p_date:d,p_slot:t,p_universe:"PTI_REGULAR"})});reconciliations.push(result);if(!await stage(base,key,{correlation_id:run?.id||null,component:"RECONCILIATION",stage:"RECONCILE_EVENT",universe:"PTI_REGULAR",status:result?.status==="CONFLICT"?"PARTIAL":result?.status==="PENDING_RECONCILIATION"||result?.status==="INCOMPLETE"?"PARTIAL":"SUCCESS",started_at:new Date(reconcileStarted).toISOString(),finished_at:new Date().toISOString(),duration_ms:Date.now()-reconcileStarted,records_in:candidates.filter(x=>x.date===d&&x.slot===t).length,records_out:result?.positions_consensus||0,records_rejected:result?.conflicting_positions||0,details:{date:d,slot:t,result}}))errors++;}
  const status=errors===0?"SUCCESS":captures||observations||duplicates?"PARTIAL":"FAILED";
  await rest(base,key,"orbit_collector_runs?id=eq."+run.id,{method:"PATCH",body:JSON.stringify({finished_at:new Date().toISOString(),status,source_results:{...sourceResults,reconciliations},captured_count:captures,observation_count:observations,error_count:errors,runtime_ms:Date.now()-started})});
  const telemetryOk=await stage(base,key,{correlation_id:run.id,component:"COLLECTOR",stage:"COLLECTOR_BATCH",universe:"PTI_REGULAR",status,started_at:new Date(started).toISOString(),finished_at:new Date().toISOString(),duration_ms:Date.now()-started,records_in:sources.length,records_out:observations,records_rejected:errors,details:{captures,reconciliations:reconciliations.length,duplicates_ignored:duplicates}});
  if(!telemetryOk){errors++;const degraded=captures||observations||duplicates?"PARTIAL":"FAILED";await rest(base,key,"orbit_collector_runs?id=eq."+run.id,{method:"PATCH",body:JSON.stringify({status:degraded,error_count:errors})});return Response.json({ok:false,run_id:run.id,status:degraded,captures,observations,duplicates,errors,reconciliations});}
  return Response.json({ok:errors===0,run_id:run.id,status,captures,observations,duplicates,errors,reconciliations});
 }catch(e){
  if(run){try{await rest(base,key,"orbit_collector_runs?id=eq."+run.id,{method:"PATCH",body:JSON.stringify({finished_at:new Date().toISOString(),status:"FAILED",source_results:sourceResults,error_count:errors+1,runtime_ms:Date.now()-started})});}catch{}await stage(base,key,{correlation_id:run.id,component:"COLLECTOR",stage:"COLLECTOR_BATCH",universe:"PTI_REGULAR",status:"FAILED",started_at:new Date(started).toISOString(),finished_at:new Date().toISOString(),duration_ms:Date.now()-started,records_rejected:errors+1,error_code:"COLLECTOR_BATCH_FAILED",error_message:String(e).slice(0,2000),details:{source_results:sourceResults}});}
  return Response.json({ok:false,error:String(e)},{status:500});
 }
});
