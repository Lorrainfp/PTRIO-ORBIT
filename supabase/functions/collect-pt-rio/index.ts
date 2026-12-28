// PT-RIO collector. The function is invoked by Supabase Cron; a private token is required.
const VERSION = "orbit_collector_v1";
const UA = "PT-RIO-ORBIT/1.0 (research collector; contact: repository owner)";
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
async function fetchRetry(url:string,init:RequestInit={},attempts=3){
 let last:unknown;
 for(let i=0;i<attempts;i++){
  try{const r=await fetch(url,{...init,signal:init.signal||AbortSignal.timeout(20000)});if(i<attempts-1&&(r.status===429||r.status>=500)){await wait(1000*(2**i));continue;}return r;}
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
 const method=(init.method||"GET").toUpperCase();const safeRetry=method==="GET"||(headers.get("Prefer")||"").includes("resolution=ignore-duplicates");let r:Response|undefined;for(let i=0;i<(safeRetry?3:1);i++){try{r=await fetch(base+"/rest/v1/"+path,{...init,headers,signal:AbortSignal.timeout(20000)});if(safeRetry&&i<2&&(r.status===429||r.status>=500)){await wait(1000*(2**i));continue;}break;}catch(e){if(!safeRetry||i===2)throw e;await wait(1000*(2**i));}}if(!r)throw new Error("Supabase REST sem resposta");
 const body=await r.text(); if(!r.ok)throw new Error("Supabase REST "+r.status+": "+body.slice(0,400));
 return body?JSON.parse(body):null;
}
async function sha(text:string){const b=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(text));return [...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join("");}
Deno.serve(async(req)=>{
 const token=Deno.env.get("ORBIT_COLLECTOR_TOKEN")||"", supplied=req.headers.get("x-orbit-collector-token")||"";
 if(!token||supplied!==token)return new Response("Unauthorized",{status:401});
 const base=Deno.env.get("SUPABASE_URL")!, key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
 const started=Date.now();
 let run:any=null; const sourceResults:Record<string,unknown>={}; let captures=0,observations=0,errors=0;
 try{
  run=(await rest(base,key,"orbit_collector_runs",{method:"POST",headers:{Prefer:"return=representation"},body:JSON.stringify({status:"RUNNING"})}))[0];
  const sources=await rest(base,key,"orbit_sources?select=id,code,base_url&enabled=eq.true&universe=eq.PTI_REGULAR");
  const today=new Date(new Date().toLocaleString("en-US",{timeZone:"America/Sao_Paulo"}));
  const iso=(d:Date)=>d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");
  const candidates:{source_id:string;date:string;slot:string;position:number;milhar:string;group:number;raw_id:string}[]=[];
  for(const src of sources){
   const dates=src.code==="OJOGODOBICHO"?[new Date(today)]:[new Date(today),new Date(today.getTime()-86400000)];
   for(const d of dates){
    const br=String(d.getDate()).padStart(2,"0")+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+d.getFullYear();
    const path=src.code==="OJOGODOBICHO"?"/deu_no_poste.htm":src.code==="RESULTADO_FACIL"?"/resultados-pt-rio-do-dia-"+iso(d):"/resultados/deu-no-poste/"+br;
    const url=src.base_url+path;
    if(!await allowedByRobots(src.base_url,path)){errors++;sourceResults[src.code+"_"+iso(d)]={status:"ROBOTS_BLOCKED"};continue;}
    try{
     const response=await fetchRetry(url,{headers:{"user-agent":UA,"accept":"text/html"},redirect:"follow"});
     const html=await response.text();
     if(html.length>5*1024*1024)throw new Error("Resposta acima de 5 MB");
     const digest=await sha(html);
     if(!response.ok)errors++;
     let parsed:Obs[]=response.ok?(src.code==="OJOGODOBICHO"?parseOjogo(html):src.code==="RESULTADO_FACIL"?parseResult(html):parsePix(html)):[];
     const capture=await rest(base,key,"orbit_raw_captures?on_conflict=source_id,content_sha256",{method:"POST",headers:{Prefer:"return=representation,resolution=ignore-duplicates"},body:JSON.stringify({source_id:src.id,requested_url:url,http_status:response.status,content_type:response.headers.get("content-type"),content_sha256:digest,byte_length:new TextEncoder().encode(html).length,body_text:html,capture_status:response.ok?(parsed.length?"FETCHED":"PARSE_ERROR"):"HTTP_ERROR",parser_version:VERSION,error_text:parsed.length?null:"Nenhuma linha reconhecida"})});
     let raw=capture?.[0];
     if(!raw){const existing=await rest(base,key,"orbit_raw_captures?select=id&source_id=eq."+src.id+"&content_sha256=eq."+digest);raw=existing[0];}
     if(raw&&response.ok&&parsed.length){
      captures++;
      const rows=parsed.map(x=>({raw_capture_id:raw.id,source_id:src.id,universe:"PTI_REGULAR",draw_date:x.date,draw_slot:x.slot,position:x.position,milhar:x.milhar,animal_group:x.group,parser_version:VERSION}));
      await rest(base,key,"orbit_source_observations?on_conflict=raw_capture_id,draw_date,draw_slot,position",{method:"POST",headers:{Prefer:"resolution=ignore-duplicates,return=minimal"},body:JSON.stringify(rows)});
      observations+=rows.length;
      for(const x of parsed)candidates.push({...x,source_id:src.id,raw_id:raw.id});
     }
     sourceResults[src.code+"_"+iso(d)]={http:response.status,status:response.ok?(parsed.length?"PARSED":"PARSE_EMPTY"):"HTTP_ERROR",parsed:parsed.length,sha256:digest};
    }catch(e){errors++;sourceResults[src.code+"_"+iso(d)]={error:String(e)};}
    await wait(4000);
   }
  }
  const keys=new Map<string,boolean>(); for(const x of candidates)keys.set(x.date+"|"+x.slot,true);
  const reconciliations=[];
  for(const k of keys.keys()){const [d,t]=k.split("|");reconciliations.push(await rest(base,key,"rpc/orbit_reconcile_event",{method:"POST",body:JSON.stringify({p_date:d,p_slot:t,p_universe:"PTI_REGULAR"})}));}
  const status=errors===0?"SUCCESS":captures||observations?"PARTIAL":"FAILED";
  await rest(base,key,"orbit_collector_runs?id=eq."+run.id,{method:"PATCH",body:JSON.stringify({finished_at:new Date().toISOString(),status,source_results:{...sourceResults,reconciliations},captured_count:captures,observation_count:observations,error_count:errors,runtime_ms:Date.now()-started})});
  return Response.json({ok:errors===0,run_id:run.id,status,captures,observations,errors,reconciliations});
 }catch(e){
  if(run)try{await rest(base,key,"orbit_collector_runs?id=eq."+run.id,{method:"PATCH",body:JSON.stringify({finished_at:new Date().toISOString(),status:"FAILED",source_results:sourceResults,error_count:errors+1,runtime_ms:Date.now()-started})});}catch{}
  return Response.json({ok:false,error:String(e)},{status:500});
 }
});
