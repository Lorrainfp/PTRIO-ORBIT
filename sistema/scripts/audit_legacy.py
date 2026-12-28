#!/usr/bin/env python3
"""Read-only inventory of preserved legacy data. Never modifies source files."""
import json, sqlite3, hashlib
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parents[2]
LEGACY=ROOT/"legado_orbit"
DB=LEGACY/"data/lab/lab.db"
out={"database":str(DB.relative_to(ROOT)),"exists":DB.exists(),"size":DB.stat().st_size if DB.exists() else 0}
if DB.exists():
    con=sqlite3.connect(f"file:{DB}?mode=ro",uri=True)
    con.row_factory=sqlite3.Row
    out["integrity_check"]=con.execute("PRAGMA integrity_check").fetchone()[0]
    out["tables"]=[]
    for row in con.execute("SELECT name,sql FROM sqlite_master WHERE type='table' ORDER BY name"):
        name=row["name"]
        count=con.execute('SELECT COUNT(*) FROM "'+name.replace('"','""')+'"').fetchone()[0]
        cols=[dict(x) for x in con.execute('PRAGMA table_info("'+name.replace('"','""')+'")')]
        out["tables"].append({"name":name,"rows":count,"columns":[{"name":c["name"],"type":c["type"]} for c in cols]})
    con.close()
for rel in ["data/store/raw","data/raw_in/COLETA_AUTOMATICA","nova_orbit/data"]:
    p=LEGACY/rel
    files=[x for x in p.rglob("*") if x.is_file()] if p.exists() else []
    out.setdefault("file_inventory",{})[rel]={"files":len(files),"bytes":sum(x.stat().st_size for x in files)}
for p in LEGACY.rglob("*.jsonl"):
    try:
        lines=sum(1 for line in p.open(encoding="utf-8") if line.strip())
        out.setdefault("jsonl",[]).append({"path":str(p.relative_to(ROOT)),"records":lines,"bytes":p.stat().st_size})
    except Exception as e:
        out.setdefault("jsonl_errors",[]).append({"path":str(p.relative_to(ROOT)),"error":str(e)})
print("LEGACY_AUDIT_JSON_BEGIN")
print(json.dumps(out,ensure_ascii=False,indent=2))
print("LEGACY_AUDIT_JSON_END")
Path("legacy-audit.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
