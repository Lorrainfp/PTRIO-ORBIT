"""Camada de experiência do painel ORBIT.

Uma única navegação principal, busca contextual e impressão em ordem de leitura.
Não altera consultas, cálculos, fontes, bancos ou regras de apuração.
"""
from __future__ import annotations

import re

CSS = r"""
/* ORBIT Workspace UX v2 — navegação única, sem dependências externas. */
main.orbit-layout, main.orbit-layout.orbit-layout-single {
  display:block!important;grid-template-columns:minmax(0,1fr)!important;
  width:100%;max-width:none;min-height:100vh;margin:0;padding:0
}
.orbit-sidebar{display:none!important}
.orbit-content{width:100%;max-width:1560px;min-width:0;margin:0 auto;
  padding:18px clamp(12px,2.2vw,34px) 48px}
.orbit-content>header{max-width:none;margin-bottom:12px}
.orbit-workspace-nav{position:sticky;top:0;z-index:30;display:flex;gap:6px;
  overflow-x:auto;padding:9px 0;background:var(--bg);
  border-bottom:1px solid var(--line);scrollbar-width:thin}
.orbit-workspace-nav button{flex:0 0 auto;border:1px solid var(--line);
  border-radius:9px;background:var(--surface);padding:9px 13px;
  font-size:12px;font-weight:700;white-space:nowrap}
.orbit-workspace-nav button[aria-selected="true"]{
  background:var(--accent);border-color:var(--accent);color:#fff}
.orbit-workspace-tools{display:flex;align-items:center;gap:9px;
  flex-wrap:wrap;margin:10px 0 6px}
.orbit-workspace-search{flex:1 1 300px;min-width:190px;display:flex;
  align-items:center;gap:8px;border:1px solid var(--line);
  background:var(--surface);border-radius:10px;padding:0 11px}
.orbit-workspace-search input{border:0!important;outline:0!important;
  box-shadow:none!important;background:transparent!important;
  width:100%;min-width:0;padding:10px 2px}
.orbit-workspace-hint,.orbit-search-status{font-size:11px;color:var(--muted)}
.orbit-search-status{min-height:15px;margin:0 0 7px}
.orbit-scope-note{padding:7px 10px;margin:5px 0 12px;border-left:2px solid var(--line);
  color:var(--muted);font-size:11px;line-height:1.4}
.orbit-workspace-panel{min-width:0}
.orbit-workspace-panel[hidden]{display:none!important}
.orbit-workspace-head{display:flex;align-items:flex-start;justify-content:space-between;
  gap:12px;padding:7px 2px 1px;margin:0 0 5px}
.orbit-workspace-head h2{font-size:19px;margin:0 0 3px;letter-spacing:-.025em}
.orbit-workspace-head p{font-size:12px;color:var(--muted);margin:0}
.orbit-workspace-kicker{font-size:9px;letter-spacing:.12em;font-weight:800;color:var(--accent)}
.orbit-readonly{font-size:10px;color:var(--muted);border:1px solid var(--line);
  padding:4px 8px;border-radius:99px;white-space:nowrap}
.orbit-workspace-panel>section{scroll-margin-top:62px}
.orbit-workspace-panel>section h2{margin-bottom:10px}
.orbit-workspace-panel [hidden]{display:none!important}
.orbit-filter-group{border:1px solid var(--line);border-radius:12px;
  background:var(--surface-2);padding:12px;margin:12px 0}
.orbit-filter-group>legend{font-size:12px;font-weight:750;padding:0 5px}
.orbit-filter-group label{display:flex;flex-direction:column;gap:5px;min-width:0}
.orbit-filter-group select,.orbit-filter-group input{width:100%;min-width:0}
.orbit-filter-actions{display:flex;gap:7px;flex-wrap:wrap;margin-top:8px}
.orbit-pinned-today{border:2px solid var(--accent)!important;box-shadow:0 5px 18px rgba(66,99,235,.09)!important}
.orbit-pinned-today h2{display:flex;align-items:center;gap:8px}
.orbit-pinned-today h2:before{content:"HOJE";font-size:9px;letter-spacing:.08em;color:#fff;background:var(--accent);border-radius:5px;padding:3px 6px}
@media(max-width:650px){
 .orbit-content{padding:8px 8px 28px}
 .orbit-workspace-nav{top:0;margin:0;padding:7px 0;gap:5px}
 .orbit-workspace-nav button{padding:9px 11px;min-height:40px}
 .orbit-workspace-head{gap:7px;flex-wrap:wrap}
 .orbit-workspace-head h2{font-size:16px}
 .orbit-readonly{font-size:9px}
 .orbit-workspace-hint{display:none}
 .orbit-content section{padding:12px;margin-top:9px;border-radius:12px;overflow-x:auto}
 .orbit-content section h2{font-size:15px;line-height:1.3}
 .orbit-content table{min-width:600px;font-size:11px}
 .orbit-content th,.orbit-content td{padding:7px 8px}
 .orbit-pinned-today{margin-top:10px!important}
 .orbit-pinned-today table{min-width:540px}
 .orbit-content input,.orbit-content select,.orbit-content button{min-height:40px}
 .orbit-content label{font-size:12px}
 .orbit-content .g{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px}
 .orbit-content .k{padding:10px;min-width:0}
 .orbit-content .chart,.orbit-content svg{max-width:100%;height:auto}
 .orbit-content .prediction-filters{grid-template-columns:1fr}
 .orbit-content .prediction-options{grid-template-columns:repeat(2,minmax(0,1fr));max-height:160px}
}
@media(max-width:380px){
 .orbit-content{padding-left:6px;padding-right:6px}
 .orbit-content .g{grid-template-columns:1fr 1fr}
 .orbit-workspace-nav button{font-size:11px;padding:8px 9px}
}
@media print{
 @page{margin:14mm 12mm}
 body{background:#fff!important;color:#111!important}
 main.orbit-layout,main.orbit-layout.orbit-layout-single{display:block!important;min-height:0!important}
 .orbit-sidebar,.orbit-workspace-nav,.orbit-workspace-tools,.orbit-search-status,
 .orbit-scope-note{display:none!important}
 .orbit-content{max-width:none!important;padding:0!important;margin:0!important}
 .orbit-workspace-panel,.orbit-workspace-panel[hidden]{display:block!important}
 .orbit-workspace-panel [hidden]{display:block!important}
 .orbit-workspace-panel{break-before:page;page-break-before:always}
 .orbit-workspace-panel:first-of-type{break-before:auto;page-break-before:auto}
 .orbit-workspace-head{break-after:avoid;page-break-after:avoid}
 .orbit-workspace-panel section{box-shadow:none!important;break-inside:auto}
 .orbit-workspace-panel section h2,.orbit-workspace-panel h3{break-after:avoid;page-break-after:avoid}
 table{font-size:8.5pt!important;border-collapse:collapse!important}
 thead{display:table-header-group}
 tr,td,th{break-inside:avoid;page-break-inside:avoid}
 iframe{display:none!important}
 a{color:#111!important;text-decoration:none!important}
}
"""

