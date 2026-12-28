#!/usr/bin/env python3
"""Corrida reproduzível dos 25 grupos: 6 alvos, 116 sorteios, 580 posições."""
from __future__ import annotations
import argparse,csv,json,re,sys,unicodedata
from collections import defaultdict
from datetime import date
from pathlib import Path
ANIMALS=["Avestruz","Águia","Burro","Borboleta","Cachorro","Cabra","Carneiro","Camelo","Cobra","Coelho","Cavalo","Elefante","Galo","Gato","Jacaré","Leão","Macaco","Porco","Pavão","Peru","Touro","Tigre","Urso","Veado","Vaca"]
TARGETS=("G1","G2","G3","G4","G5","TODOS")
ALIASES={"draw_date":["draw_date","data","date"],"draw_slot":["draw_slot","horario","hora","banca","slot"],"position":["position","posicao","premio"],"animal_group":["animal_group","grupo","group"],"universe":["universe","universo"],"milhar":["milhar","numero","number"]}
def norm(s): return "".join(c for c in unicodedata.normalize("NFKD",s.strip().lower()) if not unicodedata.combining(c))
def parse_date(s):
 s=s.strip()
 if re.fullmatch(r"\d{4}-\d{2}-\d{2}",s):return date.fromisoformat(s).isoformat()
 if re.fullmatch(r"\d{2}/\d{2}/\d{4}",s):
  d,m,y=s.split("/");return date(int(y),int(m),int(d)).isoformat()
 raise ValueError("data inválida: "+s)
def read_events(path):
 with Path(path).open(encoding="utf-8-sig",newline="") as f:
  rd=csv.DictReader(f); hs={norm(x):x for x in (rd.fieldnames or [])}; cols={}
  for k,als in ALIASES.items():
   for a in als:
    if norm(a) in hs:cols[k]=hs[norm(a)];break
  missing=[k for k in ("draw_date","draw_slot","position","animal_group","universe") if k not in cols]
  if missing:raise ValueError("colunas obrigatórias ausentes: "+", ".join(missing))
  events={}
  for line,row in enumerate(rd,2):
   if not any((v or "").strip() for v in row.values()):continue
   try:
    day=parse_date(row[cols["draw_date"]]);slot=(row[cols["draw_slot"]] or "").strip()
    pos=int(row[cols["position"]]);g=int(row[cols["animal_group"]]);univ=norm(row[cols["universe"]])
   except Exception as e:raise ValueError(f"linha {line}: {e}") from e
   if univ not in ("pti_regular","pt_rio","ptrio","regular"):raise ValueError(f"linha {line}: universo não é PT-RIO regular: {univ}")
   if not slot or pos not in range(1,6) or g not in range(1,26):raise ValueError(f"linha {line}: horário, posição ou grupo inválido")
   mil=(row.get(cols.get("milhar",""),"") or "").strip() if "milhar" in cols else ""
   if mil and (not re.fullmatch(r"\d{1,4}",mil) or mil.zfill(4)=="0000"):raise ValueError(f"linha {line}: milhar inválida/0000")
   key=(day,slot);p=events.setdefault(key,{})
   val=(g,mil.zfill(4) if mil else "")
   if pos in p and p[pos]!=val:raise ValueError(f"conflito em {day} {slot} G{pos}")
   p[pos]=val
 out=[]
 for (day,slot),p in sorted(events.items()):
  if set(p)!={1,2,3,4,5}:raise ValueError(f"sorteio incompleto {day} {slot}: posições {sorted(p)}")
  out.append({"date":day,"slot":slot,"groups":[p[i][0] for i in range(1,6)]})
 return out
def calculate(events):
 if not events:raise ValueError("nenhum sorteio válido")
 counts={t:[0]*25 for t in TARGETS};timeline=[];finals=[];meta={}
 for ix,e in enumerate(events,1):
  for p,g in enumerate(e["groups"],1):counts[f"G{p}"][g-1]+=1;counts["TODOS"][g-1]+=1
  for t in TARGETS:
   for g in range(1,26):timeline.append({"event_index":ix,"draw_date":e["date"],"draw_slot":e["slot"],"target":t,"animal_group":g,"animal":ANIMALS[g-1],"cumulative_count":counts[t][g-1]})
 for t in TARGETS:
  ranked=sorted(range(1,26),key=lambda g:(-counts[t][g-1],g));sel=ranked[:8];cut=counts[t][sel[-1]-1]
  meta[t]={"draws":len(events),"observations":len(events) if t!="TODOS" else len(events)*5,"selection_rule":"8 maiores contagens acumuladas no último sorteio; empate pelo menor número do grupo","top8_cutoff_count":cut,"selected_groups":sel,"selected_animals":[ANIMALS[g-1] for g in sel],"not_highlighted_groups":ranked[8:],"not_highlighted_animals":[ANIMALS[g-1] for g in ranked[8:]],"ties_at_cutoff":[g for g in range(1,26) if counts[t][g-1]==cut]}
  for rank,g in enumerate(ranked,1):finals.append({"target":t,"animal_group":g,"animal":ANIMALS[g-1],"final_count":counts[t][g-1],"rank":rank,"highlight_top8":"SIM" if g in sel else "NÃO"})
 return timeline,finals,meta
