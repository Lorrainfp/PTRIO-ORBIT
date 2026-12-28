"""Motor walk-forward com históricos estritamente isolados por universo."""
from __future__ import annotations
import hashlib, json, math, sqlite3
from collections import Counter
from datetime import datetime
from pathlib import Path
from .core import canonical, now_utc

UNIVERSES = ("PT_RIO_REGULAR", "FEDERAL_OFICIAL", "DESCONHECIDA")
STRATEGIES = ("freq_all_v1", "freq_recent20_v1", "gap_v1", "random_v1", "repeat_prev_v1")
TARGETS = ("G1", "G2", "G3", "G4", "G5", "TODOS")
K = 3
MIN_HISTORY = 20
RECENT_WINDOW = 20

SCHEMA = """
CREATE TABLE IF NOT EXISTS universe_strategy_config_history(
 id INTEGER PRIMARY KEY, universe_id TEXT NOT NULL, version INTEGER NOT NULL,
 config_json TEXT NOT NULL, created_at TEXT NOT NULL, reason TEXT NOT NULL,
 UNIQUE(universe_id,version)
);
CREATE TABLE IF NOT EXISTS universe_strategy_runs(
 id INTEGER PRIMARY KEY, universe_id TEXT NOT NULL, started_at TEXT NOT NULL,
 source_fingerprint TEXT NOT NULL, event_count INTEGER NOT NULL,
 evaluated_events INTEGER NOT NULL, excluded_incomplete INTEGER NOT NULL,
 excluded_conflict INTEGER NOT NULL, excluded_quarantine INTEGER NOT NULL,
 parameters_json TEXT NOT NULL, summary_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS universe_strategy_predictions(
 id INTEGER PRIMARY KEY, run_id INTEGER NOT NULL REFERENCES universe_strategy_runs(id),
 universe_id TEXT NOT NULL, event_key TEXT NOT NULL, event_date TEXT NOT NULL,
 event_time TEXT NOT NULL, target TEXT NOT NULL, strategy TEXT NOT NULL,
 history_n INTEGER NOT NULL, picks_json TEXT NOT NULL, actual_groups_json TEXT NOT NULL,
 hit INTEGER NOT NULL CHECK(hit IN (0,1)), expected_chance REAL NOT NULL,
 UNIQUE(run_id,event_key,target,strategy)
);
CREATE TABLE IF NOT EXISTS manual_predictions(
 id INTEGER PRIMARY KEY, universe_id TEXT NOT NULL, event_key TEXT NOT NULL,
 event_date TEXT NOT NULL, event_time TEXT NOT NULL, target TEXT NOT NULL,
 picks_json TEXT NOT NULL, status TEXT NOT NULL, note TEXT NOT NULL,
 created_at TEXT NOT NULL, UNIQUE(universe_id,event_key,target)
);
CREATE TABLE IF NOT EXISTS legacy_prediction_evidence(
 id INTEGER PRIMARY KEY, capture_at TEXT NOT NULL, row_number INTEGER NOT NULL,
 universe_id TEXT NOT NULL, strategy TEXT NOT NULL, target TEXT NOT NULL,
 picks_json TEXT NOT NULL, status_excerpt TEXT NOT NULL,
 source_note TEXT NOT NULL, UNIQUE(capture_at,row_number)
);
CREATE INDEX IF NOT EXISTS idx_universe_strategy_run ON universe_strategy_runs(universe_id,started_at);
CREATE INDEX IF NOT EXISTS idx_universe_prediction_lookup ON universe_strategy_predictions(universe_id,target,strategy,event_date);
CREATE TRIGGER IF NOT EXISTS universe_strategy_config_no_update BEFORE UPDATE ON universe_strategy_config_history
BEGIN SELECT RAISE(ABORT,'universe_strategy_config_history é append-only'); END;
CREATE TRIGGER IF NOT EXISTS universe_strategy_config_no_delete BEFORE DELETE ON universe_strategy_config_history
BEGIN SELECT RAISE(ABORT,'universe_strategy_config_history é append-only'); END;
CREATE TRIGGER IF NOT EXISTS universe_strategy_runs_no_update BEFORE UPDATE ON universe_strategy_runs
BEGIN SELECT RAISE(ABORT,'universe_strategy_runs são append-only'); END;
CREATE TRIGGER IF NOT EXISTS universe_strategy_runs_no_delete BEFORE DELETE ON universe_strategy_runs
BEGIN SELECT RAISE(ABORT,'universe_strategy_runs são append-only'); END;
CREATE TRIGGER IF NOT EXISTS universe_strategy_predictions_no_update BEFORE UPDATE ON universe_strategy_predictions
BEGIN SELECT RAISE(ABORT,'universe_strategy_predictions são append-only'); END;
CREATE TRIGGER IF NOT EXISTS universe_strategy_predictions_no_delete BEFORE DELETE ON universe_strategy_predictions
BEGIN SELECT RAISE(ABORT,'universe_strategy_predictions são append-only'); END;
CREATE TRIGGER IF NOT EXISTS manual_predictions_no_update BEFORE UPDATE ON manual_predictions
BEGIN SELECT RAISE(ABORT,'manual_predictions são append-only'); END;
CREATE TRIGGER IF NOT EXISTS manual_predictions_no_delete BEFORE DELETE ON manual_predictions
BEGIN SELECT RAISE(ABORT,'manual_predictions são append-only'); END;
CREATE TRIGGER IF NOT EXISTS legacy_prediction_evidence_no_update BEFORE UPDATE ON legacy_prediction_evidence
BEGIN SELECT RAISE(ABORT,'legacy_prediction_evidence é append-only'); END;
CREATE TRIGGER IF NOT EXISTS legacy_prediction_evidence_no_delete BEFORE DELETE ON legacy_prediction_evidence
BEGIN SELECT RAISE(ABORT,'legacy_prediction_evidence é append-only'); END;
"""