SCRIPT = r"""
(function(){
  "use strict";
  function start(){
    const root=document.querySelector(".orbit-content");
    if(!root||root.dataset.orbitWorkspace==="2")return;
    const layout=root.closest(".orbit-layout");
    if(layout)layout.classList.add("orbit-layout-single");
    const sidebar=layout&&layout.querySelector(".orbit-sidebar");
    if(sidebar)sidebar.remove();
    root.dataset.orbitWorkspace="2";

    const groups=[
      {id:"overview",label:"Visão geral",title:"Visão geral",desc:"Estado do sistema e resumo operacional."},
      {id:"results",label:"Resultados",title:"Resultados",desc:"Resultados observados, horários e frequências."},
      {id:"analysis",label:"Desempenho",title:"Desempenho",desc:"Estratégias, amostras, incerteza e referência ao acaso."},
      {id:"relations",label:"Relações",title:"Relações entre grupos",desc:"Associações e comparações sempre entre dois grupos."},
      {id:"predictions",label:"Previsões",title:"Previsões e apuração",desc:"Registros LIVE, BACKTEST e resultados vinculados."},
      {id:"operations",label:"Operação",title:"Operação e integridade",desc:"Coletas, tentativas, cobertura, fontes e auditoria."},
      {id:"documents",label:"Documentos",title:"Documentos e evidências",desc:"Relatórios, estudos e materiais de transferência."}
    ];
    const descriptions={
      hoje:"results",h1:"analysis",estrategias:"analysis",rankings:"results",
      coocorrencia:"relations",comparador:"relations",
      "previsoes-apuracao":"predictions",calendario:"predictions",propagacao:"predictions",
      operacao:"operations",auditoria:"operations",documentos:"documents"
    };
    const buckets=Object.fromEntries(groups.map(g=>[g.id,[]]));
    const original=Array.from(root.children);
    const masthead=[], pinned=[];
    let current="overview", kpiTaken=false;
    original.forEach(node=>{
      if(node.matches("nav[aria-label='Navegação do painel']"))return;
      if(node.classList.contains("orbit-pinned-today")){pinned.push(node);return;}
      if(node.tagName==="HEADER"){masthead.push(node);return;}
      if(!kpiTaken&&node.classList.contains("g")){masthead.push(node);kpiTaken=true;return;}
      if(node.id&&descriptions[node.id])current=descriptions[node.id];
      else if(node.tagName==="FOOTER")current="documents";
      buckets[current].push(node);
    });

    const nav=document.createElement("nav");
    nav.className="orbit-workspace-nav";
    nav.setAttribute("aria-label","Navegação principal");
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
      copy.innerHTML='<span class="orbit-workspace-kicker">PT-RIO ORBIT</span><h2></h2><p></p>';
      copy.querySelector("h2").textContent=g.title;
      copy.querySelector("p").textContent=g.desc;
      const badge=document.createElement("span");
      badge.className="orbit-readonly";
      badge.textContent="Leitura · dados preservados";
      head.append(copy,badge);
      panel.appendChild(head);
      buckets[g.id].forEach(node=>panel.appendChild(node));
      panels[g.id]=panel;
    });

    const tools=document.createElement("div");
    tools.className="orbit-workspace-tools";
    tools.innerHTML='<label class="orbit-workspace-search"><span aria-hidden="true">⌕</span><input type="search" id="orbit-quick-search" placeholder="Buscar módulo, apuração, grupo, fonte ou indicador…" autocomplete="off" aria-label="Buscar no painel"></label><span class="orbit-workspace-hint">/ buscar · Esc limpar</span>';
    const status=document.createElement("div");
    status.className="orbit-search-status";
    status.setAttribute("aria-live","polite");
    const scope=document.createElement("div");
    scope.className="orbit-scope-note";
    scope.textContent="Os filtros são aplicados dentro do universo de cada análise. Confira sempre apuração, período, amostra e fonte.";
    root.replaceChildren(...masthead,...pinned,nav,tools,status,scope,...groups.map(g=>panels[g.id]));

    function activate(id){
      groups.forEach(g=>{
        const selected=g.id===id;
        panels[g.id].hidden=!selected;
        g.button.setAttribute("aria-selected",selected?"true":"false");
        g.button.tabIndex=selected?0:-1;
      });
      status.textContent="";
    }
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

    const input=tools.querySelector("input");
    let active="overview";
    function activateAndRemember(id){
      active=id;
      activate(id);
    }
    function blocks(panel){
      return Array.from(panel.children).filter(node=>node!==panel.querySelector(".orbit-workspace-head"));
    }
    function search(value){
      const q=value.trim().toLocaleLowerCase("pt-BR");
      if(!q){
        groups.forEach(g=>{
          blocks(panels[g.id]).forEach(node=>{node.hidden=false;});
          g.button.hidden=false;
          panels[g.id].hidden=g.id!==active;
        });
        status.textContent="";
        return;
      }
      let found=0,first=null,areas=0;
      groups.forEach(g=>{
        let local=0;
        blocks(panels[g.id]).forEach(node=>{
          const match=node.textContent.toLocaleLowerCase("pt-BR").includes(q);
          node.hidden=!match;
          if(match){local++;found++;}
        });
        panels[g.id].hidden=local===0;
        g.button.hidden=local===0;
        if(local){areas++;if(first===null)first=g.id;}
      });
      if(first){active=first;groups.forEach(g=>g.button.setAttribute("aria-selected",g.id===first?"true":"false"));}
      status.textContent=found+" bloco(s) encontrado(s) em "+areas+" área(s). Limpe a busca para restaurar a navegação.";
    }
    input.addEventListener("input",()=>search(input.value));
    document.addEventListener("keydown",e=>{
      const tag=(e.target&&e.target.tagName||"").toLowerCase();
      if(e.key==="/"&&!e.ctrlKey&&!e.metaKey&&!["input","textarea","select"].includes(tag)){
        e.preventDefault();input.focus();
      }
      if(e.key==="Escape"&&document.activeElement===input){
        input.value="";search("");input.blur();
      }
    });
    groups.forEach(g=>g.button.addEventListener("click",()=>{
      if(input.value){input.value="";search("");}
      activateAndRemember(g.id);
    }));
    activate("overview");
  }
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",start,{once:true});
  else start();
})();
"""

def enhance(document: str) -> str:
    """Aplica navegação única, busca contextual e modo de impressão integral."""
    if not isinstance(document, str) or "<html" not in document.lower():
        raise ValueError("documento HTML inválido")
    if 'data-orbit-workspace="2"' in document or "ORBIT Workspace UX v2" in document:
        return document
    head = re.search(r"</head\s*>", document, flags=re.I)
    body = re.search(r"</body\s*>", document, flags=re.I)
    if not head or not body:
        raise ValueError("documento HTML sem head/body completos")
    document = document[:head.start()] + "<style>" + CSS + "</style>" + document[head.start():]
    body = re.search(r"</body\s*>", document, flags=re.I)
    return document[:body.start()] + "<script>" + SCRIPT + "</script>" + document[body.start():]
