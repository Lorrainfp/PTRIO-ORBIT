import { parseOjogo, parseResult, parsePix } from "./pt-rio-parsers.ts";
const UA="PT-RIO-ORBIT/1.0 (parser validation)";
async function page(url:string){const r=await fetch(url,{headers:{"user-agent":UA,"accept":"text/html"}});if(!r.ok)throw new Error(url+" HTTP "+r.status);return await r.text();}
function verify(name:string,rows:any[],expectedDate?:string){
 if(rows.length<5)throw new Error(name+": menos de cinco posições interpretadas: "+rows.length);
 if(rows.some(x=>x.position<1||x.position>5))throw new Error(name+": incluiu posição derivada 6/7");
 if(rows.some(x=>x.group<1||x.group>25))throw new Error(name+": grupo fora de 1-25");
 if(expectedDate&&rows.some(x=>x.date!==expectedDate))throw new Error(name+": data divergente");
}
function fixtureTable(seed:number){let rows="<tr><th>Prêmio</th><th>Milhar</th><th>Grupo</th></tr>";for(let p=1;p<=7;p++){const n=String((seed+p)*37%10000).padStart(4,"0");const last=Number(n.slice(-2));const g=last===0?25:Math.floor((last-1)/4)+1;rows+="<tr><td>"+p+"º</td><td>"+n+"</td><td>"+g+"</td></tr>";}return "<table>"+rows+"</table>";}
Deno.test("Resultado Fácil separa horários e importa somente G1-G5",()=>{
 const headings=["09:20, PPT","11:20, PTM","14:20, PT","16:00, PTV","18:20, PTN","21:20, CORUJA"];
 const html=headings.map((h,i)=>"<h2>PT-RIO, RJ, "+h+" - Resultado do dia 07/12/2026</h2>"+fixtureTable(i+1)).join("");
 const rows=parseResult(html);verify("Resultado Fácil fixture",rows,"2026-12-07");
 if(new Set(rows.map(x=>x.slot)).size!==6)throw new Error("Não separou os seis horários");
 if(rows.length!==30)throw new Error("Deveria importar 30 posições G1-G5, recebeu "+rows.length);
});
Deno.test("Resultado Fácil live: registra bloqueio 403 sem mascarar parser",async()=>{
 const r=await fetch("https://www.resultadofacil.com.br/resultados-pt-rio-do-dia-2026-12-07",{headers:{"user-agent":UA,"accept":"text/html"}});
 if(r.status===403){console.warn("Resultado Fácil bloqueou o runner GitHub (403); coleta ficará marcada como parcial se ocorrer no worker.");return;}
 if(!r.ok)throw new Error("Resultado Fácil HTTP "+r.status);
 const rows=parseResult(await r.text());verify("Resultado Fácil live",rows,"2026-12-07");
 if(new Set(rows.map(x=>x.slot)).size<4)throw new Error("Resultado Fácil não separou horários");
});
Deno.test("PixNoBicho exclui explicitamente o Federal",()=>{
 const html="<h2>Deu no poste das 19h - Federal 07/12/2026</h2>"+fixtureTable(9);
 const rows=parsePix(html);if(rows.length!==0)throw new Error("Federal entrou no universo PTI regular");
});
Deno.test("PixNoBicho separa cada horário e lê somente G1-G5",async()=>{
 const rows=parsePix(await page("https://www.pixnobicho.com/resultados/deu-no-poste/07-12-2026"));
 verify("PixNoBicho",rows,"2026-12-07");
 if(new Set(rows.map(x=>x.slot)).size<4)throw new Error("PixNoBicho não separou os horários por seção");
});
Deno.test("O Jogo do Bicho interpreta a tabela do dia sem Federal",async()=>{
 const rows=parseOjogo(await page("https://www.ojogodobicho.com/deu_no_poste.htm"));
 verify("O Jogo do Bicho",rows);
});
