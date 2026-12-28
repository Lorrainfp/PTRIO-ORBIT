// PT-RIO collector. The function is invoked by Supabase Cron; a private token is required.
const VERSION = "orbit_collector_v1";
const UA = "PT-RIO-ORBIT/1.0 (research collector; contact: repository owner)";
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
const months: Record<string,number> = {janeiro:1,fevereiro:2,"março":3,abril:4,maio:5,junho:6,julho:7,agosto:8,setembro:9,outubro:10,novembro:11,dezembro:12};
function clean(s:string){return s.replace(/<script\b[\s\S]*?<\/script>/gi," ").replace(/<style\b[\s\S]*?<\/style>/gi," ").replace(/<[^>]+>/g," ").replace(/&nbsp;|&#160;/gi," ").replace(/&amp;/gi,"&").replace(/&quot;/gi,'"').replace(/&#39;|&apos;/gi,"'").replace(/&lt;/gi,"<").replace(/&gt;/gi,">").replace(/\s+/g," ").trim();}
function tables(html:string){
 const out:string[][][]=[];
 for(const tb of html.match(/<table\b[\s\S]*?<\/table>/gi)||[]){
  const rows:string[][]=[];
  for(const tr of tb.match(/<tr\b[\s\S]*?<\/tr>/gi)||[]){
   const cells=(tr.match(/<(?:td|th)\b[\s\S]*?<\/(?:td|th)>/gi)||[]).map(clean);
   if(cells.length) rows.push(cells);
  }
  if(rows.length) out.push(rows);
 }
 return out;
}
function dateISO(s:string){const m=s.match(/(\d{2})\/(\d{2})\/(\d{4})/);return m?m[3]+"-"+m[2]+"-"+m[1]:null;}
function slot(h:string){return String(Number(h)).padStart(2,"0")+":00";}
function group(m:string){const d=Number(m.slice(-2));return d===0?25:Math.floor((d-1)/4)+1;}
type Obs={date:string;slot:string;position:number;milhar:string;group:number};
function headingSections(html:string){
 const out:{heading:string;body:string}[]=[];const re=/<h([1-6])\\b[^>]*>[\\s\\S]*?<\\/h\\1>/gi;const ms=[...html.matchAll(re)];
 for(let i=0;i<ms.length;i++){const m=ms[i];const heading=clean(m[0]);const from=(m.index||0)+m[0].length;const to=i+1<ms.length?(ms[i+1].index||html.length):html.length;out.push({heading,body:html.slice(from,to)});}
 return out;
}
function parseResult(html:string):Obs[]{
 const out:Obs[]=[];
 for(const section of headingSections(html)){
  const h=/PT-RIO,\\s*RJ,\\s*(\\d{1,2}):(\\d{2})/i.exec(section.heading);if(!h)continue;
  const dm=/(\\d{2}\\/\\d{2}\\/\\d{4})/.exec(section.heading);if(!dm)continue;
  const d=dateISO(dm[1]);if(!d)continue;const drawSlot=slot(h[1]);
  for(const tb of tables(section.body)){
   if(!tb[0].some(x=>/milhar/i.test(x)))continue;
   for(const row of tb.slice(1)){
    const p=/^\\s*(\\d{1,2})\\s*º?/.exec(row[0]||"");if(!p)continue;
    const pos=Number(p[1]);if(pos<1||pos>5)continue;
    const m=/^\\s*(\\d{1,4})\\s*$/.exec(row[1]||"");if(!m)continue;
    const milhar=m[1].padStart(4,"0");if(milhar==="0000")continue;
    out.push({date:d,slot:drawSlot,position:pos,milhar,group:group(milhar)});
   }
  }
 }
 return out;
}
function parsePix(html:string):Obs[]{
 const out:Obs[]=[];
 for(const section of headingSections(html)){
  const h=/Deu no poste das\\s*(\\d{1,2})\\s*h\\b/i.exec(section.heading);if(!h)continue;
  const dm=/(\\d{2}\\/\\d{2}\\/\\d{4})/.exec(section.heading);if(!dm)continue;
  const d=dateISO(dm[1]);if(!d)continue;const drawSlot=slot(h[1]);
  for(const tb of tables(section.body)){
   if(!tb[0].some(x=>/milhar/i.test(x)))continue;
   for(const row of tb.slice(1)){
    const p=/^\\s*(\\d{1,2})\\s*º?/.exec(row[0]||"");if(!p)continue;
    const pos=Number(p[1]);if(pos<1||pos>5)continue;
    const m=/^\\s*(\\d{1,4})\\s*$/.exec(row[1]||"");if(!m)continue;
    const milhar=m[1].padStart(4,"0");if(milhar==="0000")continue;
    out.push({date:d,slot:drawSlot,position:pos,milhar,group:group(milhar)});
   }
  }
 }
 return out;
}
function parseOjogo(html:string):Obs[]{
 const out:Obs[]=[];
 for(const tb of html.match(/<table\b[\s\S]*?<\/table>/gi)||[]){
  const cap=/<caption\b[^>]*>([\s\S]*?)<\/caption>/i.exec(tb); if(!cap)continue;
  const cm=/(\d{1,2})\s+de\s+([a-zçã]+)\s+de\s+(\d{4})/i.exec(clean(cap[1])); if(!cm)continue;
  const month=months[cm[2].toLowerCase()]; if(!month)continue;
  const date=cm[3]+"-"+String(month).padStart(2,"0")+"-"+cm[1].padStart(2,"0");
  const rows=tables(tb)[0]||[]; if(!rows.length)continue;
  const heads=rows[0]; const cols:{idx:number;slot:string}[]=[];
  heads.forEach((v,i)=>{const k=v.trim().toUpperCase(); const map:Record<string,string>={PPT:"09:00",PTM:"11:00",PT:"14:00",PTV:"16:00",PTN:(new Date(date+"T12:00:00-03:00").getDay()===6?"19:00":"18:00"),COR:"21:00",CORUJA:"21:00"}; if(map[k])cols.push({idx:i,slot:map[k]});});
  for(const row of rows.slice(1)){
   const pm=/^\s*(\d{1,2})\s*º?/.exec(row[0]||""); if(!pm)continue; const pos=Number(pm[1]); if(pos<1||pos>5)continue;
   for(const col of cols){const m=/^\s*(\d{4})\s*-\s*(\d{1,2})\s*$/.exec(row[col.idx]||""); if(!m||m[1]==="0000")continue;
    const milhar=m[1],g=group(milhar); if(Number(m[2])!==g)continue;
    out.push({date,slot:col.slot,position:pos,milhar,group:g});
   }
  }
 }
 return out;
}
async function allowedByRobots(base:string,path:string){
 try{
  const r=await fetch(base+"/robots.txt",{headers:{"user-agent":UA}});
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
 const r=await fetch(base+"/rest/v1/"+path,{...init,headers});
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
   const dates=[new Date(today),new Date(today.getTime()-86400000)];
   for(const d of dates){
    const br=String(d.getDate()).padStart(2,"0")+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+d.getFullYear();
    const path=src.code==="OJOGODOBICHO"?"/deu_no_poste.htm":src.code==="RESULTADO_FACIL"?"/resultados-pt-rio-do-dia-"+iso(d):"/resultados/deu-no-poste/"+br;
    const url=src.base_url+path;
    if(!await allowedByRobots(src.base_url,path)){sourceResults[src.code+"_"+iso(d)]={status:"ROBOTS_BLOCKED"};continue;}
    try{
     const response=await fetch(url,{headers:{"user-agent":UA,"accept":"text/html"},redirect:"follow"});
     const html=await response.text();
     if(html.length>5*1024*1024)throw new Error("Resposta acima de 5 MB");
     const digest=await sha(html);
     let parsed:Obs[]=src.code==="OJOGODOBICHO"?parseOjogo(html):src.code==="RESULTADO_FACIL"?parseResult(html):parsePix(html);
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
     sourceResults[src.code+"_"+iso(d)]={http:response.status,parsed:parsed.length,sha256:digest};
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
