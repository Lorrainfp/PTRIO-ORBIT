#!/usr/bin/env python3
"""Inventário de componentes e simulação lógica de falhas. Somente leitura."""
import hashlib, html, json, subprocess, sys
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

COMPONENTS = [
 {"id":"fontes","label":"Fontes e arquivos brutos","layer":"Origem","paths":["data/raw_in"],"role":"Evidência original; preservar captura, origem, instante e hash."},
 {"id":"coletor","label":"Coletor","layer":"Aquisição","paths":["runtime/ptrio_coletor.py"],"role":"Busca e arquiva páginas originais."},
 {"id":"parser","label":"Parsers","layer":"Interpretação","paths":["runtime/ptrio_parsers.py"],"role":"Interpreta conteúdo sem converter ausência de extração em resultado."},
 {"id":"ingestao","label":"Ciclo de ingestão","layer":"Integração","paths":["runtime/ptrio_ciclo.py","runtime/ptrio_data.py"],"role":"Importa, valida, reconcilia e registra proveniência."},
 {"id":"database","label":"Database / Dataset — Bíblia","layer":"Histórico oficial","paths":["data/store/data.db","data/lab/lab.db"],"role":"Fonte histórica e laboratório; consultas do painel em somente leitura."},
 {"id":"calendario","label":"Calendário e cobertura histórica","layer":"Regras temporais","paths":["orbit/calendario.py","orbit/calendario_historico.py","orbit/painel_calendario.py"],"role":"Grade por evidência e vigência; feriado não cancela sorteio automaticamente."},
 {"id":"motor","label":"Motor analítico","layer":"Cálculo","paths":["runtime/ptrio_lab.py","runtime/ptrio_lab_x5.py"],"role":"Estudos e previsões sobre snapshot e corte temporal permitidos."},
 {"id":"replay","label":"Replay cego e auditor","layer":"Validação","paths":["orbit/replay_cego.py","orbit/replay_auditor.py"],"role":"Congela previsões antes da revelação e audita prefixo, cutoff, hashes e pontuação."},
 {"id":"painel","label":"Painel institucional único","layer":"Apresentação","paths":["orbit/dashboard.py","orbit/painel_inst.py"],"role":"Apresenta resultados derivados sem criar outra fonte de verdade."},
 {"id":"documentos","label":"PDF, pacote e manifesto","layer":"Documentação","paths":["orbit/artefatos_documentos.py","orbit/pdf_sistema.py"],"role":"Gera e valida PDF, ZIP, gráficos, exports e hashes."},
 {"id":"automacao","label":"GitHub Actions","layer":"Orquestração","paths":["orbit/orbit.sh",".github/workflows/orbit.yml"],"role":"Agenda coleta, ingestão, motor, painel e artefatos."},
 {"id":"termux","label":"Termux / Android","layer":"Operação local","paths":["orbit/menu.sh"],"role":"Entrada local para diagnóstico e abertura do painel."},
 {"id":"publicacao","label":"Hospedagem pública fixa","layer":"Distribuição","paths":[],"role":"Destino estável para HTML sanitizado; nunca banco bruto ou segredos."}
]
EDGES = [
 ("fontes","coletor","required"),("coletor","parser","required"),("parser","ingestao","required"),
 ("ingestao","database","required"),("database","calendario","required"),("database","motor","required"),
 ("database","replay","optional"),("motor","painel","required"),("calendario","painel","required"),
 ("replay","painel","optional"),("painel","documentos","required"),("documentos","publicacao","required"),
 ("automacao","coletor","required"),("automacao","painel","required"),("termux","painel","optional")
]
SCENARIOS = [
 ("coletor","Coletor indisponível","Novas coletas param; o último dataset/painel pode continuar disponível, porém envelhece."),
 ("parser","Parser falha ou muda formato","Interromper lote ou colocar em quarentena; não promover linha não interpretada."),
 ("database","Dataset indisponível/íntegro=false","Bloquear cálculos novos; preservar última publicação válida."),
 ("motor","Motor analítico falha","Não marcar painel novo como atualizado; preservar banco."),
 ("replay","Replay falha","Degradar homologação histórica, sem derrubar painel operacional."),
 ("painel","Geração do painel falha","Não substituir última versão válida; execução deve falhar."),
 ("documentos","PDF/manifesto falha","Marcar pacote como parcial; não declarar sucesso integral."),
 ("publicacao","Publicação falha","URL pode ficar antiga/indisponível; preservar último deploy válido.")
]
def sha(path):
 h=hashlib.sha256()
 with open(path,"rb") as f:
  for b in iter(lambda:f.read(1048576),b""): h.update(b)
 return h.hexdigest()
