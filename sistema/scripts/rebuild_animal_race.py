#!/usr/bin/env python3
import csv,json,sqlite3
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[2]
DB=ROOT/"legado_orbit/data/store/data.db"
OUT=ROOT/"animal-race-output"; OUT.mkdir(exist_ok=True)
START,END="2026-11-01","2026-12-20"
NAMES=["Avestruz","Águia","Burro","Borboleta","Cachorro","Cabra","Carneiro","Camelo","Cobra","Coelho","Cavalo","Elefante","Galo","Gato","Jacaré","Leão","Macaco","Porco","Pavão","Peru","Touro","Tigre","Urso","Veado","Vaca"]
TARGETS={"G1":1,"G2":2,"G3":3,"G4":4,"G5":5,"TODOS":None}
def main():
 c=sqlite3.connect(f"file:{DB}?mode=ro",uri=True); c.row_factory=sqlite3.Row
 integrity=c.execute("PRAGMA integrity_check").fetchone()[0]
 if integrity!="ok": raise SystemExit("SQLite integrity_check: "+integrity)
 cols={r["name"] for r in c.execute("PRAGMA table_info(observations)")}
 q="""SELECT draw_date,draw_time,position,MIN(milhar) milhar,MIN(grupo) grupo,
 COUNT(DISTINCT milhar) nm,COUNT(DISTINCT grupo) ng FROM v_clean_results
 WHERE draw_date BETWEEN ? AND ?"""
 if "banca" in cols: q+=" AND UPPER(REPLACE(COALESCE(banca,''),' ','')) IN ('PT-RIO','PTRIO')"
 q+=" GROUP BY draw_date,draw_time,position ORDER BY draw_date,draw_time,position"
 events=defaultdict(dict); invalid=[]
 for r in c.execute(q,(START,END)):
  try:
   p,g=int(r["position"]),int(r["grupo"])
   if p not in range(1,6) or g not in range(1,26) or r["nm"]!=1 or r["ng"]!=1 or str(r["milhar"]).zfill(4)=="0000": invalid.append(dict(r)); continue
   events[(r["draw_date"],r["draw_time"])][p]=g
  except Exception: invalid.append(dict(r))
 draws=[(k,v) for k,v in sorted(events.items()) if set(v)=={1,2,3,4,5}]
 result={}
 for target,pos in TARGETS.items():
  counts=[0]*25; trajectory=[]
  for ix,(key,vals) in enumerate(draws,1):
   for g in ([vals[pos]] if pos else [vals[p] for p in range(1,6)]): counts[g-1]+=1
   trajectory.append((ix,key[0],key[1],counts.copy()))
  order=sorted(range(1,26),key=lambda g:(-counts[g-1],g)); top=set(order[:8]); n=len(draws)*(1 if pos else 5)
  table=[{"target":target,"rank":order.index(g)+1,"group":g,"animal":NAMES[g-1],"count":counts[g-1],"highlight_top8":g in top,"share":counts[g-1]/n if n else None} for g in range(1,26)]
  with (OUT/f"{target.lower()}_25_animais.csv").open("w",newline="",encoding="utf-8-sig") as f:
   w=csv.DictWriter(f,fieldnames=list(table[0]));w.writeheader();w.writerows(table)
  with (OUT/f"{target.lower()}_trajetorias_25.csv").open("w",newline="",encoding="utf-8-sig") as f:
   fields=["round","date","time"]+[f"G{x:02d}" for x in range(1,26)];w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
   for ix,d,t,cs in trajectory:w.writerow({"round":ix,"date":d,"time":t,**{f"G{x:02d}":cs[x-1] for x in range(1,26)}})
  result[target]={"n_positions":n,"ranking":table,"trajectory_rows":len(trajectory),"selection_rule":"8 maiores contagens finais; empate pelo menor grupo"}
 report={"source":"legado_orbit/data/store/data.db","integrity_check":integrity,"period":[START,END],"complete_draws":len(draws),"expected_original_draws":116,"exact_116_reproduced":len(draws)==116,"events_with_data":len(events),"invalid_rows":len(invalid),"targets":result,"warning":"Somente registros limpos e sorteios com cinco posições únicas; não confundir recálculo com homologação da fonte."}
 (OUT/"relatorio_corrida_25.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
 lines=["# Corrida dos 25 animais — recálculo pelo banco preservado","",f"Período: {START} a {END}",f"Sorteios completos encontrados: {len(draws)}",f"Reprodução exata de 116: {'SIM' if len(draws)==116 else 'NÃO'}","Regra top 8: contagem acumulada final; empate pelo menor número do grupo."]
 for target,data in result.items():
  lines += ["",f"## {target} — {data['n_positions']} posições","","| Rank | Grupo | Animal | Ocorrências | Destaque |","|---:|---:|---|---:|---|"]
  for x in data["ranking"]:lines.append(f"| {x['rank']} | {x['group']:02d} | {x['animal']} | {x['count']} | {'Sim' if x['highlight_top8'] else 'Não'} |")
 (OUT/"RELATORIO_CORRIDA_25_ANIMAIS.md").write_text("\n".join(lines),encoding="utf-8")
 c.close()
 print("RANKINGS_BEGIN")
 print(json.dumps({k:v["ranking"] for k,v in result.items()},ensure_ascii=False))
 print("RANKINGS_END")
 print(json.dumps({"integrity":integrity,"complete_draws":len(draws),"exact_116_reproduced":len(draws)==116,"invalid_rows":len(invalid),"outputs":len(list(OUT.iterdir()))}))
if __name__=="__main__":main()