DEFAULT_CONFIGS = {
    universe: {"k":3,"min_history":20,"recent_window":20,
               "strategies":list(STRATEGIES),"targets":list(TARGETS)}
    for universe in UNIVERSES
}

def ensure_schema(con):
    con.executescript(SCHEMA)
    for universe,config in DEFAULT_CONFIGS.items():
        exists=con.execute("SELECT 1 FROM universe_strategy_config_history WHERE universe_id=? LIMIT 1",(universe,)).fetchone()
        if not exists:
            con.execute("INSERT INTO universe_strategy_config_history(universe_id,version,config_json,created_at,reason) VALUES(?,?,?,?,?)",
                (universe,1,canonical(config),now_utc(),"configuração inicial independente por universo"))
    con.commit()

def current_universe_configs(con):
    ensure_schema(con)
    configs={}
    for universe in UNIVERSES:
        row=con.execute("SELECT version,config_json FROM universe_strategy_config_history WHERE universe_id=? ORDER BY version DESC LIMIT 1",(universe,)).fetchone()
        configs[universe]={"version":int(row["version"]),"config":json.loads(row["config_json"])}
    return configs

def set_universe_strategy_config(con, universe: str, changes: dict, reason: str) -> dict:
    if universe not in UNIVERSES: raise ValueError("universo inválido")
    if not isinstance(changes,dict) or not changes or not reason.strip(): raise ValueError("configuração/justificativa inválida")
    allowed={"k","min_history","recent_window","strategies","targets"}
    if set(changes)-allowed: raise ValueError("configuração contém campos desconhecidos")
    current=current_universe_configs(con)[universe]
    config=dict(current["config"]); config.update(changes)
    if not 1<=int(config["k"])<=25 or int(config["min_history"])<1 or int(config["recent_window"])<1:
        raise ValueError("k, histórico mínimo ou janela recente inválidos")
    if not set(config["strategies"]).issubset(STRATEGIES) or not set(config["targets"]).issubset(TARGETS):
        raise ValueError("estratégias ou alvos desconhecidos")
    if "freq_recent20_v1" in config["strategies"] and int(config["recent_window"])!=20:
        raise ValueError("freq_recent20_v1 exige janela exatamente 20; mantenha a nomenclatura fiel")
    version=current["version"]+1
    con.execute("INSERT INTO universe_strategy_config_history(universe_id,version,config_json,created_at,reason) VALUES(?,?,?,?,?)",
        (universe,version,canonical(config),now_utc(),reason))
    con.commit()
    return {"universe_id":universe,"version":version,"config":config}

