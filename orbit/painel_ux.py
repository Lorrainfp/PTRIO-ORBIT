"""Camada de experiência do painel ORBIT.

Organiza os módulos já existentes em áreas de trabalho coerentes, sem alterar
consultas, cálculos, fontes, bancos ou regras de apuração.
"""
from __future__ import annotations

import re

CSS = r"""
/* ORBIT Workspace UX v1 — sem CDN ou dependências externas. */
.orbit-content > nav[aria-label="Navegação do painel"] { display:none !important; }
.orbit-workspace-nav{position:sticky;top:0;z-index:30;display:flex;gap:6px;overflow-x:auto;
  padding:10px 0;background:var(--bg);border-bottom:1px solid var(--line);scrollbar-width:thin}
.orbit-workspace-nav button{flex:0 0 auto;border:1px solid var(--line);border-radius:9px;
  background:var(--surface);padding:9px 13px;font-size:12px;font-weight:700;white-space:nowrap}
.orbit-workspace-nav button[aria-current="page"]{background:var(--accent);border-color:var(--accent);color:#fff}
.orbit-workspace-tools{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:12px 0}
.orbit-workspace-search{flex:1 1 250px;min-width:180px;display:flex;align-items:center;gap:8px;
  border:1px solid var(--line);background:var(--surface);border-radius:11px;padding:0 11px}
.orbit-workspace-search input{border:0!important;outline:0!important;box-shadow:none!important;
  background:transparent!important;width:100%;min-width:0;padding:11px 2px}
.orbit-workspace-hint{font-size:11px;color:var(--muted)}
.orbit-scope-note{display:flex;gap:9px;align-items:flex-start;padding:10px 12px;margin:8px 0 14px;
  border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:9px;
  background:var(--surface);font-size:12px;color:var(--muted)}
.orbit-workspace-panel{min-width:0}
.orbit-workspace-panel[hidden]{display:none!important}
.orbit-workspace-head{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;
  padding:9px 2px 2px;margin:0 0 5px}
.orbit-workspace-head h2{font-size:19px;margin:0 0 3px;letter-spacing:-.025em}
.orbit-workspace-head p{font-size:12px;color:var(--muted);margin:0}
.orbit-workspace-kicker{font-size:9px;letter-spacing:.12em;font-weight:800;color:var(--accent)}
.orbit-readonly{font-size:10px;color:var(--muted);border:1px solid var(--line);padding:5px 8px;border-radius:99px;white-space:nowrap}
.orbit-workspace-panel section[hidden]{display:none!important}
.orbit-search-status{font-size:11px;color:var(--muted);min-height:17px}
.orbit-content{max-width:none}
.orbit-content>header{max-width:1500px}
@media(max-width:600px){
 .orbit-workspace-nav{top:0;margin:0 -2px;padding:8px 2px}
 .orbit-workspace-head{align-items:flex-start}
 .orbit-readonly{font-size:9px}
 .orbit-workspace-head h2{font-size:17px}
}
@media(prefers-reduced-motion:no-preference){
 .orbit-workspace-panel{animation:orbitFade .16s ease-out}
 @keyframes orbitFade{from{opacity:.75;transform:translateY(3px)}to{opacity:1;transform:none}}
}
@media print{
 .orbit-workspace-nav,.orbit-workspace-tools{display:none!important}
 .orbit-workspace-panel[hidden],.orbit-workspace-panel section[hidden]{display:block!important}
}
"""

