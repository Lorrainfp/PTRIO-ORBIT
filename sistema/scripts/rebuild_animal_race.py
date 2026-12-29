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

def write_svg(target,trajectory,table):
 width,height=1450,820; left,right,top,bottom=75,360,55,70
 counts=[x["count"] for x in table]; ymax=max(counts+[1]); pw=width-left-right; ph=height-top-bottom
 ranked=sorted(table,key=lambda x:x["rank"]); top_ids={x["group"] for x in ranked[:8]}
 colors=["#2563eb","#dc2626","#059669","#7c3aed","#d97706","#0891b2","#be123c","#4d7c0f"]
 parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="100%" height="100%" fill="white"/><text x="{left}" y="28" font-size="21" font-family="Arial" font-weight="bold">{target} — corrida dos 25 animais</text><text x="{left}" y="47" font-size="12" font-family="Arial">n={len(trajectory)} sorteios completos; destaque = 8 maiores contagens finais</text>']
 for tick in range(6):
  val=ymax*tick/5; y=top+ph*(1-tick/5)
  parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left+pw}" y2="{y:.1f}" stroke="#ddd"/><text x="{left-12}" y="{y+4:.1f}" text-anchor="end" font-size="11">{val:.1f}</text>')
 for g in range(1,26):
  vals=[r[3][g-1] for r in trajectory]
  pts=" ".join(f'{left+pw*i/max(1,len(vals)-1):.1f},{top+ph*(1-v/max(1,ymax)):.1f}' for i,v in enumerate(vals))
  is_top=g in top_ids; color=colors[next(i for i,x in enumerate(ranked[:8]) if x["group"]==g)] if is_top else "#a1a1aa"
  parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="{3.2 if is_top else 1.15}" opacity="{1 if is_top else .78}" points="{pts}"/>')
 parts.append(f'<text x="{left}" y="{height-28}" font-size="12" font-family="Arial">Rodadas em ordem cronológica</text>')
 by_group={x["group"]:x for x in table}
 for g in range(1,26):
  x=left+pw+20; y=top+(g-1)*28; item=by_group[g]; is_top=g in top_ids
  color=colors[next(i for i,x in enumerate(ranked[:8]) if x["group"]==g)] if is_top else "#a1a1aa"
  parts.append(f'<line x1="{x}" y1="{y-4}" x2="{x+20}" y2="{y-4}" stroke="{color}" stroke-width="{3 if is_top else 1.2}"/><text x="{x+27}" y="{y}" font-size="12" font-family="Arial" font-weight="{700 if is_top else 400}">{g:02d} {item["animal"]} — {item["count"]} ocorrências (rank {item["rank"]})</text>')
 parts.append("</svg>")
 (OUT/f"{target.lower()}_25_animais.svg").write_text("".join(parts),encoding="utf-8")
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
 rawq="""SELECT draw_date,draw_time,position,COUNT(DISTINCT milhar) nm,COUNT(DISTINCT grupo) ng,MIN(grupo) grupo
 FROM observations WHERE draw_date BETWEEN ? AND ?"""
 if "banca" in cols: rawq+=" AND UPPER(REPLACE(COALESCE(banca,''),' ','')) IN ('PT-RIO','PTRIO')"
 rawq+=" GROUP BY draw_date,draw_time,position ORDER BY draw_date,draw_time,position"
 raw_events=defaultdict(set); raw_bad=defaultdict(set); raw_rows=defaultdict(list)
 for r in c.execute(rawq,(START,END)):
  key=(r["draw_date"],r["draw_time"]); p=int(r["position"]); raw_rows[key].append({"position":p,"distinct_milhar":r["nm"],"distinct_group":r["ng"],"group":r["grupo"]})
  if 1<=p<=5 and r["nm"]==1 and r["ng"]==1 and int(r["grupo"]) in range(1,26): raw_events[key].add(p)
  else: raw_bad[key].add(p)
 raw_complete={k for k,v in raw_events.items() if v=={1,2,3,4,5}}
 clean_keys={k for k,v in draws}
 raw_only=sorted(raw_complete-clean_keys)
 raw_incomplete={k:sorted(v) for k,v in raw_events.items() if v!={1,2,3,4,5}}
 raw_duplicates={k:raw_rows[k] for k in raw_rows if any(x["distinct_milhar"]!=1 or x["distinct_group"]!=1 for x in raw_rows[k])}
 view_sql=c.execute("SELECT sql FROM sqlite_master WHERE type='view' AND name='v_clean_results'").fetchone()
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
  write_svg(target,trajectory,table)
  result[target]={"n_positions":n,"ranking":table,"trajectory_rows":len(trajectory),"selection_rule":"8 maiores contagens finais; empate pelo menor grupo"}
 report={"source":"legado_orbit/data/store/data.db","integrity_check":integrity,"period":[START,END],"complete_draws":len(draws),"expected_original_draws":116,"exact_116_reproduced":len(draws)==116,"events_with_data":len(events),"raw_complete_events_before_quarantine":len(raw_complete),"raw_complete_not_in_clean_view":[{"date":k[0],"time":k[1],"raw_positions":raw_rows[k]} for k in raw_only],"raw_incomplete_events":[{"date":k[0],"time":k[1],"valid_positions":v,"rows":raw_rows[k]} for k,v in sorted(raw_incomplete.items())],"raw_ambiguous_events":[{"date":k[0],"time":k[1],"rows":v} for k,v in raw_duplicates.items()],"clean_view_sql":view_sql[0] if view_sql else None,"invalid_rows":len(invalid),"targets":result,"warning":"Somente registros limpos e sorteios com cinco posições únicas; não confundir recálculo com homologação da fonte."}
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
 print("PROVENANCE_AUDIT_BEGIN")
 print(json.dumps({"clean_view_sql":view_sql[0] if view_sql else None,"raw_only":report["raw_complete_not_in_clean_view"],"raw_incomplete":report["raw_incomplete_events"],"raw_ambiguous":report["raw_ambiguous_events"]},ensure_ascii=False))
 print("PROVENANCE_AUDIT_END")
 print(json.dumps({"integrity":integrity,"complete_draws":len(draws),"raw_complete_events":len(raw_complete),"raw_complete_not_clean":len(raw_only),"raw_only_keys":raw_only,"raw_incomplete_events":[{"key":k,"positions":v,"rows":raw_rows[k]} for k,v in sorted(raw_incomplete.items())],"exact_116_reproduced":len(draws)==116,"invalid_rows":len(invalid),"outputs":len(list(OUT.iterdir()))}))
if __name__=="__main__":main()
