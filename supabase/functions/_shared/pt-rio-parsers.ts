export const months: Record<string,number> = {janeiro:1,fevereiro:2,"março":3,abril:4,maio:5,junho:6,julho:7,agosto:8,setembro:9,outubro:10,novembro:11,dezembro:12};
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
export type Obs={date:string;slot:string;position:number;milhar:string;group:number};
function headingSections(html:string){
 const out:{heading:string;body:string}[]=[];const re=/<h([1-6])\b[^>]*>[\s\S]*?<\/h\1>/gi;const ms=[...html.matchAll(re)];
 for(let i=0;i<ms.length;i++){const m=ms[i];const heading=clean(m[0]);const from=(m.index||0)+m[0].length;const to=i+1<ms.length?(ms[i+1].index||html.length):html.length;out.push({heading,body:html.slice(from,to)});}
 return out;
}
export function parseResult(html:string):Obs[]{
 const out:Obs[]=[];
 for(const section of headingSections(html)){
  const h=/PT-RIO,\s*RJ,\s*(\d{1,2}):(\d{2})/i.exec(section.heading);if(!h)continue;
  const dm=/(\d{2}\/\d{2}\/\d{4})/.exec(section.heading);if(!dm)continue;
  const d=dateISO(dm[1]);if(!d)continue;const drawSlot=slot(h[1]);
  for(const tb of tables(section.body)){
   if(!tb[0].some(x=>/milhar/i.test(x)))continue;
   for(const row of tb.slice(1)){
    const p=/^\s*(\d{1,2})\s*º?/.exec(row[0]||"");if(!p)continue;
    const pos=Number(p[1]);if(pos<1||pos>5)continue;
    const m=/^\s*(\d{1,4})\s*$/.exec(row[1]||"");if(!m)continue;
    const milhar=m[1].padStart(4,"0");if(milhar==="0000")continue;
    out.push({date:d,slot:drawSlot,position:pos,milhar,group:group(milhar)});
   }
  }
 }
 return out;
}
export function parsePix(html:string):Obs[]{
 const out:Obs[]=[];
 for(const section of headingSections(html)){
  if(/\\bFEDERAL\\b/i.test(section.heading))continue;
  const h=/Deu no poste das\s*(\d{1,2})\s*h\b/i.exec(section.heading);if(!h)continue;
  const dm=/(\d{2}\/\d{2}\/\d{4})/.exec(section.heading);if(!dm)continue;
  const d=dateISO(dm[1]);if(!d)continue;const drawSlot=slot(h[1]);
  for(const tb of tables(section.body)){
   if(!tb[0].some(x=>/milhar/i.test(x)))continue;
   for(const row of tb.slice(1)){
    const p=/^\s*(\d{1,2})\s*º?/.exec(row[0]||"");if(!p)continue;
    const pos=Number(p[1]);if(pos<1||pos>5)continue;
    const m=/^\s*(\d{1,4})\s*$/.exec(row[1]||"");if(!m)continue;
    const milhar=m[1].padStart(4,"0");if(milhar==="0000")continue;
    out.push({date:d,slot:drawSlot,position:pos,milhar,group:group(milhar)});
   }
  }
 }
 return out;
}
export function parseOjogo(html:string):Obs[]{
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
