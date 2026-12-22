#!/usr/bin/env python3
"""Replay histórico cego, com vault de resultados e revelação progressiva.

O congelamento nunca seleciona draw_json do evento-alvo: lê somente metadados
da apuração e os resultados cujo seq é estritamente anterior. A revelação é
um comando separado e abre um único prêmio/alvo por chamada.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from datetime import datetime
from pathlib import Path

try:
    from replay_auditor import (
        TARGETS, PREDICTORS, canonical, digest, history_hash,
        groups_for, independent_predict, load_store_draws,
    )
except ModuleNotFoundError:
    from orbit.replay_auditor import (
        TARGETS, PREDICTORS, canonical, digest, history_hash,
        groups_for, independent_predict, load_store_draws,
    )

GENESIS = "GENESIS"


def _ro(path):
    return sqlite3.connect(f"file:{Path(path).resolve()}?mode=ro", uri=True)


def _meta(con):
    return dict(con.execute("SELECT key,value FROM blind_meta"))


def _put_meta(con, values, table="blind_meta"):
    if table not in ("blind_meta", "vault_meta"):
        raise ValueError("tabela de metadados inválida")
    con.executemany(
        f"INSERT INTO {table}(key,value) VALUES(?,?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        [(str(k), str(v)) for k, v in values.items()],
    )


def _schema_vault(con):
    con.executescript("""
    CREATE TABLE IF NOT EXISTS vault_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS vault_events(
      seq INTEGER PRIMARY KEY,draw_date TEXT NOT NULL,draw_time TEXT NOT NULL,
      draw_json TEXT NOT NULL,draw_hash TEXT NOT NULL,UNIQUE(draw_date,draw_time)
    );
    CREATE TRIGGER IF NOT EXISTS vault_events_no_update BEFORE UPDATE ON vault_events
      BEGIN SELECT RAISE(ABORT,'blind vault append-only'); END;
    CREATE TRIGGER IF NOT EXISTS vault_events_no_delete BEFORE DELETE ON vault_events
      BEGIN SELECT RAISE(ABORT,'blind vault append-only'); END;
    """)


def _schema_ledger(con):
    con.executescript("""
    CREATE TABLE IF NOT EXISTS blind_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS blind_predictions(
      id INTEGER PRIMARY KEY,event_seq INTEGER NOT NULL,draw_date TEXT NOT NULL,draw_time TEXT NOT NULL,
      target TEXT NOT NULL CHECK(target IN('G1','G2','G3','G4','G5','X5')),
      predictor TEXT NOT NULL,k INTEGER NOT NULL,picks TEXT NOT NULL,n_hist INTEGER NOT NULL,
      cutoff TEXT NOT NULL,input_hash TEXT NOT NULL,simulated_at TEXT NOT NULL,
      frozen_at TEXT NOT NULL,row_hash TEXT NOT NULL,
      UNIQUE(event_seq,target,predictor,k)
    );
    CREATE TABLE IF NOT EXISTS blind_chain(
      seq INTEGER PRIMARY KEY,previous_hash TEXT NOT NULL,payload TEXT NOT NULL,record_hash TEXT NOT NULL
    );
    CREATE TRIGGER IF NOT EXISTS blind_predictions_no_update BEFORE UPDATE ON blind_predictions
      BEGIN SELECT RAISE(ABORT,'blind predictions append-only'); END;
    CREATE TRIGGER IF NOT EXISTS blind_predictions_no_delete BEFORE DELETE ON blind_predictions
      BEGIN SELECT RAISE(ABORT,'blind predictions append-only'); END;
    CREATE TRIGGER IF NOT EXISTS blind_chain_no_update BEFORE UPDATE ON blind_chain
      BEGIN SELECT RAISE(ABORT,'blind chain append-only'); END;
    CREATE TRIGGER IF NOT EXISTS blind_chain_no_delete BEFORE DELETE ON blind_chain
      BEGIN SELECT RAISE(ABORT,'blind chain append-only'); END;
    """)


def _schema_reveals(con):
    con.executescript("""
    CREATE TABLE IF NOT EXISTS blind_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS blind_reveals(
      id INTEGER PRIMARY KEY,event_seq INTEGER NOT NULL,draw_date TEXT NOT NULL,draw_time TEXT NOT NULL,
      target TEXT NOT NULL CHECK(target IN('G1','G2','G3','G4','G5','X5')),
      predictor TEXT NOT NULL,k INTEGER NOT NULL,prediction_id INTEGER NOT NULL,
      actual TEXT NOT NULL,hit INTEGER NOT NULL CHECK(hit IN(0,1)),event_hash TEXT NOT NULL,
      revealed_at TEXT NOT NULL,row_hash TEXT NOT NULL,
      UNIQUE(event_seq,target,predictor,k)
    );
    CREATE TABLE IF NOT EXISTS reveal_chain(
      seq INTEGER PRIMARY KEY,previous_hash TEXT NOT NULL,payload TEXT NOT NULL,record_hash TEXT NOT NULL
    );
    CREATE TRIGGER IF NOT EXISTS blind_reveals_no_update BEFORE UPDATE ON blind_reveals
      BEGIN SELECT RAISE(ABORT,'blind reveals append-only'); END;
    CREATE TRIGGER IF NOT EXISTS blind_reveals_no_delete BEFORE DELETE ON blind_reveals
      BEGIN SELECT RAISE(ABORT,'blind reveals append-only'); END;
    CREATE TRIGGER IF NOT EXISTS reveal_chain_no_update BEFORE UPDATE ON reveal_chain
      BEGIN SELECT RAISE(ABORT,'reveal chain append-only'); END;
    CREATE TRIGGER IF NOT EXISTS reveal_chain_no_delete BEFORE DELETE ON reveal_chain
      BEGIN SELECT RAISE(ABORT,'reveal chain append-only'); END;
    """)


def _append_chain(con, table, payload):
    previous = con.execute(f"SELECT record_hash FROM {table} ORDER BY seq DESC LIMIT 1").fetchone()
    prev = previous[0] if previous else GENESIS
    seq = con.execute(f"SELECT COALESCE(MAX(seq),0)+1 FROM {table}").fetchone()[0]
    record_hash = digest(prev + canonical(payload))
    con.execute(
        f"INSERT INTO {table}(seq,previous_hash,payload,record_hash) VALUES(?,?,?,?)",
        (seq, prev, canonical(payload), record_hash),
    )
    return record_hash


def prepare(store_path, vault_path, ledger_path, reveals_path, start_date=None, min_hist=12, k=3):
    """Cria/estende vault e ledgers; exige crescimento append-only do histórico."""
    if int(min_hist) < 1 or not 1 <= int(k) <= 24:
        raise ValueError("min_hist/k inválidos")
    if start_date:
        datetime.strptime(start_date, "%Y-%m-%d")
    draws = load_store_draws(store_path)
    if len(draws) <= int(min_hist):
        raise ValueError("histórico completo insuficiente para iniciar replay cego")

    vault_path, ledger_path, reveals_path = map(Path, (vault_path, ledger_path, reveals_path))
    for path in (vault_path, ledger_path, reveals_path):
        path.parent.mkdir(parents=True, exist_ok=True)

    vault = sqlite3.connect(vault_path)
    try:
        _schema_vault(vault)
        old = []
        for seq, day, slot, raw, raw_hash in vault.execute(
            "SELECT seq,draw_date,draw_time,draw_json,draw_hash FROM vault_events ORDER BY seq"
        ):
            if seq != len(old) + 1 or digest(raw) != raw_hash:
                raise RuntimeError(f"vault existente inválido na sequência {seq}")
            obj = json.loads(raw)
            old.append((str(obj[0]), str(obj[1]), tuple(str(x) for x in obj[2])))
        if len(old) > len(draws) or old != draws[:len(old)]:
            raise RuntimeError("histórico diverge do prefixo selado; vault não será reescrito")
        for idx in range(len(old), len(draws)):
            event = draws[idx]
            raw = canonical(list(event))
            vault.execute(
                "INSERT INTO vault_events(seq,draw_date,draw_time,draw_json,draw_hash) VALUES(?,?,?,?,?)",
                (idx + 1, event[0], event[1], raw, digest(raw)),
            )
        first_idx = next(
            (i for i, event in enumerate(draws)
             if i >= int(min_hist) and (not start_date or event[0] >= start_date)),
            None,
        )
        if first_idx is None:
            raise ValueError("não há evento-alvo após min_hist e start_date")
        vm = dict(vault.execute("SELECT key,value FROM vault_meta"))
        if vm and (int(vm.get("min_hist", min_hist)) != int(min_hist)
                   or int(vm.get("k", k)) != int(k)
                   or vm.get("start_date", start_date or "") != (start_date or "")):
            raise RuntimeError("parâmetros do replay selado mudaram; crie novo conjunto de arquivos")
        snapshot_hash = history_hash(draws)
        _put_meta(vault, {
            "source_count": len(draws), "source_hash": snapshot_hash,
            "start_date": start_date or "", "min_hist": min_hist, "k": k,
            "first_seq": first_idx + 1, "targets": canonical(list(TARGETS)),
            "predictors": canonical(list(PREDICTORS)),
            "target_definition": "G1-G5=posicao individual; X5=uniao dos grupos presentes em qualquer premio 1-5",
            "population_definition": "v_clean_results filtrada para PT-RIO; evento PT-RIO completo com uma milhar unica e grupo derivado coerente em cada posicao 1-5",
            "format_version": "blind_replay_v1",
        }, table="vault_meta")
        vault.commit()
    finally:
        vault.close()

    ledger = sqlite3.connect(ledger_path)
    try:
        _schema_ledger(ledger)
        lm = _meta(ledger)
        if lm and (lm.get("start_date", "") != (start_date or "")
                   or int(lm.get("min_hist", min_hist)) != int(min_hist)
                   or int(lm.get("k", k)) != int(k)):
            raise RuntimeError("ledger já inicializado com parâmetros diferentes")
        _put_meta(ledger, {
            "start_date": start_date or "", "min_hist": min_hist, "k": k,
            "first_seq": first_idx + 1, "targets": canonical(list(TARGETS)),
            "predictors": canonical(list(PREDICTORS)),
            "target_definition": "G1-G5=posicao individual; X5=uniao dos grupos presentes em qualquer premio 1-5",
            "population_definition": "v_clean_results filtrada para PT-RIO; evento completo com uma milhar unica em cada posicao 1-5",
            "format_version": "blind_replay_v1",
        })
        ledger.commit()
    finally:
        ledger.close()

    reveals = sqlite3.connect(reveals_path)
    try:
        _schema_reveals(reveals)
        rm = _meta(reveals)
        if rm and (rm.get("start_date", "") != (start_date or "")
                   or int(rm.get("min_hist", min_hist)) != int(min_hist)
                   or int(rm.get("k", k)) != int(k)):
            raise RuntimeError("reveal ledger já inicializado com parâmetros diferentes")
        _put_meta(reveals, {
            "start_date": start_date or "", "min_hist": min_hist, "k": k,
            "first_seq": first_idx + 1, "targets": canonical(list(TARGETS)),
            "predictors": canonical(list(PREDICTORS)),
            "target_definition": "G1-G5=posicao individual; X5=uniao dos grupos presentes em qualquer premio 1-5",
            "population_definition": "v_clean_results filtrada para PT-RIO; evento completo com uma milhar unica em cada posicao 1-5",
            "format_version": "blind_replay_v1",
        })
        reveals.commit()
    finally:
        reveals.close()
    return {"events": len(draws), "first_target_seq": first_idx + 1,
            "min_hist": int(min_hist), "k": int(k), "targets": list(TARGETS),
            "predictors": list(PREDICTORS), "vault_hash": snapshot_hash}


def freeze_next(vault_path, ledger_path, reveals_path):
    """Congela o próximo evento usando somente resultados com seq < evento-alvo."""
    vault = _ro(vault_path)
    ledger = sqlite3.connect(ledger_path)
    reveals = _ro(reveals_path)
    try:
        vm = dict(vault.execute("SELECT key,value FROM vault_meta"))
        lm = _meta(ledger)
        k, min_hist = int(lm["k"]), int(lm["min_hist"])
        first_seq = int(lm["first_seq"])
        last = ledger.execute("SELECT MAX(event_seq) FROM blind_predictions").fetchone()[0]
        if last is None:
            target_seq = first_seq
        else:
            revealed = reveals.execute(
                "SELECT COUNT(*) FROM blind_reveals WHERE event_seq=?", (last,)
            ).fetchone()[0]
            required = len(TARGETS) * len(PREDICTORS)
            if revealed != required:
                raise RuntimeError(
                    f"evento {last} ainda não foi revelado por completo ({revealed}/{required}); "
                    "não é permitido avançar o relógio simulado"
                )
            target_seq = int(last) + 1
        event_meta = vault.execute(
            "SELECT draw_date,draw_time FROM vault_events WHERE seq=?", (target_seq,)
        ).fetchone()
        if event_meta is None:
            return {"done": True, "frozen": 0, "reason": "fim do snapshot"}
        day, slot = str(event_meta[0]), str(event_meta[1])
        prefix = []
        for raw, in vault.execute(
            "SELECT draw_json FROM vault_events WHERE seq < ? ORDER BY seq", (target_seq,)
        ):
            item = json.loads(raw)
            prefix.append((str(item[0]), str(item[1]), tuple(str(x) for x in item[2])))
        if len(prefix) < min_hist:
            raise RuntimeError("prefixo histórico abaixo de min_hist")
        cutoff = f"{prefix[-1][0]} {prefix[-1][1]}"
        input_hash = history_hash(prefix)
        simulated_at = f"{day} {slot}"
        frozen_at = datetime.now().astimezone().isoformat(timespec="seconds")

        ledger.execute("BEGIN IMMEDIATE")
        if ledger.execute("SELECT COUNT(*) FROM blind_predictions WHERE event_seq=?", (target_seq,)).fetchone()[0]:
            raise RuntimeError("evento já possui previsões congeladas")
        inserted = 0
        for target in TARGETS:
            for predictor in PREDICTORS:
                seed = f"{predictor}|{target}|{k}|{day}|{slot}"
                picks = independent_predict(prefix, target, k, seed)
                payload = {
                    "kind": "BLIND_PREDICTION", "event_seq": target_seq,
                    "date": day, "slot": slot, "target": target, "predictor": predictor,
                    "k": k, "picks": picks, "n_hist": len(prefix),
                    "cutoff": cutoff, "input_hash": input_hash,
                    "simulated_at": simulated_at,
                }
                row_hash = _append_chain(ledger, "blind_chain", payload)
                ledger.execute(
                    "INSERT INTO blind_predictions(event_seq,draw_date,draw_time,target,predictor,k,picks,"
                    "n_hist,cutoff,input_hash,simulated_at,frozen_at,row_hash) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (target_seq, day, slot, target, predictor, k, canonical(picks),
                     len(prefix), cutoff, input_hash, simulated_at, frozen_at, row_hash),
                )
                inserted += 1
        ledger.commit()
        return {"done": False, "event_seq": target_seq, "date": day, "time": slot,
                "frozen": inserted, "n_hist": len(prefix), "cutoff": cutoff,
                "input_hash": input_hash, "targets": list(TARGETS)}
    except Exception:
        ledger.rollback()
        raise
    finally:
        vault.close()
        ledger.close()
        reveals.close()


def reveal_next(vault_path, ledger_path, reveals_path):
    """Revela somente um alvo (um prêmio ou X5) do primeiro evento pendente."""
    vault = _ro(vault_path)
    ledger = _ro(ledger_path)
    reveals = sqlite3.connect(reveals_path)
    try:
        meta = _meta(reveals)
        k = int(meta["k"])
        event_rows = ledger.execute(
            "SELECT event_seq,MIN(draw_date),MIN(draw_time),COUNT(*) "
            "FROM blind_predictions GROUP BY event_seq ORDER BY event_seq"
        ).fetchall()
        if not event_rows:
            raise RuntimeError("nenhuma previsão foi congelada")
        target_seq = None
        day = slot = None
        for seq, event_day, event_slot, count in event_rows:
            if count != len(TARGETS) * len(PREDICTORS):
                raise RuntimeError(f"evento {seq} possui conjunto incompleto de previsões")
            revealed_targets = {
                row[0] for row in reveals.execute(
                    "SELECT DISTINCT target FROM blind_reveals WHERE event_seq=?", (seq,)
                )
            }
            pending = [target for target in TARGETS if target not in revealed_targets]
            if pending:
                target_seq, day, slot, next_target = int(seq), str(event_day), str(event_slot), pending[0]
                break
        if target_seq is None:
            raise RuntimeError("todos os eventos congelados já foram revelados; congele o próximo evento")

        raw_row = vault.execute(
            "SELECT draw_json,draw_hash FROM vault_events WHERE seq=?", (target_seq,)
        ).fetchone()
        if raw_row is None:
            raise RuntimeError("evento-alvo ausente no vault")
        raw, event_hash = raw_row
        item = json.loads(raw)
        event = (str(item[0]), str(item[1]), tuple(str(x) for x in item[2]))
        actual = groups_for(event, next_target)

        pred_rows = ledger.execute(
            "SELECT id,predictor,k,picks,row_hash FROM blind_predictions "
            "WHERE event_seq=? AND target=? ORDER BY predictor", (target_seq, next_target)
        ).fetchall()
        if len(pred_rows) != len(PREDICTORS):
            raise RuntimeError("previsões do alvo não estão completas")
        reveals.execute("BEGIN IMMEDIATE")
        inserted = 0
        revealed_at = datetime.now().astimezone().isoformat(timespec="seconds")
        for prediction_id, predictor, pred_k, picks_raw, prediction_hash in pred_rows:
            picks = json.loads(picks_raw)
            hit = int(bool(set(picks) & set(actual)))
            payload = {
                "kind": "BLIND_REVEAL", "event_seq": target_seq, "date": day, "slot": slot,
                "target": next_target, "predictor": predictor, "k": int(pred_k),
                "prediction_id": int(prediction_id), "prediction_hash": prediction_hash,
                "actual": actual, "hit": hit, "event_hash": event_hash,
            }
            row_hash = _append_chain(reveals, "reveal_chain", payload)
            reveals.execute(
                "INSERT INTO blind_reveals(event_seq,draw_date,draw_time,target,predictor,k,prediction_id,"
                "actual,hit,event_hash,revealed_at,row_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (target_seq, day, slot, next_target, predictor, int(pred_k), int(prediction_id),
                 canonical(actual), hit, event_hash, revealed_at, row_hash),
            )
            inserted += 1
        reveals.commit()
        return {"event_seq": target_seq, "date": day, "time": slot,
                "revealed_target": next_target, "records": inserted,
                "actual_groups": actual, "all_targets_revealed": len({
                    x[0] for x in reveals.execute(
                        "SELECT DISTINCT target FROM blind_reveals WHERE event_seq=?", (target_seq,)
                    )
                }) == len(TARGETS)}
    except Exception:
        reveals.rollback()
        raise
    finally:
        vault.close()
        ledger.close()
        reveals.close()


def verify(vault_path, ledger_path, reveals_path, store_path=None):
    """Audita reexecução, separação, cadeia, ordem de revelação e resultados."""
    vault, ledger, reveals = _ro(vault_path), _ro(ledger_path), _ro(reveals_path)
    problems = []
    try:
        for name, con in (("vault", vault), ("ledger", ledger), ("reveals", reveals)):
            if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                problems.append(f"integrity_check falhou: {name}")
        source = []
        source_by_seq = {}
        for seq, raw, raw_hash in vault.execute(
            "SELECT seq,draw_json,draw_hash FROM vault_events ORDER BY seq"
        ):
            if seq != len(source) + 1 or digest(raw) != raw_hash:
                problems.append(f"vault corrompido na sequência {seq}")
                break
            item = json.loads(raw)
            event = (str(item[0]), str(item[1]), tuple(str(x) for x in item[2]))
            source.append(event)
            source_by_seq[int(seq)] = (event, raw_hash)

        if store_path:
            current = load_store_draws(store_path)
            if len(current) < len(source) or current[:len(source)] != source:
                problems.append("vault não é prefixo idêntico do banco PT-RIO atual")

        chain = {}
        prev, expected_seq = GENESIS, 1
        for seq, old_prev, raw, row_hash in ledger.execute(
            "SELECT seq,previous_hash,payload,record_hash FROM blind_chain ORDER BY seq"
        ):
            payload = json.loads(raw)
            if seq != expected_seq or old_prev != prev or digest(prev + canonical(payload)) != row_hash:
                problems.append(f"cadeia de previsões quebrada na sequência {seq}")
                break
            chain[row_hash] = payload
            prev, expected_seq = row_hash, expected_seq + 1

        prediction_rows = ledger.execute(
            "SELECT id,event_seq,draw_date,draw_time,target,predictor,k,picks,n_hist,cutoff,input_hash,"
            "simulated_at,row_hash FROM blind_predictions ORDER BY event_seq,target,predictor"
        ).fetchall()
        predictions = {}
        frozen_by_event = {}
        for row in prediction_rows:
            pid, seq, day, slot, target, predictor, k, picks_raw, n_hist, cutoff, input_hash, simulated_at, row_hash = row
            seq = int(seq)
            if seq < 1 or seq > len(source):
                problems.append(f"previsão aponta evento fora do vault: {seq}")
                continue
            event = source[seq - 1]
            prefix = source[:seq - 1]
            try:
                picks = json.loads(picks_raw)
                seed = f"{predictor}|{target}|{int(k)}|{day}|{slot}"
                expected_picks = independent_predict(prefix, target, int(k), seed)
                expected_cutoff = f"{prefix[-1][0]} {prefix[-1][1]}" if prefix else None
                if event[0] != day or event[1] != slot or simulated_at != f"{day} {slot}":
                    problems.append(f"data/hora simulada divergente no evento {seq}")
                if picks != expected_picks:
                    problems.append(f"previsão cega divergente: evento {seq} {target} {predictor}")
                if int(n_hist) != len(prefix) or cutoff != expected_cutoff or input_hash != history_hash(prefix):
                    problems.append(f"prefixo/corte divergente: evento {seq} {target} {predictor}")
                payload = {
                    "kind": "BLIND_PREDICTION", "event_seq": seq, "date": day, "slot": slot,
                    "target": target, "predictor": predictor, "k": int(k), "picks": picks,
                    "n_hist": int(n_hist), "cutoff": cutoff, "input_hash": input_hash,
                    "simulated_at": simulated_at,
                }
                if chain.get(row_hash) != payload:
                    problems.append(f"previsão não confere com a cadeia: evento {seq} {target} {predictor}")
                predictions[int(pid)] = (seq, day, slot, target, predictor, int(k), picks, row_hash)
                frozen_by_event.setdefault(seq, set()).add((target, predictor))
            except Exception as exc:
                problems.append(f"previsão inválida evento {seq} {target} {predictor}: {exc}")

        expected_pairs = {(target, predictor) for target in TARGETS for predictor in PREDICTORS}
        for seq, pairs in frozen_by_event.items():
            if pairs != expected_pairs:
                problems.append(f"evento {seq} não tem matriz completa de previsões")

        reveal_chain = {}
        prev, expected_seq = GENESIS, 1
        for seq, old_prev, raw, row_hash in reveals.execute(
            "SELECT seq,previous_hash,payload,record_hash FROM reveal_chain ORDER BY seq"
        ):
            payload = json.loads(raw)
            if seq != expected_seq or old_prev != prev or digest(prev + canonical(payload)) != row_hash:
                problems.append(f"cadeia de revelações quebrada na sequência {seq}")
                break
            reveal_chain[row_hash] = payload
            prev, expected_seq = row_hash, expected_seq + 1

        revealed_by_event = {}
        revealed_predictors = {}
        reveal_count = 0
        for row in reveals.execute(
            "SELECT event_seq,draw_date,draw_time,target,predictor,k,prediction_id,actual,hit,event_hash,row_hash "
            "FROM blind_reveals ORDER BY event_seq,target,predictor"
        ):
            seq, day, slot, target, predictor, k, pid, actual_raw, hit, event_hash, row_hash = row
            try:
                seq, pid, k = int(seq), int(pid), int(k)
                prediction = predictions.get(pid)
                truth = source_by_seq.get(seq)
                if prediction is None or truth is None:
                    problems.append(f"revelação sem previsão/vault: evento {seq} {target}")
                    continue
                event, expected_event_hash = truth
                expected_actual = groups_for(event, target)
                actual = json.loads(actual_raw)
                picks = prediction[6]
                expected_hit = int(bool(set(picks) & set(expected_actual)))
                if actual != expected_actual or int(hit) != expected_hit or event_hash != expected_event_hash:
                    problems.append(f"resultado revelado divergente: evento {seq} {target} {predictor}")
                if prediction[:6] != (seq, day, slot, target, predictor, k):
                    problems.append(f"revelação vinculada a previsão incorreta: evento {seq} {target} {predictor}")
                payload = {
                    "kind": "BLIND_REVEAL", "event_seq": seq, "date": day, "slot": slot,
                    "target": target, "predictor": predictor, "k": k,
                    "prediction_id": pid, "prediction_hash": prediction[7],
                    "actual": actual, "hit": int(hit), "event_hash": event_hash,
                }
                if reveal_chain.get(row_hash) != payload:
                    problems.append(f"revelação não confere com a cadeia: evento {seq} {target} {predictor}")
                revealed_by_event.setdefault(seq, set()).add(target)
                revealed_predictors.setdefault((seq, target), set()).add(predictor)
            except Exception as exc:
                problems.append(f"revelação inválida evento {seq} {target}: {exc}")
            reveal_count += 1

        if len(chain) != len(prediction_rows):
            problems.append("quantidade da cadeia de previsões difere do ledger")
        if len(reveal_chain) != reveal_count:
            problems.append("quantidade da cadeia de revelações difere do ledger")
        for (seq, target), predictors in revealed_predictors.items():
            if predictors != set(PREDICTORS):
                problems.append(f"revelação parcial de preditores: evento {seq} {target}")
        for seq, targets in revealed_by_event.items():
            if not targets.issubset(set(TARGETS)):
                problems.append(f"alvo desconhecido revelado no evento {seq}")
            ordered = [t for t in TARGETS if t in targets]
            if tuple(ordered) != TARGETS[:len(ordered)]:
                problems.append(f"ordem de revelação fora do protocolo no evento {seq}")
        return {
            "ok": not problems,
            "events_in_vault": len(source),
            "frozen_predictions": len(prediction_rows),
            "revealed_records": reveal_count,
            "events_frozen": len(frozen_by_event),
            "events_fully_revealed": sum(len(x) == len(TARGETS) for x in revealed_by_event.values()),
            "problems": problems,
        }
    finally:
        vault.close()
        ledger.close()
        reveals.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--store", required=True)
    p.add_argument("--vault", required=True)
    p.add_argument("--ledger", required=True)
    p.add_argument("--reveals", required=True)
    p.add_argument("--start-date", default="")
    p.add_argument("--min-hist", type=int, default=12)
    p.add_argument("--k", type=int, default=3)
    for name in ("freeze-next", "reveal-next", "verify"):
        p = sub.add_parser(name)
        p.add_argument("--vault", required=True)
        p.add_argument("--ledger", required=True)
        p.add_argument("--reveals", required=True)
        if name == "verify":
            p.add_argument("--store", help="banco oficial PT-RIO para conferir prefixo; somente leitura")
    args = parser.parse_args(argv)
    if args.cmd == "prepare":
        result = prepare(args.store, args.vault, args.ledger, args.reveals,
                         args.start_date or None, args.min_hist, args.k)
    elif args.cmd == "freeze-next":
        result = freeze_next(args.vault, args.ledger, args.reveals)
    elif args.cmd == "reveal-next":
        result = reveal_next(args.vault, args.ledger, args.reveals)
    else:
        result = verify(args.vault, args.ledger, args.reveals, args.store)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if args.cmd != "verify" or result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
