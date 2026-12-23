#!/usr/bin/env python3
"""CLI da nova central PT-RIO ORBIT. Todas as fontes são abertas em modo somente leitura."""
from __future__ import annotations
import argparse, json, sqlite3
from pathlib import Path
from .core import connect, import_sqlite, import_csv, import_xlsx, register_evidence, calculate_lab_history, inventory, fingerprint_sources
from .dashboard import render

def main():
    p=argparse.ArgumentParser(prog="nova-orbit",description="Transferência auditável e painel novo do PT-RIO ORBIT")
    p.add_argument("--db",default="data/nova_orbit/nova.db")
    sub=p.add_subparsers(dest="cmd",required=True)
    sub.add_parser("init")
    s=sub.add_parser("import-sqlite"); s.add_argument("path"); s.add_argument("--label",required=True); s.add_argument("--tables",nargs="*")
    s=sub.add_parser("import-csv"); s.add_argument("path"); s.add_argument("--label",required=True); s.add_argument("--domain",required=True)
    s=sub.add_parser("import-xlsx"); s.add_argument("path"); s.add_argument("--label",required=True)
    s=sub.add_parser("evidence"); s.add_argument("path"); s.add_argument("--label",required=True); s.add_argument("--type",default="screenshot"); s.add_argument("--captured-at"); s.add_argument("--transcription",default="")
    sub.add_parser("calculate-lab")
    s=sub.add_parser("dashboard"); s.add_argument("--out",default="site-novo/index.html")
    sub.add_parser("status")
    a=p.parse_args(); db=Path(a.db)
    con=connect(db)
    try:
        if a.cmd=="init": result={"initialized":str(db)}
        elif a.cmd=="import-sqlite": result=import_sqlite(con,Path(a.path),a.label,a.tables)
        elif a.cmd=="import-csv": result=import_csv(con,Path(a.path),a.label,a.domain)
        elif a.cmd=="import-xlsx": result=import_xlsx(con,Path(a.path),a.label)
        elif a.cmd=="evidence": result=register_evidence(con,Path(a.path),a.label,a.type,a.captured_at,a.transcription)
        elif a.cmd=="calculate-lab": result=calculate_lab_history(con)
        elif a.cmd=="dashboard":
            out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
            out.write_text(render(con,db),encoding="utf-8"); result={"html":str(out),"bytes":out.stat().st_size}
        else: result=inventory(con)
        print(json.dumps(result,ensure_ascii=False,indent=2,default=str))
    finally: con.close()

if __name__=="__main__": main()