def _date(value):
    value=str(value or "").strip()
    for fmt in ("%Y-%m-%d","%d/%m/%Y","%d-%m-%Y"):
        try: return datetime.strptime(value,fmt).date().isoformat()
        except ValueError: pass
    return ""

def _group(milhar):
    value=str(milhar or "").strip()
    if not value.isdigit() or len(value)<2: return None
    dezena=int(value[-2:])
    return 25 if dezena==0 else (dezena-1)//4+1

def _latest_assignments(con):
    return con.execute("""
      SELECT r.id,r.domain,r.record_key,r.payload_json,a.universe_id,a.classification_status
      FROM records r JOIN universe_assignments a ON a.record_id=r.id
      WHERE a.assignment_version=(SELECT MAX(b.assignment_version) FROM universe_assignments b WHERE b.record_id=r.id)
      ORDER BY r.id
    """).fetchall()

def _slot(value):
    value=str(value or "SEM_HORARIO").strip()
    parts=value.split(":")
    if len(parts)>=2 and parts[0].isdigit() and parts[1].isdigit():
        return f"{int(parts[0]):02d}:{int(parts[1]):02d}"
    return value

def _forensic_pt_conflicts(con):
    try:
        row=con.execute("SELECT result_json FROM comparison_runs WHERE comparison_key='forensic_audit' ORDER BY id DESC LIMIT 1").fetchone()
    except sqlite3.OperationalError:
        return {}
    if not row: return {}
    try: data=json.loads(row["result_json"])
    except Exception: return {}
    grouped={}
    for item in data.get("source_conflicts",[]):
        if item.get("banca")!="PT-RIO": continue
        day=_date(item.get("draw_date"))
        slot=_slot(item.get("draw_time"))
        if not day: continue
        key=f"{day}|{slot}"
        grouped.setdefault(key,{"event_key":key,"event_date":day,"event_time":slot,"positions":[]})
        grouped[key]["positions"].append({"position":int(item.get("position",0)),
            "values":sorted(str(x) for x in item.get("values",[])),
            "source_name":str(item.get("source_name") or "fonte não identificada")})
    return grouped

