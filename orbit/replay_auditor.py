#!/usr/bin/env python3
"""Auditoria independente do replay G1-G5/X5.

Abre o ledger e o banco de origem em modo somente leitura. Reexecuta os cinco
algoritmos sem chamar o preditor do motor, usando apenas o prefixo anterior ao
evento. Confere picks, cutoff, n_hist, input_hash, actual, hit e cadeia SHA-256.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sqlite3
from pathlib import Path

TARGETS = ("G1", "G2", "G3", "G4", "G5", "X5")
PREDICTORS = ("random_v1", "freq_all_v1", "freq_recent20_v1", "gap_v1", "repeat_prev_v1")
GENESIS = "GENESIS"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def history_hash(history):
    return digest(canonical(history))


def group_from_milhar(milhar):
    if len(str(milhar)) != 4 or not str(milhar).isdigit():
        raise ValueError("milhar inválida no snapshot")
    d = int(str(milhar)[-2:])
    return 25 if d == 0 else (d - 1) // 4 + 1


def groups_for(draw, target):
    prizes = [group_from_milhar(x) for x in draw[2]]
    if target == "X5":
        return sorted(set(prizes))
    if target in TARGETS[:5]:
        return [prizes[int(target[1:]) - 1]]
    raise ValueError("alvo desconhecido: " + str(target))


def independent_predict(history, target, k, seed):
    """Implementação deliberadamente independente de runtime.ptrio_lab_x5.predict."""
    if not history or not 1 <= int(k) <= 24:
        raise ValueError("prefixo ou quantidade inválida")
    counts = {g: 0 for g in range(1, 26)}
    last_seen = {g: None for g in range(1, 26)}

    def event_groups(event):
        vals = [group_from_milhar(x) for x in event[2]]
        return sorted(set(vals)) if target == "X5" else [vals[int(target[1:]) - 1]]

    for pos, event in enumerate(history):
        for group in event_groups(event):
            counts[group] += 1
            last_seen[group] = pos

    if seed.startswith("random_v1|"):
        rng = random.Random(int(hashlib.sha256(seed.encode("utf-8")).hexdigest(), 16))
        return sorted(rng.sample(list(range(1, 26)), int(k)))

    if seed.startswith("freq_all_v1|"):
        ranked = sorted(range(1, 26), key=lambda group: (-counts[group], group))
        return sorted(ranked[:int(k)])

    if seed.startswith("freq_recent20_v1|"):
        recent_counts = {g: 0 for g in range(1, 26)}
        for event in history[-20:]:
            for group in event_groups(event):
                recent_counts[group] += 1
        ranked = sorted(range(1, 26), key=lambda group: (-recent_counts[group], group))
        return sorted(ranked[:int(k)])

    if seed.startswith("gap_v1|"):
        gaps = {
            group: (len(history) - last_seen[group] if last_seen[group] is not None else len(history) + 1)
            for group in range(1, 26)
        }
        ranked = sorted(range(1, 26), key=lambda group: (-gaps[group], group))
        return sorted(ranked[:int(k)])

    if seed.startswith("repeat_prev_v1|"):
        chosen = []
        for group in event_groups(history[-1]):
            if group not in chosen:
                chosen.append(group)
        ranked = sorted(range(1, 26), key=lambda group: (-counts[group], group))
        for group in ranked:
            if len(chosen) >= int(k):
                break
            if group not in chosen:
                chosen.append(group)
        return sorted(chosen[:int(k)])

    raise ValueError("estratégia desconhecida: " + str(seed))


def load_store_draws(store_path):
    con = sqlite3.connect(f"file:{Path(store_path).resolve()}?mode=ro", uri=True)
    try:
        columns = {row[1] for row in con.execute("PRAGMA table_info(v_clean_results)")}
        banca_filter = "WHERE banca='PT-RIO' " if "banca" in columns else ""
        rows = con.execute(
            "SELECT draw_date,draw_time,position,milhar,grupo FROM v_clean_results "
            + banca_filter + "ORDER BY draw_date,draw_time,position,id"
        ).fetchall()
    finally:
        con.close()
    grouped = {}
    for day, slot, position, milhar, informed_group in rows:
        group = int(informed_group) if informed_group is not None else None
        grouped.setdefault((str(day), str(slot)), {}).setdefault(int(position), set()).add(
            (str(milhar), group)
        )
    draws = []
    for (day, slot), positions in sorted(grouped.items()):
        if sorted(positions) != [1, 2, 3, 4, 5]:
            continue
        if any(len(positions[p]) != 1 for p in range(1, 6)):
            continue
        prizes = []
        valid = True
        for p in range(1, 6):
            milhar, informed_group = next(iter(positions[p]))
            try:
                derived_group = group_from_milhar(milhar)
            except (TypeError, ValueError):
                valid = False
                break
            if informed_group != derived_group:
                valid = False
                break
            prizes.append(milhar)
        if valid:
            draws.append((day, slot, tuple(prizes)))
    return draws


def audit(ledger_path, store_path=None):
    ledger = Path(ledger_path).resolve()
    con = sqlite3.connect(f"file:{ledger}?mode=ro", uri=True)
    problems = []
    counts = {"backtest": 0, "live_predictions": 0, "live_outcomes": 0, "source_events": 0}
    try:
        if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            problems.append("integrity_check do ledger falhou")

        source = []
        source_index = {}
        source_by_key = {}
        for idx, raw, expected_hash in con.execute(
            "SELECT idx,draw_json,draw_hash FROM x5_source_events ORDER BY idx"
        ):
            if idx != len(source) + 1:
                problems.append(f"índice de snapshot fora de sequência: {idx}")
                break
            if digest(raw) != expected_hash:
                problems.append(f"hash do evento-fonte divergente: índice {idx}")
                break
            try:
                obj = json.loads(raw)
                if len(obj) != 3 or len(obj[2]) != 5:
                    raise ValueError("estrutura inválida")
                event = (str(obj[0]), str(obj[1]), tuple(str(x) for x in obj[2]))
                for milhar in event[2]:
                    group_from_milhar(milhar)
            except Exception as exc:
                problems.append(f"evento-fonte inválido no índice {idx}: {exc}")
                break
            key = (event[0], event[1])
            if key in source_by_key:
                problems.append(f"evento duplicado no snapshot: {key}")
                break
            source_index[key] = len(source)
            source_by_key[key] = event
            source.append(event)
        counts["source_events"] = len(source)

        if store_path:
            current = load_store_draws(store_path)
            if len(current) < len(source) or current[:len(source)] != source:
                problems.append("snapshot do ledger não é prefixo idêntico do banco de origem atual")

        chain = {}
        previous, expected_seq = GENESIS, 1
        for seq, prev_hash, raw_payload, row_hash in con.execute(
            "SELECT seq,previous_hash,payload,record_hash FROM x5_chain ORDER BY seq"
        ):
            try:
                payload = json.loads(raw_payload)
            except Exception:
                problems.append(f"payload da cadeia inválido na sequência {seq}")
                break
            expected_hash = digest(previous + canonical(payload))
            if seq != expected_seq or prev_hash != previous or row_hash != expected_hash:
                problems.append(f"cadeia SHA-256 divergente na sequência {seq}")
                break
            if row_hash in chain:
                problems.append(f"hash repetido na cadeia na sequência {seq}")
                break
            chain[row_hash] = payload
            previous, expected_seq = row_hash, expected_seq + 1

        def check_chain(row_hash, payload, label):
            if chain.get(row_hash) != payload:
                problems.append(label + ": payload não confere com a cadeia")

        for row in con.execute(
            "SELECT predictor,target,k,draw_date,draw_slot,picks,actual,hit,n_hist,cutoff,input_hash,row_hash "
            "FROM x5_predictions ORDER BY draw_date,draw_slot,target,predictor"
        ):
            predictor, target, k, day, slot, picks_raw, actual_raw, hit, n_hist, cutoff, input_hash, row_hash = row
            key = (str(day), str(slot))
            idx = source_index.get(key)
            if idx is None or idx < 1:
                problems.append(f"BACKTEST sem prefixo-fonte: {key} {target}")
                continue
            history, event = source[:idx], source[idx]
            seed = f"{predictor}|{target}|{int(k)}|{day}|{slot}"
            try:
                picks, actual = json.loads(picks_raw), json.loads(actual_raw)
                expected_picks = independent_predict(history, target, int(k), seed)
                expected_actual = groups_for(event, target)
                expected_cutoff = f"{history[-1][0]} {history[-1][1]}"
                expected_input_hash = history_hash(history)
                if picks != expected_picks:
                    problems.append(f"BACKTEST previsão não reproduzida: {key} {target} {predictor}")
                if int(n_hist) != idx or cutoff != expected_cutoff or input_hash != expected_input_hash:
                    problems.append(f"BACKTEST corte/prefixo divergente: {key} {target} {predictor}")
                expected_hit = int(bool(set(expected_picks) & set(expected_actual)))
                if actual != expected_actual or int(hit) != expected_hit:
                    problems.append(f"BACKTEST resultado/acerto divergente: {key} {target} {predictor}")
                payload = {
                    "kind": "BACKTEST", "predictor": predictor, "target": target, "k": int(k),
                    "date": day, "slot": slot, "picks": picks, "actual": actual,
                    "hit": int(hit), "n_hist": int(n_hist), "cutoff": cutoff, "input_hash": input_hash,
                }
                check_chain(row_hash, payload, f"BACKTEST {key} {target} {predictor}")
            except Exception as exc:
                problems.append(f"BACKTEST inválido {key} {target} {predictor}: {exc}")
            counts["backtest"] += 1

        live_by_id = {}
        for row in con.execute(
            "SELECT id,predictor,target,k,draw_date,draw_slot,picks,n_hist,cutoff,input_hash,row_hash "
            "FROM x5_live_predictions ORDER BY draw_date,draw_slot,target,predictor"
        ):
            pid, predictor, target, k, day, slot, picks_raw, n_hist, cutoff, input_hash, row_hash = row
            key = (str(day), str(slot))
            history = [event for event in source if (event[0], event[1]) < key]
            seed = f"{predictor}|{target}|{int(k)}|{day}|{slot}"
            try:
                picks = json.loads(picks_raw)
                expected_picks = independent_predict(history, target, int(k), seed)
                expected_cutoff = f"{history[-1][0]} {history[-1][1]}" if history else None
                if not history or picks != expected_picks:
                    problems.append(f"LIVE previsão/prefixo não reproduzido: {key} {target} {predictor}")
                if int(n_hist) != len(history) or cutoff != expected_cutoff or input_hash != history_hash(history):
                    problems.append(f"LIVE corte/prefixo divergente: {key} {target} {predictor}")
                payload = {
                    "kind": "LIVE_PREDICTION", "predictor": predictor, "target": target,
                    "k": int(k), "date": day, "slot": slot, "picks": picks,
                    "n_hist": int(n_hist), "cutoff": cutoff, "input_hash": input_hash,
                }
                check_chain(row_hash, payload, f"LIVE {key} {target} {predictor}")
                live_by_id[pid] = (predictor, target, day, slot, picks)
            except Exception as exc:
                problems.append(f"LIVE inválido {key} {target} {predictor}: {exc}")
            counts["live_predictions"] += 1

        for pid, target, day, slot, actual_raw, hit, score_hash in con.execute(
            "SELECT o.prediction_id,p.target,p.draw_date,p.draw_slot,o.actual,o.hit,o.score_hash "
            "FROM x5_live_outcomes o JOIN x5_live_predictions p ON p.id=o.prediction_id"
        ):
            event = source_by_key.get((str(day), str(slot)))
            try:
                actual = json.loads(actual_raw)
                expected = groups_for(event, target) if event else None
                picks = live_by_id.get(pid, (None, None, None, None, []))[4]
                expected_hit = int(bool(set(picks) & set(expected))) if expected is not None else None
                if expected is None or actual != expected or int(hit) != expected_hit:
                    problems.append(f"LIVE outcome divergente: {day} {slot} {target}")
                payload = {
                    "kind": "LIVE_OUTCOME", "prediction_id": int(pid), "target": target,
                    "date": day, "slot": slot, "actual": actual, "hit": int(hit),
                }
                check_chain(score_hash, payload, f"LIVE outcome {day} {slot} {target}")
            except Exception as exc:
                problems.append(f"LIVE outcome inválido {day} {slot} {target}: {exc}")
            counts["live_outcomes"] += 1

        records = sum(counts[key] for key in ("backtest", "live_predictions", "live_outcomes"))
        if records != len(chain):
            problems.append(f"registros de negócio ({records}) diferem da cadeia ({len(chain)})")
    finally:
        con.close()

    return {"ok": not problems, "counts": counts, "problems": problems}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, help="banco do ledger X5")
    parser.add_argument("--store", help="banco oficial de origem; somente leitura")
    args = parser.parse_args(argv)
    result = audit(args.db, args.store)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