def audit(root):
 root=Path(root).resolve(); nodes=[]
 for item in COMPONENTS:
  found=[]; missing=[]; evidence=[]
  for rel in item["paths"]:
   p=root/rel
   if p.exists():
    found.append(rel)
    if p.is_file() and not rel.startswith("data/"):
     evidence.append({"path":rel,"sha256":sha(p),"bytes":p.stat().st_size})
   else: missing.append(rel)
  if item["id"]=="publicacao":
   wfs=list((root/".github/workflows").glob("*.yml"))+list((root/".github/workflows").glob("*.yaml"))
   configured=any(any(k in p.read_text(encoding="utf-8",errors="ignore").lower() for k in ("deploy-pages","upload-pages-artifact","gh-pages")) for p in wfs)
   state="configurado_no_codigo" if configured else "nao_configurado_no_codigo"
   found=[str(p.relative_to(root)) for p in wfs]; missing=[] if configured else ["workflow de deploy Pages não localizado"]
  elif not item["paths"]: state="nao_verificavel"
  elif not missing: state="presente"
  elif found: state="parcial"
  else: state="ausente"
  nodes.append({**item,"state":state,"found":found,"missing":missing,"file_evidence":evidence})
 p=subprocess.run(["git","rev-parse","HEAD"],cwd=root,text=True,capture_output=True)
 return {"project":"PT-RIO ORBIT","generated_at":datetime.now(timezone.utc).isoformat(),"git_commit":p.stdout.strip() if p.returncode==0 else "sem-git","audit_mode":"static_read_only","nodes":nodes,"edges":[{"from":a,"to":b,"kind":k} for a,b,k in EDGES],"scenarios":[{"id":a,"title":b,"expected":c} for a,b,c in SCENARIOS],"limits":["Inventário estático e contratos declarados; não substitui tracing dinâmico.","Simulação lógica/sintética; não executa coleta, modifica SQLite, acessa Android nem publica na internet.","Pages/URL/HTTP precisam de verificação externa após configuração.","Hashes somente de código; bancos e raws não são copiados nem expostos."]}
def simulate_fault(component_id):
 known={x["id"] for x in COMPONENTS}
 if component_id not in known: raise ValueError("componente desconhecido: "+str(component_id))
 sev={component_id:3}; q=deque([component_id])
 while q:
  source=q.popleft()
  for a,b,k in EDGES:
   if a!=source: continue
   v=min(sev[source],2 if k=="required" else 1)
   if v>sev.get(b,0): sev[b]=v; q.append(b)
 labels={x["id"]:x["label"] for x in COMPONENTS}; order={x["id"]:i for i,x in enumerate(COMPONENTS)}
 return sorted([{"id":i,"label":labels[i],"impact":"falha_injetada" if v==3 else "bloqueado" if v==2 else "degradado"} for i,v in sev.items()],key=lambda x:order[x["id"]])