def _events_for_universe(con, universe):
    rows=_latest_assignments(con)
    grouped={}; excluded_quarantine=0
    forensic_conflicts=_forensic_pt_conflicts(con) if universe=="PT_RIO_REGULAR" else {}
    for row in rows:
        if row["universe_id"]!=universe: continue
        if row["classification_status"] in ("QUARENTENA","AGUARDANDO_CONFERENCIA"):
            excluded_quarantine+=1; continue
        p=json.loads(row["payload_json"])
        domain=row["domain"]
        if universe=="PT_RIO_REGULAR" and domain=="v_clean_results":
            day=_date(p.get("draw_date") or p.get("data") or p.get("date"))
            slot=_slot(p.get("draw_time") or p.get("horario") or p.get("hora") or "SEM_HORARIO")
            pos=p.get("position") or p.get("posicao") or p.get("premio")
            event_key=f"{day}|{slot}"
            date_value=day; time_value=slot
        elif universe=="FEDERAL_OFICIAL" and domain=="federal_caixa":
            day=_date(p.get("data") or p.get("draw_date"))
            contest=str(p.get("concurso") or "")
            series=str(p.get("serie") or "SERIE_1")
            slot=str(p.get("horario_jogo_bicho") or p.get("horario_oficial") or "HORARIO_NAO_HOMOLOGADO")
            event_key=f"{contest}|{series}"
            date_value=day; time_value=slot
            agenda_status=p.get("agenda_status"); schedule_source=p.get("horario_source_url")
            pos=p.get("posicao")
        elif universe=="DESCONHECIDA" and domain=="unknown_extraction":
            day=_date(p.get("data") or p.get("draw_date"))
            slot=str(p.get("hora") or p.get("horario") or "HORARIO_NAO_INFORMADO").strip()
            capture=str(p.get("raw_id") or row["record_key"])
            event_key=f"{day}|{slot}|RAW{capture}"
            date_value=day; time_value=slot
            pos=p.get("posicao") or p.get("position")
        else:
            continue
        if not date_value: continue
        try:
            pos_int=int(str(pos).strip().split()[0].replace("º",""))
            if pos_int not in range(1,6): continue
            milhar=str(p.get("milhar") or p.get("bilhete") or "").strip()
            if not milhar.isdigit() or len(milhar)<2: continue
            milhar=milhar[-4:].zfill(4)
            derived=_group(milhar)
            supplied=p.get("grupo")
            if supplied is None: supplied=p.get("grupo_derivado")
            supplied_int=int(supplied) if supplied not in (None,"") else derived
        except (TypeError,ValueError,IndexError):
            continue
        item={"milhar":milhar,"group":derived,"supplied_group":supplied_int,"record_id":int(row["id"]),
              "classification_status":row["classification_status"],"event_date":date_value,
              "event_time":time_value,"agenda_status":p.get("agenda_status"),
              "schedule_source":p.get("horario_source_url")}
        event=grouped.setdefault(event_key,{"event_key":event_key,"event_date":date_value,
            "event_time":time_value,"positions":{},"statuses":set()})
        event["statuses"].add(row["classification_status"])
        event["positions"].setdefault(pos_int,[]).append(item)
    complete=[]; incomplete=0; conflict=len(forensic_conflicts); conflict_details=list(forensic_conflicts.values())
    for key,event in sorted(grouped.items(),key=lambda x:(x[1]["event_date"],x[1]["event_time"],x[0])):
        if key in forensic_conflicts: continue
        positions=event["positions"]
        if set(positions)!={1,2,3,4,5}:
            incomplete+=1; continue
        groups=[]; milhares=[]; bad=False; bad_positions=[]; selected=[]
        for pos in range(1,6):
            values=positions[pos]
            milhars={x["milhar"] for x in values}
            derived={x["group"] for x in values}
            supplied={x["supplied_group"] for x in values}
            if len(milhars)!=1 or len(derived)!=1 or len(supplied)!=1 or derived!=supplied:
                bad=True; bad_positions.append({"position":pos,"milhares":sorted(milhars),"groups":sorted(derived),"reported_groups":sorted(supplied)}); continue
            # Revisões de calendário são append-only: mantém a observação original,
            # mas usa a versão mais recente quando o prêmio é idêntico.
            chosen=max(values,key=lambda x:x["record_id"])
            selected.append(chosen)
            groups.append(next(iter(derived))); milhares.append(next(iter(milhars)))
        selected_times={x["event_time"] for x in selected}
        selected_dates={x["event_date"] for x in selected}
        if len(selected_times)>1 or len(selected_dates)>1:
            bad=True; bad_positions.append({"position":0,"horarios":sorted(selected_times),"datas":sorted(selected_dates)})
        if bad:
            conflict+=1; conflict_details.append({"event_key":key,"event_date":event["event_date"],"event_time":event["event_time"],"positions":bad_positions}); continue
        event_time=next(iter(selected_times)); event_date=next(iter(selected_dates))
        agenda_statuses={x["agenda_status"] for x in selected if x.get("agenda_status")}
        schedule_sources={x["schedule_source"] for x in selected if x.get("schedule_source")}
        agenda_status=next(iter(agenda_statuses)) if len(agenda_statuses)==1 else ("HORARIO_CONFLITANTE" if agenda_statuses else None)
        time_unmapped=(universe=="FEDERAL_OFICIAL" and event_time=="HORARIO_NAO_HOMOLOGADO")
        complete.append({"event_key":key,"event_date":event_date,
            "event_time":event_time,"groups":groups,"milhares":milhares,
            "classification_status":"CONFIRMADA" if event["statuses"]=={"CONFIRMADA"} else "PROVISORIA",
            "agenda_status":agenda_status,"horario_source_urls":sorted(schedule_sources),
            "training_eligible":not time_unmapped})
    unmapped_time=sum(1 for e in complete if not e.get("training_eligible",True))
    return complete,{"candidate_events":len(grouped),"complete_events":len(complete),
        "training_events":len(complete)-unmapped_time,"unmapped_time_events":unmapped_time,
        "incomplete_events":incomplete,"conflict_events":conflict,
        "quarantined_records":excluded_quarantine,"time_slots":dict(Counter(e["event_time"] for e in complete)),"conflict_details":conflict_details[:100],"conflict_observations":sum(len(x["positions"]) for x in conflict_details)}


