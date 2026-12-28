import { parseOjogo, parseResult, parsePix } from "./pt-rio-parsers.ts";
const UA="PT-RIO-ORBIT/1.0 (parser validation)";
async function page(url:string){const r=await fetch(url,{headers:{"user-agent":UA,"accept":"text/html"}});if(!r.ok)throw new Error(url+" HTTP "+r.status);return await r.text();}
function verify(name:string,rows:any[],expectedDate?:string){
 if(rows.length<5)throw new Error(name+": menos de cinco posições interpretadas: "+rows.length);
 if(rows.some(x=>x.position<1||x.position>5))throw new Error(name+": incluiu posição derivada 6/7");
 if(rows.some(x=>x.group<1||x.group>25))throw new Error(name+": grupo fora de 1-25");
 if(expectedDate&&rows.some(x=>x.date!==expectedDate))throw new Error(name+": data divergente");
}
Deno.test("Resultado Fácil separa cada horário e lê somente G1-G5",async()=>{
 const rows=parseResult(await page("https://www.resultadofacil.com.br/resultados-pt-rio-do-dia-2026-12-07"));
 verify("Resultado Fácil",rows,"2026-12-07");
 if(new Set(rows.map(x=>x.slot)).size<4)throw new Error("Resultado Fácil não separou os horários por tabela");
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
