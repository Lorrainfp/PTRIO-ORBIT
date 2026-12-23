#!/usr/bin/env python3
"""CLI da nova central PT-RIO ORBIT. Fontes legadas são somente leitura."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from .core import connect, import_sqlite, import_csv, import_xlsx, register_evidence, calculate_lab_history, calculate_store_history, inventory
from .dashboard import render

def main():
    p=argparse.ArgumentParser(prog="nova-orbit",description="Transferência auditável e painel novo do PT-RIO ORBIT")
    p.add_argument("--db",default="data/nova_orbit/nova.db")
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("init")
    x=sub.add_parser("import-sqlite"); x.add_argument("path"); x.add_argument("--label",required=True); x.add_argument("--tables",nargs="*")
    x=sub.add_parser("import-csv"); x.add_argument("path"); x.add_argument("--label",required=True); x.add_argument("--domain",required=True)
    x=sub.add_parser("import-xlsx"); x.add_argument("path"); x.add_argument("--label",required=True)
    x=sub.add_parser("evidence"); x.add_argument("path"); x.add_argument("--label",required=True); x.add_argument("--type",default="screenshot"); x.add_argument("--captured-at"); x.add_argument("--transcription",default="")
    sub.add_parser("calculate-lab")
    x=sub.add_parser("dashboard"); x.add_argument("--out",default="site-novo/index.html")
    sub.add_parser("status")
    a=p.parse_args(); db=Path(a.db); con=connect(db)
    try:
        if a.cmd=="init": result={"initialized":str(db)}
        elif a.cmd=="import-sqlite": result=import_sqlite(con,Path(a.path),a.label,a.tables)
        elif a.cmd=="import-csv": result=import_csv(con,Path(a.path),a.label,a.domain)
        elif a.cmd=="import-xlsx": result=import_xlsx(con,Path(a.path),a.label)
        elif a.cmd=="evidence": result=register_evidence(con,Path(a.path),a.label,a.type,a.captured_at,a.transcription)
        elif a.cmd=="calculate-lab":
            result={"lab":calculate_lab_history(con),"store":calculate_store_history(con)}
        elif a.cmd=="dashboard":
            out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
            out.write_text(render(con,db),encoding="utf-8"); result={"html":str(out),"bytes":out.stat().st_size}
        else: result=inventory(con)
        print(json.dumps(result,ensure_ascii=False,indent=2,default=str))
    finally: con.close()

if __name__=="__main__": main()