def write_outputs(events,outdir,expected):
 if expected and len(events)!=expected:raise ValueError(f"esperados {expected} sorteios completos; encontrados {len(events)}")
 timeline,finals,meta=calculate(events);outdir=Path(outdir);outdir.mkdir(parents=True,exist_ok=True)
 def csvout(name,rows):
  with (outdir/name).open("w",encoding="utf-8-sig",newline="") as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 csvout("corrida_25_animais_resultado_final.csv",finals);csvout("corrida_25_animais_trajetorias.csv",timeline)
 report={"status":"CALCULADO_COM_DADOS_FORNECIDOS","universe":"PT-RIO regular","draw_count":len(events),"position_observations":len(events)*5,"first_event":events[0]["date"]+" "+events[0]["slot"],"last_event":events[-1]["date"]+" "+events[-1]["slot"],"targets":meta,"warning":"Top 8 é destaque visual, não exclusão analítica; os 25 estão nos gráficos e CSVs."}
 (outdir/"relatorio_corrida_25_animais.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 try:
  import matplotlib
  matplotlib.use("Agg")
  import matplotlib.pyplot as plt
 except ImportError as e:raise RuntimeError("matplotlib é obrigatório") from e
 for t in TARGETS:
  fig,ax=plt.subplots(figsize=(17,10));tr=[r for r in timeline if r["target"]==t];sel=set(meta[t]["selected_groups"])
  for g in range(1,26):
   pts=[r for r in tr if r["animal_group"]==g];hi=g in sel
   ax.plot([r["event_index"] for r in pts],[r["cumulative_count"] for r in pts],linewidth=2.2 if hi else 1,alpha=1 if hi else .65,linestyle="-" if hi else "--",color=None if hi else "#999999",label=f"{g:02d} {ANIMALS[g-1]} — {'DESTAQUE' if hi else 'demais'} ({pts[-1]['cumulative_count']})",zorder=3 if hi else 1)
  ax.set_title(f"Corrida dos 25 animais — {t}\n25 grupos exibidos; oito destacados pela contagem final");ax.set_xlabel("Sorteios completos em ordem cronológica");ax.set_ylabel("Ocorrências acumuladas");ax.grid(True,alpha=.25);ax.legend(loc="upper left",bbox_to_anchor=(1.01,1),fontsize=8,title="Todos os 25 grupos")
  fig.tight_layout();fig.savefig(outdir/f"corrida_25_animais_{t.lower()}.png",dpi=160,bbox_inches="tight");plt.close(fig)
 lines=["# Corrida dos 25 animais — relatório reproduzível","",f"- Sorteios completos: **{len(events)}**",f"- Posições: **{len(events)*5}**",f"- Período: **{report['first_event']}** a **{report['last_event']}**","- Universo: **PT-RIO regular**; Federal/desconhecido recusados.","- G1–G5: uma ocorrência por sorteio/posição; TODOS: cinco por sorteio.","- Regra: oito maiores contagens finais; empate pelo menor número do grupo.","- Os 25 grupos aparecem em cada gráfico e CSV; Top 8 é somente destaque visual.","","| Alvo | Oito destacados (grupo — animal; contagem) | 17 fora do destaque (grupo — animal; contagem) |","|---|---|---|"]
 for t in TARGETS:
  a=[r for r in finals if r["target"]==t and r["highlight_top8"]=="SIM"];b=[r for r in finals if r["target"]==t and r["highlight_top8"]=="NÃO"]
  lines.append("| "+t+" | "+"; ".join(f"{r['animal_group']} — {r['animal']} ({r['final_count']})" for r in a)+" | "+"; ".join(f"{r['animal_group']} — {r['animal']} ({r['final_count']})" for r in b)+" |")
 lines += ["","## Arquivos","- corrida_25_animais_resultado_final.csv: 25 grupos, ranking e destaque por alvo.","- corrida_25_animais_trajetorias.csv: trajetória de todos os grupos por rodada.","- relatorio_corrida_25_animais.json: amostra, regra, grupos destacados e não destacados.","- Seis PNGs: G1, G2, G3, G4, G5 e TODOS.","","## Interpretação","Frequência acumulada descreve o histórico; não demonstra vantagem preditiva nem altera a probabilidade teórica."]
 (outdir/"RELATORIO_CORRIDA_25_ANIMAIS.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
 return report
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("csv",type=Path);p.add_argument("--out",type=Path,default=Path("saida_corrida_25"));p.add_argument("--expected-draws",type=int,default=116);a=p.parse_args()
 try:r=write_outputs(read_events(a.csv),a.out,a.expected_draws);print(json.dumps({"status":r["status"],"draws":r["draw_count"],"outputs":str(a.out)},ensure_ascii=False));return 0
 except Exception as e:print("ERRO: "+str(e),file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
