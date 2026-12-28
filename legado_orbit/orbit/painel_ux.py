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
.orbit-filter-open{min-height:42px;padding:8px 13px;font-weight:750}
.orbit-filter-drawer{position:fixed;inset:0;z-index:1000;pointer-events:none;visibility:hidden}
.orbit-filter-drawer.is-open{pointer-events:auto;visibility:visible}
.orbit-drawer-backdrop{position:absolute;inset:0;background:rgba(7,13,24,.52);opacity:0;transition:opacity .18s}
.orbit-filter-drawer.is-open .orbit-drawer-backdrop{opacity:1}
.orbit-drawer-sheet{position:absolute;right:0;top:0;height:100%;width:min(470px,94vw);background:var(--surface);color:var(--fg);box-shadow:-14px 0 40px rgba(0,0,0,.2);padding:18px;display:flex;flex-direction:column;gap:12px;transform:translateX(102%);transition:transform .2s;overflow:auto}
.orbit-filter-drawer.is-open .orbit-drawer-sheet{transform:translateX(0)}
.orbit-drawer-head{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}
.orbit-drawer-head h2{margin:0;font-size:18px}.orbit-drawer-head p{margin:3px 0;color:var(--muted);font-size:12px}
.orbit-drawer-head button{font-size:22px;min-width:42px;min-height:42px}
.orbit-drawer-scope{display:flex;flex-direction:column;gap:5px;font-weight:700}
.orbit-drawer-panels{flex:1;min-height:0;overflow:auto}
.orbit-drawer-panel[hidden]{display:none!important}
.orbit-drawer-panel>h3{font-size:13px;margin:4px 0 10px}
.orbit-drawer-panel .freq-controls,.orbit-drawer-panel .co-controls{display:grid}
.orbit-drawer-panel .freq-controls,.orbit-drawer-panel .co-controls,.orbit-drawer-panel .prediction-filters,.orbit-drawer-panel .calendar-filters{margin:0}
.orbit-drawer-legacy-actions{display:flex;gap:8px;margin-top:10px}
.orbit-drawer-actions{display:flex;gap:8px;border-top:1px solid var(--line);padding-top:12px}
.orbit-drawer-actions button{flex:1;min-height:44px;font-weight:750}
.orbit-drawer-actions #orbit-filter-apply{background:var(--accent);color:white;border-color:var(--accent)}
.orbit-filter-placeholder{padding:8px 10px;border:1px dashed var(--line);border-radius:9px;color:var(--muted);font-size:11px}
.orbit-workspace-panel table.orbit-mobile-cards{min-width:0}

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
 .orbit-content table{min-width:0;font-size:11px}
 .orbit-content table.orbit-mobile-cards{display:block;width:100%;border:0}
 .orbit-content table.orbit-mobile-cards thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
 .orbit-content table.orbit-mobile-cards tbody{display:grid;gap:9px}
 .orbit-content table.orbit-mobile-cards tr{display:block;border:1px solid var(--line);border-radius:11px;background:var(--surface);padding:5px 9px}
 .orbit-content table.orbit-mobile-cards td{display:grid;grid-template-columns:minmax(92px,.8fr) minmax(0,1.2fr);gap:8px;border:0;border-bottom:1px solid var(--line);padding:7px 2px;overflow-wrap:anywhere}
 .orbit-content table.orbit-mobile-cards td:last-child{border-bottom:0}
 .orbit-content table.orbit-mobile-cards td:before{content:attr(data-label);font-size:10px;font-weight:750;color:var(--muted)}
 .orbit-content table.orbit-mobile-cards td[colspan]:before{content:none}
 .orbit-filter-drawer .orbit-drawer-sheet{width:100%;padding:14px}
 .orbit-drawer-actions{position:sticky;bottom:0;background:var(--surface);padding-bottom:env(safe-area-inset-bottom)}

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
 .orbit-scope-note,.orbit-filter-drawer{display:none!important}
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

/* Acessibilidade e leitura confortável — preferência visual, sem alterar dados. */
.orbit-reading-toggle{min-height:44px!important;min-width:44px;padding:9px 13px;
  border:1px solid var(--line);border-radius:10px;background:var(--surface);
  color:var(--fg);font-weight:800}
