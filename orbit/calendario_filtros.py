"""Pagina de filtros por horario, dia da semana e semana do mes. Autocontida; so leitura."""
import json, os, sqlite3, sys
raiz = sys.argv[1] if len(sys.argv) > 1 else "."
saida = sys.argv[2] if len(sys.argv) > 2 else os.path.join(raiz, "site", "calendario.html")
con = sqlite3.connect(f"file:{os.path.join(raiz, 'data/lab/lab.db')}?mode=ro", uri=True)
rows = []
for d, s, pr, tg, md, picks, hit in con.execute("""SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.mode,p.picks,o.hit
        FROM preds p JOIN outcomes o ON o.pred_id=p.id ORDER BY p.draw_date,p.draw_slot"""):
    k = len(json.loads(picks))
    rows.append([d, s, f"{pr} {tg}", md, hit, round(k / 25 if tg == "G1" else 1 - (1 - k / 25) ** 5, 6)])
PAGE = r'''<!doctype html><html lang=pt-BR><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>PT-RIO | Filtros por calendario</title><style>
body{margin:0;background:#f2f4f7;color:#101828;font:14px/1.45 system-ui,sans-serif}main{max-width:900px;margin:auto;padding:12px}
h1{font-size:19px;margin:6px 0}section{background:#fff;border:1px solid #e4e7ec;border-radius:10px;padding:12px;margin-top:10px;overflow-x:auto}
label{display:block;font-size:12px;color:#475467;margin-bottom:8px}select{width:100%;padding:7px;border:1px solid #d0d5dd;border-radius:8px;font-size:14px;background:#fff}
.g{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px}.k b{display:block;font-size:22px}.k span,.n{color:#667085;font-size:12px}
table{border-collapse:collapse;width:100%;white-space:nowrap}th{text-align:left;font-size:11px;text-transform:uppercase;color:#667085}td,th{padding:4px 8px;border-bottom:1px solid #eef0f3}
.ok{color:#067647;font-weight:600}.no{color:#b42318}.av{background:#fffaeb;border:1px solid #fedf89;border-radius:8px;padding:8px;margin-top:8px}</style></head><body><main>
<h1>PT-RIO | Filtros por calendario</h1><p class=n>Gerado __GERADO__. TESTE / NAO HOMOLOGADO. Uso em pesquisa; nao e recomendacao de aposta.</p>
<section><div class=g>
<label>Estrategia (uma por vez)<select id=e></select></label><label>Modo<select id=m><option value="">Ao vivo + backtest</option><option>LIVE</option><option>BACKTEST</option></select></label>
<label>Horario<select id=s></select></label><label>Dia da semana<select id=w></select></label>
<label>Semana do mes<select id=o></select></label><label>Dia do mes<select id=l></select></label></div></section>
<section><div class=g id=kp></div><div class=av id=av></div></section>
<section><b>Melhores cortes (dia da semana x horario)</b><p class=n id=rk0></p><div id=rk></div></section>
<section><b>Sorteios que entram no filtro</b><div id=ls></div></section></main><script>
const R=__DATA__;
const SEM=["domingo","segunda","terca","quarta","quinta","sexta","sabado"];
const LF=[0];for(let i=1;i<=5000;i++)LF[i]=LF[i-1]+Math.log(i);
function sf(x,n,p){if(x<=0)return 1;let a=[];for(let k=x;k<=n;k++)a.push(LF[n]-LF[k]-LF[n-k]+k*Math.log(p)+(n-k)*Math.log(1-p));const mx=Math.max(...a);return Math.min(1,Math.exp(mx)*a.reduce((s,v)=>s+Math.exp(v-mx),0));}
function wilson(h,n){const z=1.96,p=h/n,d=1+z*z/n,c=p+z*z/(2*n),a=z*Math.sqrt(p*(1-p)/n+z*z/(4*n*n));return[(c-a)/d,(c+a)/d];}
function info(d){const dt=new Date(d+"T12:00:00Z"),dia=+d.slice(8),y=+d.slice(0,4),mo=+d.slice(5,7),dim=new Date(Date.UTC(y,mo,0)).getUTCDate();return{w:dt.getUTCDay(),o:Math.floor((dia-1)/7)+1,u:dia+7>dim,l:dia};}
const X=R.map(r=>({d:r[0],s:r[1],e:r[2],m:r[3],h:r[4],p:r[5],...info(r[0])}));
function filtrar(f){return X.filter(x=>x.e===f.e&&(!f.m||x.m===f.m)&&(!f.s||x.s===f.s)&&(f.w===""||x.w==f.w)&&(!f.o||(f.o==="u"?x.u:x.o==f.o))&&(!f.l||x.l==f.l));}
function resumo(L){const n=L.length,h=L.reduce((a,x)=>a+x.h,0),p=n?L[0].p:0;return{n,h,p,taxa:n?h/n:0,esp:n*p,pv:n?sf(h,n,p):1,ic:n?wilson(h,n):[0,0]};}
function ranking(f,minN){const c={};X.filter(x=>x.e===f.e&&(!f.m||x.m===f.m)).forEach(x=>{const k=x.w+"|"+x.s;(c[k]=c[k]||[]).push(x);});
const cel=Object.entries(c).filter(([k,v])=>v.length>=minN).map(([k,v])=>({w:+k.split("|")[0],s:k.split("|")[1],...resumo(v)}));
const M=cel.length;cel.forEach(c=>c.pa=Math.min(1,c.pv*M));cel.sort((a,b)=>a.pv-b.pv);return{cel,M,esperado:0.05*M,abaixo:cel.filter(c=>c.pv<0.05).length};}
if(typeof document!=="undefined"){
const $=i=>document.getElementById(i),opt=(a,t)=>a.map(([v,tx])=>`<option value="${v}">${tx}</option>`).join("");
const ests=[...new Set(R.map(r=>r[2]))].sort();$("e").innerHTML=opt(ests.map(e=>[e,e]));$("e").value=ests.includes("gap_v1 G1")?"gap_v1 G1":ests[0];
$("s").innerHTML=opt([["","Todos"],...[...new Set(R.map(r=>r[1]))].sort().map(s=>[s,s])]);
$("w").innerHTML=opt([["","Todos"],...[1,2,3,4,5,6,0].map(i=>[i,SEM[i]])]);
$("o").innerHTML=opt([["","Todas"],["1","1a"],["2","2a"],["3","3a"],["4","4a"],["5","5a"],["u","ultima"]]);
$("l").innerHTML=opt([["","Todos"],...Array.from({length:31},(_,i)=>[i+1,i+1])]);
const pc=v=>(100*v).toFixed(1)+"%";
function desenhar(){const f={e:$("e").value,m:$("m").value,s:$("s").value,w:$("w").value,o:$("o").value,l:$("l").value};
const L=filtrar(f),r=resumo(L);
$("kp").innerHTML=[["Sorteios (n)",r.n,"no filtro"],["Acertos",r.h,"esperado "+r.esp.toFixed(1)],["Taxa",r.n?pc(r.taxa):"-","acaso "+pc(r.p)],["IC 95%",r.n?pc(r.ic[0])+" a "+pc(r.ic[1]):"-",""],["p (acaso)",r.n?r.pv.toFixed(3):"-","um lado"]].map(a=>`<div class=k><span>${a[0]}</span><b>${a[1]}</b><span>${a[2]}</span></div>`).join("");
const mde=r.n?(2.487*Math.sqrt(r.p*(1-r.p)/r.n)*100).toFixed(1):"-";
$("av").innerHTML=r.n<30?`<b>Amostra pequena (n=${r.n}).</b> Com este n so se detecta diferenca de uns ${mde} pontos percentuais; abaixo disso qualquer resultado e ruido.`:`Efeito detectavel com este n: ~${mde} p.p. Este filtro foi escolhido depois de ver os dados: confirme em dados novos.`;
const k=ranking(f,8);
$("rk0").textContent=`${k.M} cortes com n>=8. Por puro acaso, ~${k.esperado.toFixed(1)} teriam p<0,05; observados: ${k.abaixo}. p ajustado = p x ${k.M}.`;
$("rk").innerHTML="<table><tr><th>Dia</th><th>Hora</th><th>n</th><th>Acertos</th><th>Taxa</th><th>p</th><th>p aj.</th></tr>"+k.cel.slice(0,15).map(c=>`<tr><td>${SEM[c.w]}</td><td>${c.s}</td><td>${c.n}</td><td>${c.h}</td><td>${pc(c.taxa)}</td><td>${c.pv.toFixed(3)}</td><td class=${c.pa<0.05?"ok":""}>${c.pa.toFixed(3)}</td></tr>`).join("")+"</table>";
$("ls").innerHTML="<table><tr><th>Data</th><th>Hora</th><th>Dia</th><th>Modo</th><th>Resultado</th></tr>"+L.slice(-40).reverse().map(x=>`<tr><td>${x.d.slice(8)}/${x.d.slice(5,7)}</td><td>${x.s}</td><td>${SEM[x.w]}</td><td>${x.m}</td><td class=${x.h?"ok":"no"}>${x.h?"acertou":"errou"}</td></tr>`).join("")+"</table>"+(L.length>40?`<p class=n>Mostrando os 40 mais recentes de ${L.length}.</p>`:"");}
["e","m","s","w","o","l"].forEach(i=>$(i).addEventListener("change",desenhar));desenhar();}
</script></body></html>'''
html = PAGE.replace("__DATA__", json.dumps(rows, separators=(",", ":"))).replace("__GERADO__", __import__("time").strftime("%d/%m/%Y %H:%M"))
os.makedirs(os.path.dirname(saida) or ".", exist_ok=True)
open(saida, "w", encoding="utf-8").write(html)
print(f"calendario: {saida} ({len(html) // 1024} KB, {len(rows)} palpites avaliados)")