def universe_event_preview(con: sqlite3.Connection, universe: str, limit: int = 20) -> dict:
    """Retorna resultados completos recentes e conflitos, sem esconder o que foi excluído."""
    if universe not in UNIVERSES: raise ValueError("universo inválido")
    events,quality=_events_for_universe(con,universe)
    return {"universe_id":universe,"events":events[-max(1,int(limit)):],"quality":quality}

def _history_for_target(events, target):
    pos=int(target[1:]) if target!="TODOS" else None
    if pos is None: return [e["groups"] for e in events]
    return [[e["groups"][pos-1]] for e in events]

def _rank_frequency(history):
    counts=Counter(g for event in history for g in event)
    return sorted(range(1,26),key=lambda g:(-counts[g],g))

def _rank_gap(history):
    last={}
    for index,event in enumerate(history):
        for g in set(event): last[g]=index
    n=len(history)
    return sorted(range(1,26),key=lambda g:(last.get(g,-1),g))

def _picks(strategy, history, event_key, universe, target, k, recent_window):
    if strategy=="freq_all_v1":
        return _rank_frequency(history)[:k]
    if strategy=="freq_recent20_v1":
        return _rank_frequency(history[-recent_window:])[:k]
    if strategy=="gap_v1":
        return _rank_gap(history)[:k]
    if strategy=="random_v1":
        seed=hashlib.sha256(f"{universe}|{target}|{event_key}|{len(history)}".encode()).digest()
        state=int.from_bytes(seed[:8],"big")
        values=list(range(1,26)); chosen=[]
        for _ in range(k):
            state=(1103515245*state+12345)%(2**31)
            index=state%len(values); chosen.append(values.pop(index))
        return chosen
    if strategy=="repeat_prev_v1":
        previous=list(dict.fromkeys(history[-1])) if history else []
        fill=[g for g in _rank_frequency(history) if g not in previous]
        return (previous+fill)[:k]
    raise ValueError(strategy)

def _wilson(hits,n,z=1.96):
    if not n: return [None,None]
    p=hits/n; den=1+z*z/n
    center=(p+z*z/(2*n))/den
    margin=z*math.sqrt((p*(1-p)+z*z/(4*n))/n)/den
    return [max(0,center-margin),min(1,center+margin)]

def _fingerprint(universe,events):
    payload=[universe,[(e["event_key"],e["event_date"],e["event_time"],e["milhares"],e["groups"],e["classification_status"]) for e in events]]
    return hashlib.sha256(canonical(payload).encode()).hexdigest()