.orbit-reading-toggle[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:#fff}
.orbit-workspace-nav button{min-height:44px}
.orbit-workspace-tools button,.orbit-drawer-actions button,.orbit-drawer-head button{min-height:44px}
.orbit-content input,.orbit-content select,.orbit-content textarea{min-height:44px}
.orbit-state-strip{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px;
  margin:16px 0 4px;position:relative;z-index:1}
.orbit-state-strip article{min-width:0;padding:11px 13px;border:1px solid rgba(255,255,255,.2);
  border-radius:12px;background:rgba(255,255,255,.09);display:flex;flex-direction:column;gap:4px}
.orbit-state-strip span{font-size:10px;font-weight:800;letter-spacing:.08em;text-transform:uppercase;color:rgba(255,255,255,.78)}
.orbit-state-strip strong{font-size:14px;line-height:1.35;color:#fff}
.orbit-state-strip small{font-size:11px;line-height:1.45;color:rgba(255,255,255,.78)}
html.orbit-reading-mode{font-size:112.5%}
html.orbit-reading-mode body{font-size:1.08rem;line-height:1.72}
html.orbit-reading-mode .orbit-content{padding-left:clamp(16px,3vw,38px);padding-right:clamp(16px,3vw,38px)}
html.orbit-reading-mode .orbit-content p,
html.orbit-reading-mode .orbit-content li,
html.orbit-reading-mode .orbit-content td,
html.orbit-reading-mode .orbit-content th{font-size:1.04em;line-height:1.65}
html.orbit-reading-mode .orbit-content h1{font-size:clamp(27px,4.5vw,38px)}
html.orbit-reading-mode .orbit-content h2{font-size:1.22em}
html.orbit-reading-mode .orbit-content button,
html.orbit-reading-mode .orbit-content input,
html.orbit-reading-mode .orbit-content select,
html.orbit-reading-mode .orbit-content textarea{min-height:48px}
html.orbit-reading-mode .orbit-content .k{padding:18px}
@media(max-width:760px){.orbit-state-strip{grid-template-columns:1fr}.orbit-state-strip article{padding:12px 14px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto!important}
  *,*::before,*::after{scroll-behavior:auto!important;animation-duration:.01ms!important;
  animation-iteration-count:1!important;transition-duration:.01ms!important}}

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
      {id:"today",label:"Hoje",title:"Hoje",desc:"Conclusão operacional, próximo sorteio, palpites e resultados do dia."},
      {id:"analysis",label:"Análise",title:"Análise",desc:"Frequências, tendências, comparações pareadas e relações históricas."},
      {id:"strategies",label:"Estratégias",title:"Estratégias",desc:"LIVE, BACKTEST, desempenho e filtros de avaliação."},
      {id:"data",label:"Dados e Auditoria",title:"Dados e Auditoria",desc:"Qualidade, cobertura, tentativas, fontes, rastreabilidade e alertas."},
      {id:"help",label:"Ajuda",title:"Ajuda",desc:"Como interpretar H1, p ajustado, IC 95%, LIVE e BACKTEST."}
    ];
    const descriptions={
      hoje:"today",h1:"analysis",rankings:"analysis",coocorrencia:"analysis",
      comparador:"analysis",propagacao:"analysis",
      estrategias:"strategies","previsoes-apuracao":"strategies",calendario:"strategies",
      operacao:"data",auditoria:"data","dados-auditoria":"data",
      documentos:"help",ajuda:"help"
    };
    const buckets=Object.fromEntries(groups.map(g=>[g.id,[]]));
    const original=Array.from(root.children);
    const masthead=[], pinned=[];
    let current="today", kpiTaken=false;
    original.forEach(node=>{
      if(node.matches("nav[aria-label='Navegação do painel']"))return;
      if(node.classList.contains("orbit-pinned-today")){pinned.push(node);return;}
      if(node.tagName==="HEADER"){masthead.push(node);return;}
      if(!kpiTaken&&node.classList.contains("g")){masthead.push(node);kpiTaken=true;return;}
      if(node.id&&descriptions[node.id])current=descriptions[node.id];
      else if(node.tagName==="FOOTER")current="help";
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
    tools.innerHTML='<label class="orbit-workspace-search"><span aria-hidden="true">⌕</span><input type="search" id="orbit-quick-search" placeholder="Buscar módulo, apuração, grupo, fonte ou indicador…" autocomplete="off" aria-label="Buscar no painel"></label><button type="button" id="orbit-filter-open" class="orbit-filter-open">Filtros e configurações</button><button type="button" id="orbit-reading-toggle" class="orbit-reading-toggle" aria-pressed="false" aria-label="Alternar leitura confortável">A+ Leitura</button><span class="orbit-workspace-hint">/ buscar · Esc limpar</span>';
    const readingToggle=tools.querySelector("#orbit-reading-toggle");
    const readingStorageKey="ptrio-orbit-reading-mode-v1";
    let readingEnabled=false;
    try{readingEnabled=localStorage.getItem(readingStorageKey)==="on";}catch(_){}
    function applyReadingMode(enabled){
      document.documentElement.classList.toggle("orbit-reading-mode",enabled);
      readingToggle.setAttribute("aria-pressed",enabled?"true":"false");
      readingToggle.textContent=enabled?"A− Leitura":"A+ Leitura";
    }
    applyReadingMode(readingEnabled);
    readingToggle.addEventListener("click",()=>{
      readingEnabled=!readingEnabled;
      applyReadingMode(readingEnabled);
      try{localStorage.setItem(readingStorageKey,readingEnabled?"on":"off");}catch(_){}
    });
    const status=document.createElement("div");
    status.className="orbit-search-status";
    status.setAttribute("aria-live","polite");
    const scope=document.createElement("div");
    scope.className="orbit-scope-note";
    scope.textContent="Os filtros são aplicados dentro do universo de cada análise. Confira sempre apuração, período, amostra e fonte.";

    // Os filtros originais são movidos, não clonados: seus IDs e listeners permanecem.
    const drawer=document.createElement("aside");
    drawer.className="orbit-filter-drawer";
    drawer.id="orbit-filter-drawer";
    drawer.setAttribute("aria-label","Filtros e configurações");
    drawer.setAttribute("aria-hidden","true");
    drawer.innerHTML='<div class="orbit-drawer-backdrop" data-close-drawer></div><div class="orbit-drawer-sheet" role="dialog" aria-modal="true" aria-labelledby="orbit-drawer-title"><header class="orbit-drawer-head"><div><h2 id="orbit-drawer-title">Filtros e configurações</h2><p>Escolha o módulo, ajuste os filtros e aplique.</p></div><button type="button" data-close-drawer aria-label="Fechar filtros">×</button></header><label class="orbit-drawer-scope">Módulo<select id="orbit-filter-scope"></select></label><div class="orbit-drawer-panels"></div><div class="orbit-drawer-actions"><button type="button" id="orbit-filter-restore">Restaurar</button><button type="button" id="orbit-filter-apply">Aplicar filtros</button></div></div>';
    const drawerPanels=drawer.querySelector(".orbit-drawer-panels");
    const filterDefs=[
      ["analysis-frequency","Análise · frequência",".freq-controls"],
      ["analysis-pairs","Análise · coocorrência",".co-controls"],
      ["strategy-live","Estratégias · previsões LIVE/BACKTEST",".prediction-filters"],
      ["strategy-calendar","Estratégias · calendário",".calendar-filters"]
    ];
    const filterState=[];
    filterDefs.forEach(([id,label,selector])=>{
      const source=groups.map(g=>panels[g.id]).flatMap(p=>Array.from(p.querySelectorAll(selector)))[0];
      if(!source)return;
      const wrapper=document.createElement("section");
      wrapper.className="orbit-drawer-panel";
      wrapper.dataset.filterPanel=id;
      const heading=document.createElement("h3");
      heading.textContent=label;
      wrapper.appendChild(heading);
      const placeholder=document.createElement("p");
      placeholder.className="orbit-filter-placeholder";
      placeholder.textContent='Ajustes disponíveis na gaveta "Filtros e configurações".';
      source.parentNode.insertBefore(placeholder,source);
      wrapper.appendChild(source);
      if(id==="strategy-live"){
        const action=document.createElement("div");
        action.className="orbit-drawer-legacy-actions";
        ["pf-todos","pf-limpar"].forEach(buttonId=>{const button=source.parentNode.querySelector("#"+buttonId);if(button){const parent=button.parentNode;action.appendChild(button);if(parent&&!parent.children.length)parent.remove();}});
        if(action.children.length)wrapper.appendChild(action);
      }
      drawerPanels.appendChild(wrapper);
      const option=document.createElement("option");
      option.value=id;option.textContent=label;
      drawer.querySelector("#orbit-filter-scope").appendChild(option);
      const controls=Array.from(wrapper.querySelectorAll("input,select,textarea"));
      filterState.push({id,wrapper,controls,defaults:controls.map(el=>({value:el.value,checked:el.checked,selected:el.options?Array.from(el.options).map(o=>o.selected):null}))});
    });
    const scopeSelect=drawer.querySelector("#orbit-filter-scope");
    let drawerOpen=false,applying=false,appliedState=new Map();
    const stateOf=panel=>panel.controls.map(el=>({value:el.value,checked:el.checked,selected:el.options?Array.from(el.options).map(o=>o.selected):null}));
    const setState=(panel,state)=>{panel.controls.forEach((el,i)=>{const v=state[i];if(!v)return;if(el.type==="checkbox"||el.type==="radio")el.checked=v.checked;else if(el.options&&v.selected)Array.from(el.options).forEach((o,j)=>o.selected=!!v.selected[j]);else el.value=v.value;});};
    const emitFilters=panel=>{applying=true;panel.controls.forEach(el=>{const eventName=el.type==="range"?"input":"change";el.dispatchEvent(new Event(eventName,{bubbles:true}));});applying=false;};
    const showFilterPanel=()=>filterState.forEach(p=>p.wrapper.hidden=p.id!==scopeSelect.value);
    filterState.forEach(p=>appliedState.set(p.id,stateOf(p)));
    scopeSelect.addEventListener("change",showFilterPanel);
    showFilterPanel();
    const openDrawer=()=>{if(!filterState.length)return;const preferred=active==="analysis"?"analysis-frequency":active==="strategies"?"strategy-live":null;if(preferred&&filterState.some(p=>p.id===preferred))scopeSelect.value=preferred;showFilterPanel();drawerOpen=true;window.__ORBIT_FILTER_STAGING=true;drawer.classList.add("is-open");drawer.setAttribute("aria-hidden","false");};
    const closeDrawer=restore=>{if(restore){const p=filterState.find(x=>x.id===scopeSelect.value);if(p){setState(p,appliedState.get(p.id)||p.defaults);emitFilters(p);}}drawerOpen=false;window.__ORBIT_FILTER_STAGING=false;drawer.classList.remove("is-open");drawer.setAttribute("aria-hidden","true");};
    document.addEventListener("input",e=>{if(drawerOpen&&!applying&&drawer.contains(e.target)&&e.target!==scopeSelect){e.stopImmediatePropagation();}},true);
    document.addEventListener("change",e=>{if(drawerOpen&&!applying&&drawer.contains(e.target)&&e.target!==scopeSelect){e.stopImmediatePropagation();}},true);
    tools.querySelector("#orbit-filter-open").addEventListener("click",openDrawer);
    drawer.querySelectorAll("[data-close-drawer]").forEach(el=>el.addEventListener("click",()=>closeDrawer(true)));
    drawer.querySelector("#orbit-filter-apply").addEventListener("click",()=>{const p=filterState.find(x=>x.id===scopeSelect.value);if(p){emitFilters(p);appliedState.set(p.id,stateOf(p));}closeDrawer(false);});
    drawer.querySelector("#orbit-filter-restore").addEventListener("click",()=>{const p=filterState.find(x=>x.id===scopeSelect.value);if(p){setState(p,p.defaults);emitFilters(p);appliedState.set(p.id,stateOf(p));}});
    root.appendChild(drawer);
    if(!filterState.length)tools.querySelector("#orbit-filter-open").disabled=true;

    // Em telas pequenas, tabelas longas passam a cartões rotulados.
    [...groups.map(g=>panels[g.id]),...pinned].forEach(container=>container.querySelectorAll("table").forEach(table=>{
      if(table.closest(".hm")||table.classList.contains("no-mobile-cards"))return;
      const headRow=table.querySelector("thead tr")||Array.from(table.querySelectorAll("tr")).find(tr=>tr.querySelector("th"));
      if(!headRow)return;
      const labels=Array.from(headRow.querySelectorAll("th")).map(th=>th.textContent.trim());
      if(labels.length<3)return;
      table.classList.add("orbit-mobile-cards");
      Array.from(table.querySelectorAll("tr")).forEach(tr=>{
        if(tr===headRow)return;
        Array.from(tr.children).forEach((cell,i)=>{if(cell.tagName==="TD"&&!cell.hasAttribute("colspan"))cell.dataset.label=labels[i]||"Detalhe";});
      });
    }));
    root.replaceChildren(...masthead,...pinned,nav,tools,status,scope,drawer,...groups.map(g=>panels[g.id]));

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
    groups.forEach(g=>g.button.addEventListener("click",()=>{const preferred=g.id==="analysis"?"analysis-frequency":g.id==="strategies"?"strategy-live":null;if(preferred&&filterState.some(p=>p.id===preferred))scopeSelect.value=preferred;showFilterPanel();}));

    const input=tools.querySelector("input");
    let active="today";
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
      if(e.key==="Escape"&&drawerOpen){closeDrawer(true);return;}
      if(e.key==="Escape"&&document.activeElement===input){
        input.value="";search("");input.blur();
      }
    });
    groups.forEach(g=>g.button.addEventListener("click",()=>{
      if(input.value){input.value="";search("");}
      activateAndRemember(g.id);
    }));
    if(window.matchMedia&&window.matchMedia("(max-width:650px)").matches){
      root.querySelectorAll("details[open]").forEach(el=>{el.open=false;});
    }
    activate("today");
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
