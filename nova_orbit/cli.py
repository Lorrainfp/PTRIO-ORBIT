#!/usr/bin/env python3
"""CLI da nova central PT-RIO ORBIT. Fontes legadas são somente leitura."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from .core import (connect, import_sqlite, import_csv, import_xlsx, import_jsonl, register_evidence,
                   calculate_lab_history, calculate_store_history, calculate_lab_auxiliary, calculate_operational_panels, calculate_legacy_engine_comparison, calculate_forensic_audit, register_panel_snapshot, register_raw_asset, inventory)
from .dashboard import render
from .universes import classify_records, import_federal_caixa_jsonl, universe_summary, reclassify_record
from .federal import fetch_federal_history
from .strategies import calculate_universe_strategies, import_legacy_predictions, register_manual_prediction, set_universe_strategy_config, UNIVERSES as STRATEGY_UNIVERSES

def transfer(con, root: Path, spreadsheet: str | None, evidence_dir: str | None, snapshots_dir: str | None, raw_dir: str | None, out: str):
    root=root.resolve(); actions=[]
    store=root/"data/store/data.db"; lab=root/"data/lab/lab.db"
    if store.is_file():
        actions.append({"store":import_sqlite(con,store,"Banco completo do sistema",None)})
    else: actions.append({"store":"AUSENTE"})
    if lab.is_file():
        actions.append({"lab":import_sqlite(con,lab,"Banco completo do motor",None)})
    else: actions.append({"lab":"AUSENTE"})
    raw_folders=[root/"raw",root/"data/raw_in",root/"data/store/raw",root/"data/raw_federal_caixa",root/"nova_orbit/data/raw_federal_caixa"]
    if raw_dir: raw_folders.append(Path(raw_dir))
    seen=set()
    for raw_folder in raw_folders:
        if not raw_folder.is_dir(): continue
        resolved=raw_folder.resolve()
        if resolved in seen: continue
        seen.add(resolved)
        for path in sorted(raw_folder.rglob("*")):
            if path.is_file():
                actions.append({"raw_asset":register_raw_asset(con,path,str(path))})
    for path in (root/"data/runs.jsonl",root/"data/raw_in/COLETA_AUTOMATICA/COLETA_LOG.jsonl"):
        if path.is_file():
            actions.append({"raw_asset":register_raw_asset(con,path,str(path.relative_to(root)))})
            domain="runs" if path.name=="runs.jsonl" else "collection_log"
            actions.append({"jsonl":import_jsonl(con,path,path.name,domain)})
    if spreadsheet:
        path=Path(spreadsheet)
        if path.suffix.lower()==".xlsx": actions.append({"spreadsheet":import_xlsx(con,path,"Planilha histórica fornecida")})
        elif path.suffix.lower()==".csv": actions.append({"spreadsheet":import_csv(con,path,"Planilha histórica fornecida","v_clean_results")})
        else: raise ValueError("Planilha deve ser XLSX ou CSV.")
    if evidence_dir:
        folder=Path(evidence_dir)
        if not folder.is_dir(): raise NotADirectoryError(folder)
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.suffix.lower() in {".png",".jpg",".jpeg",".webp"}:
                actions.append({"evidence":register_evidence(con,path,path.name,"screenshot")})
    if snapshots_dir:
        folder=Path(snapshots_dir)
        if not folder.is_dir(): raise NotADirectoryError(folder)
        for path in sorted(folder.rglob("*.json")):
            actions.append({"snapshot":register_panel_snapshot(con,path.stem,path)})
    # Sidecar legado com coluna FED de terceiros: entra como DESCONHECIDA, nunca como CAIXA.
    unknown_sidecar=root/"data/store/federal_dataset.jsonl"
    if unknown_sidecar.is_file():
        actions.append({"raw_asset":register_raw_asset(con,unknown_sidecar,"data/store/federal_dataset.jsonl")})
        actions.append({"unknown_extraction":import_jsonl(con,unknown_sidecar,"Extração FED de terceiros — desconhecida","unknown_extraction")})
    # Federal oficial só aceita dataset explicitamente marcado como origem CAIXA; fica provisório até confronto independente.
    federal_caixa=root/"data/store/federal_caixa_dataset.jsonl"
    if federal_caixa.is_file():
        actions.append({"raw_asset":register_raw_asset(con,federal_caixa,"data/store/federal_caixa_dataset.jsonl")})
        actions.append({"federal_caixa":import_federal_caixa_jsonl(con,federal_caixa)})
    federal_default=root/"nova_orbit/data/federal_caixa_dataset.jsonl"
    if federal_default.is_file():
        actions.append({"federal_caixa_raw_asset":register_raw_asset(con,federal_default,"nova_orbit/data/federal_caixa_dataset.jsonl")})
        actions.append({"federal_caixa_dataset":import_federal_caixa_jsonl(con,federal_default)})
    legacy_capture=root/"nova_orbit/data/legacy_predictions_capture_20261223.jsonl"
    legacy_evidence=import_legacy_predictions(con,legacy_capture)
    manual_federal=register_manual_prediction(con,"FEDERAL_OFICIAL","2026-12-23|20:00|CAIXA",
        "2026-12-23","20:00","DUPLA_OPERACIONAL",[7,24],
        "Palpite operacional preservado antes da apuração Federal de 23/12/2026; não foi gerado pelo motor novo e não entra no backtest.")
    classification=classify_records(con)
    forensic=calculate_forensic_audit(con,root,root/"data/store/raw")
    strategies=calculate_universe_strategies(con)
    calculations={"motor":calculate_lab_history(con),"historico":calculate_store_history(con),
                   "estrategias_por_universo":strategies,
                   "transcricao_legada":legacy_evidence,"palpite_federal_operacional_id":manual_federal,
                   "auxiliary":calculate_lab_auxiliary(con),"operational":calculate_operational_panels(con),
                    "legacy_transfer":calculate_legacy_engine_comparison(con),
                   "forensic":forensic,
                   "universe_classification":classification,"universes":universe_summary(con)}
    output=Path(out); output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(render(con,Path("data/nova_orbit/nova.db")),encoding="utf-8")
    return {"actions":actions,"calculations":calculations,"dashboard":str(output),"inventory":inventory(con)}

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
    x=sub.add_parser("transfer"); x.add_argument("--root",default="."); x.add_argument("--spreadsheet"); x.add_argument("--evidence-dir"); x.add_argument("--snapshots-dir"); x.add_argument("--raw-dir"); x.add_argument("--out",default="site-novo/index.html")
    sub.add_parser("status")
    x=sub.add_parser("sync-federal",help="Importa o feed Federal do Jogo Bicho Sorte; não consulta a CAIXA"); x.add_argument("--start",type=int,default=5728); x.add_argument("--end",type=int); x.add_argument("--out",default="nova_orbit/data/federal_caixa_dataset.jsonl"); x.add_argument("--raw-dir",default="nova_orbit/data/raw_federal_caixa"); x.add_argument("--pause",type=float,default=.18)
    x=sub.add_parser("set-strategy-config"); x.add_argument("--universe",choices=STRATEGY_UNIVERSES,required=True); x.add_argument("--k",type=int); x.add_argument("--min-history",type=int); x.add_argument("--recent-window",type=int); x.add_argument("--strategies"); x.add_argument("--targets"); x.add_argument("--reason",required=True)
    sub.add_parser("classify-universes")
    x=sub.add_parser("reclassify-record"); x.add_argument("record_id",type=int); x.add_argument("--universe",choices=["PT_RIO_REGULAR","FEDERAL_OFICIAL","DESCONHECIDA","NAO_CLASSIFICADA"],required=True); x.add_argument("--status",choices=["PROVISORIA","AGUARDANDO_CONFERENCIA","CONFIRMADA","QUARENTENA"],required=True); x.add_argument("--basis",required=True); x.add_argument("--evidence",default="{}")
    a=p.parse_args(); db=Path(a.db); con=connect(db)
    try:
        if a.cmd=="init": result={"initialized":str(db)}
        elif a.cmd=="import-sqlite": result=import_sqlite(con,Path(a.path),a.label,a.tables)
        elif a.cmd=="import-csv": result=import_csv(con,Path(a.path),a.label,a.domain)
        elif a.cmd=="import-xlsx": result=import_xlsx(con,Path(a.path),a.label)
        elif a.cmd=="evidence": result=register_evidence(con,Path(a.path),a.label,a.type,a.captured_at,a.transcription)
        elif a.cmd=="calculate-lab":
            result={"lab":calculate_lab_history(con),"store":calculate_store_history(con),
                    "auxiliary":calculate_lab_auxiliary(con),"operational":calculate_operational_panels(con),
                   "legacy_transfer":calculate_legacy_engine_comparison(con)}
        elif a.cmd=="transfer": result=transfer(con,Path(a.root),a.spreadsheet,a.evidence_dir,a.snapshots_dir,a.raw_dir,a.out)
        elif a.cmd=="sync-federal":
            sync=fetch_federal_history(a.start,a.end,Path(a.out),Path(a.raw_dir),a.pause)
            imported=import_federal_caixa_jsonl(con,Path(a.out))
            classified=classify_records(con)
            strategies=calculate_universe_strategies(con)
            result={"sync":sync,"import":imported,"classification":classified,"universes":universe_summary(con),"strategies":strategies}
        elif a.cmd=="set-strategy-config":
            changes={k:v for k,v in {"k":a.k,"min_history":a.min_history,"recent_window":a.recent_window}.items() if v is not None}
            if a.strategies is not None: changes["strategies"]=[x.strip() for x in a.strategies.split(",") if x.strip()]
            if a.targets is not None: changes["targets"]=[x.strip() for x in a.targets.split(",") if x.strip()]
            result={"config":set_universe_strategy_config(con,a.universe,changes,a.reason)}
        elif a.cmd=="classify-universes": result={"classification":classify_records(con),"universes":universe_summary(con)}
        elif a.cmd=="reclassify-record": result={"assignment_id":reclassify_record(con,a.record_id,a.universe,a.status,a.basis,json.loads(a.evidence))}
        elif a.cmd=="dashboard":
            out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
            out.write_text(render(con,db),encoding="utf-8"); result={"html":str(out),"bytes":out.stat().st_size}
        else: result=inventory(con)
        print(json.dumps(result,ensure_ascii=False,indent=2,default=str))
    finally: con.close()

if __name__=="__main__": main()