def calculate_universe_strategies(con: sqlite3.Connection, min_history: int | None = None,
                                  k: int | None = None) -> dict:
    """Walk-forward independente por universo E por horário; nunca transfere eventos entre slots."""
    ensure_schema(con)
    configs=current_universe_configs(con)
    outputs={}
    for universe in UNIVERSES:
        config_version=configs[universe]["version"]
        config=configs[universe]["config"]
        universe_min=int(min_history if min_history is not None else config["min_history"])
        universe_k=int(k if k is not None else config["k"])
        recent_window=int(config["recent_window"])
        strategies=tuple(config["strategies"]); targets=tuple(config["targets"])
        if universe_min<1 or universe_k<1 or universe_k>25 or recent_window<1:
            raise ValueError(f"parâmetros inválidos para {universe}")
        all_events,quality=_events_for_universe(con,universe)
        events=[event for event in all_events if event.get("training_eligible",True)]
        by_slot={}
        for event in events:
            slot=_slot(event.get("event_time"))
            by_slot.setdefault(slot,[]).append(event)
        for slot in by_slot:
            by_slot[slot].sort(key=lambda e:(e["event_date"],e["event_time"],e["event_key"]))
        fingerprint=_fingerprint(universe,events)
        predictions=[]; summaries={}; slot_quality={}
        evaluated_total=0
        for slot,slot_events in sorted(by_slot.items()):
            evaluated=max(0,len(slot_events)-universe_min)
            evaluated_total+=evaluated
            slot_quality[slot]={"events":len(slot_events),"evaluated_events":evaluated}
            for target in targets:
                history_events=_history_for_target(slot_events,target)
                for strategy in strategies:
                    observations=[]; periods={}
                    for idx in range(universe_min,len(slot_events)):
                        prior=history_events[:idx]
                        event=slot_events[idx]
                        picks=_picks(strategy,prior,event["event_key"],universe,target,universe_k,recent_window)[:universe_k]
                        actual=event["groups"] if target=="TODOS" else [event["groups"][int(target[1:])-1]]
                        hit=int(bool(set(picks)&set(actual)))
                        chance=(1-(1-universe_k/25)**5) if target=="TODOS" else universe_k/25
                        obs={"event":event,"picks":picks,"actual":actual,"hit":hit,
                             "chance":chance,"history_n":idx}
                        observations.append(obs)
                        predictions.append((event,target,strategy,idx,picks,actual,hit,chance))
                        month=event["event_date"][:7]
                        periods.setdefault(month,[]).append(obs)
                    n=len(observations); hits=sum(x["hit"] for x in observations)
                    expected=sum(x["chance"] for x in observations)
                    summaries[f"{slot}|{target}|{strategy}"]={
                        "slot":slot,"target":target,"strategy":strategy,"n":n,"hits":hits,
                        "rate":hits/n if n else None,"expected_hits":expected,
                        "chance_mean":expected/n if n else None,
                        "delta_pp":100*(hits-expected)/n if n else None,
                        "wilson95":_wilson(hits,n),"periods":{
                            m:{"n":len(items),"hits":sum(x["hit"] for x in items),
                               "rate":sum(x["hit"] for x in items)/len(items),
                               "delta_pp":100*(sum(x["hit"] for x in items)-sum(x["chance"] for x in items))/len(items)}
                            for m,items in sorted(periods.items())}}
        parameters={"config_version":config_version,"k":universe_k,"min_history":universe_min,
            "recent_window":recent_window,"strategies":strategies,"targets":targets,
            "walk_forward":"somente passado anterior do mesmo horário e universo",
            "slot_isolation":True,"slots":sorted(by_slot),"universe_id":universe}
        cur=con.execute("""INSERT INTO universe_strategy_runs
          (universe_id,started_at,source_fingerprint,event_count,evaluated_events,
           excluded_incomplete,excluded_conflict,excluded_quarantine,parameters_json,summary_json)
          VALUES(?,?,?,?,?,?,?,?,?,?)""",
          (universe,now_utc(),fingerprint,len(events),evaluated_total,
           quality["incomplete_events"]+quality.get("unmapped_time_events",0),quality["conflict_events"],quality["quarantined_records"],
           canonical(parameters),canonical({"quality":quality,"slot_quality":slot_quality,"results":summaries})))
        run_id=int(cur.lastrowid)
        for event,target,strategy,history_n,picks,actual,hit,chance in predictions:
            con.execute("""INSERT INTO universe_strategy_predictions
              (run_id,universe_id,event_key,event_date,event_time,target,strategy,history_n,
               picks_json,actual_groups_json,hit,expected_chance)
              VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
              (run_id,universe,event["event_key"],event["event_date"],event["event_time"],
               target,strategy,history_n,canonical(picks),canonical(actual),hit,chance))
        outputs[universe]={"run_id":run_id,"events":len(events),
            "evaluated_events":evaluated_total,"quality":quality,"slot_quality":slot_quality,
            "source_fingerprint":fingerprint,"config_version":config_version,
            "config":config,"results":summaries}
    con.commit()
    return {"status":"CALCULADO","universes":outputs,
        "rules":{"walk_forward":True,"slot_isolation":True,"cross_slot_data_sharing":False,
        "cross_universe_data_sharing":False,
        "per_universe_config":{u:{"version":configs[u]["version"],**configs[u]["config"]} for u in UNIVERSES}}}

def register_manual_prediction(con: sqlite3.Connection, universe: str, event_key: str,
                               event_date: str, event_time: str, target: str,
                               picks: list[int], note: str) -> int:
    """Registra palpite operacional sem atribuí-lo ao motor ou ao backtest."""
    ensure_schema(con)
    values=[int(x) for x in picks]
    if universe not in UNIVERSES or not values or len(set(values))!=len(values) or any(x<1 or x>25 for x in values):
        raise ValueError("palpite manual inválido")
    con.execute("""INSERT OR IGNORE INTO manual_predictions
      (universe_id,event_key,event_date,event_time,target,picks_json,status,note,created_at)
      VALUES(?,?,?,?,?,?,?,?,?)""",
      (universe,event_key,event_date,event_time,target,canonical(values),
       "AGUARDANDO_RESULTADO",note,now_utc()))
    row=con.execute("SELECT id FROM manual_predictions WHERE universe_id=? AND event_key=? AND target=?",
      (universe,event_key,target)).fetchone()
    con.commit()
    return int(row["id"])

def import_legacy_predictions(con: sqlite3.Connection, path: Path) -> dict:
    """Preserva a transcrição de tela; jamais a usa como resultado ou treino."""
    ensure_schema(con)
    p=Path(path)
    if not p.is_file(): return {"status":"AUSENTE","inserted":0}
    inserted=0
    for line_no,line in enumerate(p.read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): continue
        item=json.loads(line)
        con.execute("""INSERT OR IGNORE INTO legacy_prediction_evidence
          (capture_at,row_number,universe_id,strategy,target,picks_json,status_excerpt,source_note)
          VALUES(?,?,?,?,?,?,?,?)""",
          (item["capture_at"],int(item["row_number"]),item.get("universe_id","PT_RIO_REGULAR"),
           item["strategy"],item["target"],canonical(item["picks"]),item["status_excerpt"],
           "Transcrição de captura fornecida pelo usuário; estado truncado; sem resultado/ID do evento. Não entra no treino nem na taxa de acerto."))
        inserted+=con.execute("SELECT changes()").fetchone()[0]
    con.commit()
    return {"status":"IMPORTADO_COM_RESTRICAO","inserted":inserted,
            "rows":con.execute("SELECT COUNT(*) FROM legacy_prediction_evidence").fetchone()[0]}