def render(root):
 d=audit(root); payload=json.dumps({"edges":[{"from":a,"to":b,"kind":k} for a,b,k in EDGES]},ensure_ascii=False).replace("</","<\\/")
 cards=[]
 for n in d["nodes"]:
  paths=", ".join(n["paths"]) if n["paths"] else "configuração externa"
  missing=(" · falta: "+", ".join(n["missing"])) if n["missing"] else ""
  cards.append('<article class="eng-node" data-node="'+html.escape(n["id"])+'"><small>'+html.escape(n["layer"])+' · '+html.escape(n["state"].replace("_"," "))+'</small><h3>'+html.escape(n["label"])+'</h3><p>'+html.escape(n["role"])+'</p><code>'+html.escape(paths+missing)+'</code></article>')
 rows="".join('<tr><td>'+html.escape(a)+'</td><td>→</td><td>'+html.escape(b)+'</td><td>'+k+'</td></tr>' for a,b,k in EDGES)
 opts="".join('<option value="'+a+'">'+html.escape(b)+'</option>' for a,b,c in SCENARIOS)
 limits="".join("<li>"+html.escape(x)+"</li>" for x in d["limits"])
 return ('<section id="engenharia-rastreabilidade"><h2>Engenharia e rastreabilidade · vista explodida</h2><p class="n">Inventário estático, contratos de conexão e propagação lógica. Presença de arquivo não significa homologação.</p><div class="eng-grid">'+"".join(cards)+'</div><h3>Simulador de falhas</h3><label for="eng-fault">Peça que falha:</label> <select id="eng-fault">'+opts+'</select> <button id="eng-run" type="button">Simular propagação</button><div id="eng-result" class="eng-result" aria-live="polite">Escolha uma peça e execute a simulação.</div><details><summary>Conexões e contratos</summary><table><thead><tr><th>Origem</th><th></th><th>Consumidor</th><th>Tipo</th></tr></thead><tbody>'+rows+'</tbody></table></details><details><summary>Limites e ressalvas</summary><ul>'+limits+'</ul></details><style>#engenharia-rastreabilidade{margin:24px 0;padding:16px;border:1px solid var(--line);border-radius:14px;background:var(--surface)}#engenharia-rastreabilidade h3{font-size:14px}.eng-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:9px;margin:12px 0}.eng-node{border:1px solid var(--line);border-radius:10px;padding:11px;background:var(--surface-2)}.eng-node small{color:var(--muted)}.eng-node h3{margin:7px 0}.eng-node p{font-size:12px;color:var(--muted)}.eng-node code{font-size:10px;overflow-wrap:anywhere}.eng-result{margin:10px 0;padding:12px;border:1px solid var(--line);border-radius:10px}</style><script>(function(){const D=__DATA__,s=document.getElementById("eng-fault"),o=document.getElementById("eng-result"),b=document.getElementById("eng-run");if(!s||!o||!b)return;b.addEventListener("click",()=>{const v={},q=[s.value];v[s.value]=3;while(q.length){const a=q.shift();for(const e of D.edges){if(e.from!==a)continue;const z=Math.min(v[a],e.kind==="required"?2:1);if(z>(v[e.to]||0)){v[e.to]=z;q.push(e.to)}}}const names={};document.querySelectorAll(".eng-node").forEach(n=>names[n.dataset.node]=n.querySelector("h3").textContent);o.textContent=Object.keys(v).map(k=>names[k]+" — "+(v[k]===3?"falha injetada":v[k]===2?"bloqueado":"degradado")).join(" | ")})})();</script>'.replace("__DATA__",payload)+'</section>')
def export_json(root,out):
 p=Path(out); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(audit(root),ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); return p
if __name__=="__main__":
 root=Path(sys.argv[1] if len(sys.argv)>1 else "."); out=Path(sys.argv[2]) if len(sys.argv)>2 else root/"site"/"engenharia.json"; export_json(root,out)
 print(json.dumps({"json":str(out),"components":len(COMPONENTS),"edges":len(EDGES),"simulation_cases":len(SCENARIOS)},ensure_ascii=False))