SCRIPT = r"""
(function(){
  "use strict";
  function start(){
    const root=document.querySelector(".orbit-content");
    if(!root||root.dataset.orbitWorkspace==="1")return;
    root.dataset.orbitWorkspace="1";

    const groups=[
      {id:"overview",label:"Visão geral",title:"Visão geral",desc:"Estado do sistema e indicadores principais."},
      {id:"results",label:"Resultados",title:"Resultados e palpites",desc:"O que foi observado e o que foi previsto para cada horário."},
      {id:"analysis",label:"Desempenho",title:"Desempenho e hipótese",desc:"Avaliação das estratégias, amostras, incerteza e referência ao acaso."},
      {id:"relations",label:"Relações",title:"Relações entre grupos",desc:"Associações históricas e comparação estritamente pareada entre dois grupos."},
      {id:"predictions",label:"Previsões",title:"Previsões e apuração",desc:"Livro de previsões, resultados vinculados e filtros próprios deste conjunto."},
      {id:"operations",label:"Operação",title:"Operação e integridade",desc:"Cobertura, pendências, fontes, alertas e rastreabilidade."},
      {id:"documents",label:"Documentos",title:"Documentos e estudos complementares",desc:"Relatórios, evidências e análises técnicas de apoio."}
    ];
    const descriptions={
      hoje:"results",h1:"analysis",estrategias:"analysis",rankings:"analysis",
      coocorrencia:"relations",comparador:"relations",
      "previsoes-apuracao":"predictions",calendario:"predictions",propagacao:"predictions",
      operacao:"operations",auditoria:"operations",documentos:"documents"
    };
    const byId=Object.fromEntries(groups.map(g=>[g.id,g]));
    const buckets=Object.fromEntries(groups.map(g=>[g.id,[]]));
    let active="overview";
    const original=Array.from(root.children);
    let current="overview";
    original.forEach(node=>{
      if(node.matches("nav[aria-label='Navegação do painel']"))return;
      if(node.id&&descriptions[node.id])current=descriptions[node.id];
      else if(node.tagName==="FOOTER")current="documents";
      buckets[current].push(node);
    });

    const nav=document.createElement("nav");
    nav.className="orbit-workspace-nav";
    nav.setAttribute("aria-label","Áreas de trabalho do painel");
    nav.setAttribute("role","tablist");
    const panels={};
    groups.forEach(g=>{
      const panel=document.createElement("section");
      panel.className="orbit-workspace-panel";
      panel.dataset.workspace=g.id;
      panel.id="workspace-"+g.id;
      panel.setAttribute("role","tabpanel");
      const head=document.createElement("div");
      head.className="orbit-workspace-head";
      const copy=document.createElement("div");
      copy.innerHTML='<span class="orbit-workspace-kicker">ÁREA DE TRABALHO</span><h2></h2><p></p>';
      copy.querySelector("h2").textContent=g.title;
      copy.querySelector("p").textContent=g.desc;
      const badge=document.createElement("span");
      badge.className="orbit-readonly";
      badge.textContent="Dados preservados · leitura";
      head.append(copy,badge);
      panel.appendChild(head);
      buckets[g.id].forEach(node=>panel.appendChild(node));
      panels[g.id]=panel;
    });

    const tools=document.createElement("div");
    tools.className="orbit-workspace-tools";
    tools.innerHTML='<label class="orbit-workspace-search"><span aria-hidden="true">⌕</span><input type="search" id="orbit-quick-search" placeholder="Localizar análise, grupo, fonte ou indicador…" autocomplete="off" aria-label="Localizar conteúdo no painel"></label><span class="orbit-workspace-hint">Atalho: / para buscar · Esc para limpar</span>';
    const status=document.createElement("div");
    status.className="orbit-search-status";
    status.setAttribute("aria-live","polite");
    const scope=document.createElement("div");
    scope.className="orbit-scope-note";
    scope.innerHTML='<span aria-hidden="true">ⓘ</span><span><b>Leitura correta dos filtros:</b> os controles pertencem a cada análise e operam sobre o universo indicado nela. Não existe um filtro global fictício; confira sempre a amostra, o período e a fonte exibidos no próprio módulo.</span>';

    const frag=document.createDocumentFragment();
    groups.forEach(g=>{
      const button=document.createElement("button");
      button.type="button";
      button.textContent=g.label;
      button.setAttribute("role","tab");
      button.setAttribute("aria-controls","workspace-"+g.id);
      button.addEventListener("click",()=>activate(g.id));
      nav.appendChild(button);
      g.button=button;
    });
    root.replaceChildren(nav,tools,status,scope,...groups.map(g=>panels[g.id]));

    function activate(id){
      active=id;
      groups.forEach(g=>{
        const selected=g.id===id;
        panels[g.id].hidden=!selected;
        g.button.setAttribute("aria-current",selected?"page":"false");
        g.button.setAttribute("aria-selected",selected?"true":"false");
        g.button.tabIndex=selected?0:-1;
      });
      status.textContent="";
    }
    function search(value){
      const q=value.trim().toLocaleLowerCase("pt-BR");
      if(!q){groups.forEach(g=>{panels[g.id].querySelectorAll("section").forEach(s=>s.hidden=false);});activate(active);return;}
      let total=0,first=null;
      groups.forEach(g=>{
        let matches=0;
        panels[g.id].querySelectorAll("section").forEach(s=>{
          const ok=s.textContent.toLocaleLowerCase("pt-BR").includes(q);
          s.hidden=!ok;
          if(ok){matches++;total++;}
        });
        panels[g.id].hidden=matches===0;
        g.button.hidden=matches===0;
        if(matches&&first===null)first=g.id;
      });
      if(first){groups.forEach(g=>{g.button.setAttribute("aria-current",g.id===first?"page":"false");});}
      status.textContent=total+" seção(ões) encontrada(s). Apague a busca para voltar à navegação por áreas.";
    }
    const input=tools.querySelector("input");
    input.addEventListener("input",()=>search(input.value));
    document.addEventListener("keydown",e=>{
      const tag=(e.target&&e.target.tagName||"").toLowerCase();
      if(e.key==="/"&&!e.ctrlKey&&!e.metaKey&&!["input","textarea","select"].includes(tag)){
        e.preventDefault();input.focus();
      }
      if(e.key==="Escape"&&document.activeElement===input){input.value="";search("");input.blur();}
    });
    activate("overview");
  }
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",start,{once:true});
  else start();
})();
"""

def enhance(document: str) -> str:
    """Aplica navegação por áreas e busca local ao HTML do painel institucional."""
    if not isinstance(document, str) or "<html" not in document.lower():
        raise ValueError("documento HTML inválido")
    if 'data-orbit-workspace="1"' in document or "ORBIT Workspace UX v1" in document:
        return document
    if "</head>" not in document.lower() or "</body>" not in document.lower():
        raise ValueError("documento HTML sem head/body completos")
    head = re.search(r"</head\s*>", document, flags=re.I)
    body = re.search(r"</body\s*>", document, flags=re.I)
    if not head or not body:
        raise ValueError("estrutura HTML incompleta")
    document = document[:head.start()] + "<style>" + CSS + "</style>" + document[head.start():]
    body = re.search(r"</body\s*>", document, flags=re.I)
    return document[:body.start()] + "<script>" + SCRIPT + "</script>" + document[body.start():]
