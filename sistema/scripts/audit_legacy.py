#!/usr/bin/env python3
"""Inventário somente leitura dos bancos e arquivos históricos preservados."""
import json, sqlite3
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
LEGACY=ROOT/"legado_orbit"
out={"databases":[],"file_inventory":{},"jsonl":[]}
for db in [LEGACY/"data/store/data.db",LEGACY/"data/lab/lab.db",LEGACY/"data/lab/lab.db.pre_targets.bak"]:
    item={"database":str(db.relative_to(ROOT)),"exists":db.exists(),"size":db.stat().st_size if db.exists() else 0}
    if db.exists():
        con=sqlite3.connect(f"file:{db}?mode=ro",uri=True); con.row_factory=sqlite3.Row
        item["integrity_check"]=con.execute("PRAGMA integrity_check").fetchone()[0]
        item["tables"]=[]
        for row in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
            name=row["name"]; quoted='"'+name.replace('"','""')+'"'
            count=con.execute("SELECT COUNT(*) FROM "+quoted).fetchone()[0]
            cols=con.execute("PRAGMA table_info("+quoted+")").fetchall()
            item["tables"].append({"name":name,"rows":count,"columns":[{"name":c["name"],"type":c["type"]} for c in cols]})
        if "observations" in [x["name"] for x in item["tables"]]:
            item["observations_by_banca"]=[dict(r) for r in con.execute("SELECT banca,COUNT(*) n,MIN(draw_date) date_from,MAX(draw_date) date_to FROM observations GROUP BY banca")]
            item["observations_by_source"]=[dict(r) for r in con.execute("SELECT rs.source_name,COUNT(*) n FROM observations o JOIN raw_sources rs ON rs.id=o.raw_id GROUP BY rs.source_name ORDER BY n DESC")]
            item["observations_by_slot"]=[dict(r) for r in con.execute("SELECT draw_time,COUNT(*) n FROM observations GROUP BY draw_time ORDER BY draw_time")]
            item["observations_by_position"]=[dict(r) for r in con.execute("SELECT position,COUNT(*) n FROM observations GROUP BY position ORDER BY position")]
            views=[r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='view'")]
            item["views"]=views
            if "v_clean_results" in views:
                item["clean_results"]=[dict(r) for r in con.execute("SELECT banca,COUNT(*) n,MIN(draw_date) date_from,MAX(draw_date) date_to FROM v_clean_results GROUP BY banca")]
            if "v_temporal_quarantine" in views:
                item["temporal_quarantine_count"]=con.execute("SELECT COUNT(*) FROM v_temporal_quarantine").fetchone()[0]
        con.close()
    out["databases"].append(item)
for rel in ["data/store/raw","data/raw_in/COLETA_AUTOMATICA","nova_orbit/data"]:
    p=LEGACY/rel; files=[x for x in p.rglob("*") if x.is_file()] if p.exists() else []
    out["file_inventory"][rel]={"files":len(files),"bytes":sum(x.stat().st_size for x in files)}
for p in LEGACY.rglob("*.jsonl"):
    try: out["jsonl"].append({"path":str(p.relative_to(ROOT)),"records":sum(1 for line in p.open(encoding="utf-8") if line.strip()),"bytes":p.stat().st_size})
    except Exception as e: out.setdefault("jsonl_errors",[]).append({"path":str(p.relative_to(ROOT)),"error":str(e)})
print("LEGACY_AUDIT_JSON_BEGIN"); print(json.dumps(out,ensure_ascii=False,indent=2)); print("LEGACY_AUDIT_JSON_END")
Path("legacy-audit.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
