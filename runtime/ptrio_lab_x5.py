"""Motor X5: replay historico walk-forward para G1..G5 e X5 (agregado).

Banco separado de lab.db: nao altera nem apaga o livro-razao LIVE V1.
Cada previsao e gerada apenas com sorteios anteriores ao alvo; o resultado
real so e usado depois para pontuar. Execucao idempotente e cadeia SHA-256.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sqlite3
from datetime import datetime
from pathlib import Path

TARGETS = ("G1", "G2", "G3", "G4", "G5", "X5")
PREDICTORS = ("random_v1", "freq_all_v1", "freq_recent20_v1", "gap_v1", "repeat_prev_v1")
DEFAULT_K = 3
MIN_HIST = 12
GENESIS = "GENESIS"


def group_of(milhar: str) -> int:
    d = int(str(milhar)[-2:])
    return 25 if d == 0 else (d - 1) // 4 + 1


def target_groups(draw, target):
    groups = [group_of(m) for m in draw[2]]
    if target == "X5":
        return sorted(set(groups))
    if target in TARGETS[:5]:
        return [groups[int(target[1:]) - 1]]
    raise ValueError(f"alvo invalido: {target}")


def _top(scores, k):
    return sorted(sorted(range(1, 26), key=lambda g: (-scores[g], g))[:k])


def predict(hist, target, k, seed):
    if not 1 <= k <= 24:
        raise ValueError("k deve estar entre 1 e 24")
    if len(hist) < 1:
        raise ValueError("historico vazio")
    counts = [0] * 26
    last = [-1] * 26
    for i, draw in enumerate(hist):
        for g in target_groups(draw, target):
            counts[g] += 1
            last[g] = i
    if seed.startswith("random_v1|"):
        rng = random.Random(int(hashlib.sha256(seed.encode()).hexdigest(), 16))
        return sorted(rng.sample(range(1, 26), k))
    if seed.startswith("freq_all_v1|"):
        return _top(counts, k)
    if seed.startswith("freq_recent20_v1|"):
        recent = [0] * 26
        for draw in hist[-20:]:
            for g in target_groups(draw, target):
                recent[g] += 1
        return _top(recent, k)
    if seed.startswith("gap_v1|"):
        return _top({g: (len(hist) - last[g] if last[g] >= 0 else len(hist) + 1)
                     for g in range(1, 26)}, k)
    if seed.startswith("repeat_prev_v1|"):
        chosen = []
        for g in target_groups(hist[-1], target):
            if g not in chosen:
                chosen.append(g)
        for g in sorted(range(1, 26), key=lambda x: (-counts[x], x)):
            if len(chosen) >= k:
                break
            if g not in chosen:
                chosen.append(g)
        return sorted(chosen[:k])
    raise ValueError("estrategia desconhecida")


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _chain(previous, payload):
    return hashlib.sha256((previous + _canonical(payload)).encode()).hexdigest()


def _history_hash(hist):
    return hashlib.sha256(_canonical(hist).encode()).hexdigest()


def load_clean_draws(store_db):
    """Carrega apenas sorteios completos e inequivocos, em ordem cronologica."""
    con = sqlite3.connect(f"file:{store_db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        columns = {row[1] for row in con.execute("PRAGMA table_info(v_clean_results)")}
        banca_filter = "WHERE banca='PT-RIO' " if "banca" in columns else ""
        rows = con.execute(
            "SELECT draw_date d, draw_time t, position p, milhar m, grupo g FROM v_clean_results "
            + banca_filter + "ORDER BY draw_date, draw_time, position, id"
        )
        grouped = {}
        for row in rows:
            group = int(row["g"]) if row["g"] is not None else None
            grouped.setdefault((row["d"], row["t"]), {}).setdefault(int(row["p"]), set()).add(
                (str(row["m"]), group)
            )
    finally:
        con.close()
    draws, skipped = [], 0
    for (day, slot), positions in sorted(grouped.items()):
        valid = sorted(positions) == [1, 2, 3, 4, 5] and all(
            len(positions[p]) == 1 for p in range(1, 6)
        )
        prizes = []
        if valid:
            for p in range(1, 6):
                milhar, informed_group = next(iter(positions[p]))
                try:
                    derived_group = group_of(milhar)
                except (TypeError, ValueError):
                    valid = False
                    break
                if informed_group != derived_group:
                    valid = False
                    break
                prizes.append(milhar)
        if valid:
            draws.append((day, slot, tuple(prizes)))
        else:
            skipped += 1
    return draws, skipped


def _schema(con):
    con.executescript("""
    CREATE TABLE IF NOT EXISTS x5_meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS x5_runs(
      id INTEGER PRIMARY KEY, started_at TEXT NOT NULL, source_hash TEXT NOT NULL,
      draw_count INTEGER NOT NULL, skipped_count INTEGER NOT NULL, k INTEGER NOT NULL,
      min_hist INTEGER NOT NULL, inserted INTEGER NOT NULL
    );
    CREATE TABLE IF NOT EXISTS x5_predictions(
      id INTEGER PRIMARY KEY, run_id INTEGER NOT NULL REFERENCES x5_runs(id),
      predictor TEXT NOT NULL, target TEXT NOT NULL CHECK(target IN('G1','G2','G3','G4','G5','X5')),
      k INTEGER NOT NULL, draw_date TEXT NOT NULL, draw_slot TEXT NOT NULL,
      picks TEXT NOT NULL, actual TEXT NOT NULL, hit INTEGER NOT NULL CHECK(hit IN(0,1)),
      n_hist INTEGER NOT NULL, cutoff TEXT NOT NULL, input_hash TEXT NOT NULL,
      row_hash TEXT NOT NULL, UNIQUE(predictor,target,k,draw_date,draw_slot)
    );
    CREATE TABLE IF NOT EXISTS x5_source_events(
      idx INTEGER PRIMARY KEY, draw_json TEXT NOT NULL, draw_hash TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS x5_live_predictions(
      id INTEGER PRIMARY KEY, predictor TEXT NOT NULL, target TEXT NOT NULL
        CHECK(target IN('G2','G3','G4','G5')),
      k INTEGER NOT NULL, draw_date TEXT NOT NULL, draw_slot TEXT NOT NULL,
      picks TEXT NOT NULL, n_hist INTEGER NOT NULL, cutoff TEXT NOT NULL,
      input_hash TEXT NOT NULL, created_at TEXT NOT NULL, row_hash TEXT NOT NULL,
      UNIQUE(predictor,target,k,draw_date,draw_slot)
    );
    CREATE TABLE IF NOT EXISTS x5_live_outcomes(
      prediction_id INTEGER PRIMARY KEY REFERENCES x5_live_predictions(id),
      actual TEXT NOT NULL, hit INTEGER NOT NULL CHECK(hit IN(0,1)),
      scored_at TEXT NOT NULL, score_hash TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS x5_chain(
      seq INTEGER PRIMARY KEY, previous_hash TEXT NOT NULL, payload TEXT NOT NULL, record_hash TEXT NOT NULL
    );
    CREATE TRIGGER IF NOT EXISTS x5_predictions_no_update BEFORE UPDATE ON x5_predictions
      BEGIN SELECT RAISE(ABORT,'X5 append-only'); END;
    CREATE TRIGGER IF NOT EXISTS x5_predictions_no_delete BEFORE DELETE ON x5_predictions
      BEGIN SELECT RAISE(ABORT,'X5 append-only'); END;
    CREATE TRIGGER IF NOT EXISTS x5_source_no_update BEFORE UPDATE ON x5_source_events
      BEGIN SELECT RAISE(ABORT,'X5 source append-only'); END;
    CREATE TRIGGER IF NOT EXISTS x5_source_no_delete BEFORE DELETE ON x5_source_events
      BEGIN SELECT RAISE(ABORT,'X5 source append-only'); END;
    CREATE TRIGGER IF NOT EXISTS x5_live_predictions_no_update BEFORE UPDATE ON x5_live_predictions
      BEGIN SELECT RAISE(ABORT,'X5 live predictions append-only'); END;
    CREATE TRIGGER IF NOT EXISTS x5_live_predictions_no_delete BEFORE DELETE ON x5_live_predictions
      BEGIN SELECT RAISE(ABORT,'X5 live predictions append-only'); END;
    CREATE TRIGGER IF NOT EXISTS x5_live_outcomes_no_update BEFORE UPDATE ON x5_live_outcomes
      BEGIN SELECT RAISE(ABORT,'X5 live outcomes append-only'); END;
    CREATE TRIGGER IF NOT EXISTS x5_live_outcomes_no_delete BEFORE DELETE ON x5_live_outcomes
      BEGIN SELECT RAISE(ABORT,'X5 live outcomes append-only'); END;
    CREATE TRIGGER IF NOT EXISTS x5_chain_no_update BEFORE UPDATE ON x5_chain
      BEGIN SELECT RAISE(ABORT,'X5 chain append-only'); END;
    CREATE TRIGGER IF NOT EXISTS x5_chain_no_delete BEFORE DELETE ON x5_chain
      BEGIN SELECT RAISE(ABORT,'X5 chain append-only'); END;
    """)


class X5Replay:
    def __init__(self, db_path):
        self.db = Path(db_path)

    def initialize(self):
        self.db.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(self.db)
        try:
            _schema(con)
            con.commit()
        finally:
            con.close()

    def _append_chain(self, con, payload):
        previous = con.execute("SELECT record_hash FROM x5_chain ORDER BY seq DESC LIMIT 1").fetchone()
        prev_hash = previous[0] if previous else GENESIS
        seq = con.execute("SELECT COALESCE(MAX(seq),0)+1 FROM x5_chain").fetchone()[0]
        record_hash = _chain(prev_hash, payload)
        con.execute("INSERT INTO x5_chain(seq,previous_hash,payload,record_hash) VALUES(?,?,?,?)",
                    (seq, prev_hash, _canonical(payload), record_hash))
        return record_hash

    def run(self, store_db, k=DEFAULT_K, min_hist=MIN_HIST, start_date=None):
        """Backfill walk-forward; só aceita crescimento que preserve todo o prefixo já auditado."""
        if not 1 <= k <= 24 or min_hist < 1:
            raise ValueError("parametros invalidos")
        if start_date:
            datetime.strptime(start_date, "%Y-%m-%d")
        draws, skipped = load_clean_draws(store_db)
        if len(draws) <= min_hist:
            raise ValueError(f"historico insuficiente: {len(draws)} sorteios completos")
        source_hash = _history_hash(draws)
        con = sqlite3.connect(self.db, timeout=60)
        inserted = 0
        try:
            con.execute("PRAGMA foreign_keys=ON")
            _schema(con)
            con.execute("BEGIN IMMEDIATE")
            prior = con.execute("SELECT value FROM x5_meta WHERE key='source_hash'").fetchone()
            prior_start = con.execute("SELECT value FROM x5_meta WHERE key='start_date'").fetchone()
            chosen_start = start_date or (prior_start[0] if prior_start else "")
            if prior_start and prior_start[0] != chosen_start:
                raise RuntimeError("data inicial do replay mudou; requer revisão explícita")
            old_source = [json.loads(r[0]) for r in con.execute(
                "SELECT draw_json FROM x5_source_events ORDER BY idx"
            )]
            if old_source:
                if len(old_source) > len(draws) or old_source != [[x[0], x[1], list(x[2])] for x in draws[:len(old_source)]]:
                    raise RuntimeError("historico anterior foi alterado; backfill interrompido para proteger o ledger")
            elif prior and prior[0] != source_hash:
                raise RuntimeError("banco X5 sem snapshot de origem e histórico divergente; requer revisão manual")
            old_count = len(old_source)
            run_id = con.execute(
                "INSERT INTO x5_runs(started_at,source_hash,draw_count,skipped_count,k,min_hist,inserted) "
                "VALUES(?,?,?,?,?,?,0)",
                (datetime.now().astimezone().isoformat(timespec="seconds"), source_hash, len(draws), skipped, k, min_hist)
            ).lastrowid
            for idx in range(old_count, len(draws)):
                draw_json = _canonical(list(draws[idx]))
                con.execute("INSERT INTO x5_source_events(idx,draw_json,draw_hash) VALUES(?,?,?)",
                            (idx + 1, draw_json, hashlib.sha256(draw_json.encode()).hexdigest()))
            existing = {(r[0], r[1], r[2], r[3], r[4]) for r in con.execute(
                "SELECT predictor,target,k,draw_date,draw_slot FROM x5_predictions"
            )}
            for i in range(min_hist, len(draws)):
                draw = draws[i]
                if chosen_start and draw[0] < chosen_start:
                    continue
                hist = draws[:i]
                cutoff = f"{hist[-1][0]} {hist[-1][1]}"
                input_hash = _history_hash(hist)
                for predictor in PREDICTORS:
                    for target in TARGETS:
                        key = (predictor, target, k, draw[0], draw[1])
                        if key in existing:
                            continue
                        seed = f"{predictor}|{target}|{k}|{draw[0]}|{draw[1]}"
                        picks = predict(hist, target, k, seed)
                        actual = target_groups(draw, target)
                        hit = int(bool(set(picks) & set(actual)))
                        payload = {
                            "kind": "BACKTEST", "predictor": predictor, "target": target, "k": k,
                            "date": draw[0], "slot": draw[1], "picks": picks,
                            "actual": actual, "hit": hit, "n_hist": i,
                            "cutoff": cutoff, "input_hash": input_hash,
                        }
                        row_hash = self._append_chain(con, payload)
                        con.execute(
                            "INSERT INTO x5_predictions(run_id,predictor,target,k,draw_date,draw_slot,picks,actual,hit,"
                            "n_hist,cutoff,input_hash,row_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (run_id, predictor, target, k, draw[0], draw[1], _canonical(picks),
                             _canonical(actual), hit, i, cutoff, input_hash, row_hash)
                        )
                        existing.add(key)
                        inserted += 1
            con.execute("UPDATE x5_runs SET inserted=? WHERE id=?", (inserted, run_id))
            con.execute("INSERT INTO x5_meta(key,value) VALUES('source_hash',?) "
                        "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (source_hash,))
            con.execute("INSERT INTO x5_meta(key,value) VALUES('source_count',?) "
                        "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(len(draws)),))
            con.execute("INSERT INTO x5_meta(key,value) VALUES('start_date',?) "
                        "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (chosen_start,))
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()
        return {"inserted": inserted, "draws": len(draws), "skipped": skipped,
                "start_date": chosen_start or (draws[min_hist][0] if len(draws) > min_hist else None),
                "targets": list(TARGETS), "predictors": len(PREDICTORS), "k": k}

    def forecast_live(self, store_db, draw_date, slots, k=DEFAULT_K, min_hist=MIN_HIST):
        """Registra previsões ao vivo somente para G2..G5; G1 e X5 continuam no ledger LIVE V1."""
        if not 1 <= k <= 24 or min_hist < 1:
            raise ValueError("parametros invalidos")
        draws, _ = load_clean_draws(store_db)
        existing_draws = {(d[0], d[1]) for d in draws}
        con = sqlite3.connect(self.db, timeout=30)
        inserted = 0
        skipped = []
        try:
            con.execute("PRAGMA foreign_keys=ON")
            _schema(con)
            con.execute("BEGIN IMMEDIATE")
            existing = {(r[0], r[1], r[2], r[3], r[4]) for r in con.execute(
                "SELECT predictor,target,k,draw_date,draw_slot FROM x5_live_predictions"
            )}
            for slot in sorted(set(str(x) for x in slots)):
                if (draw_date, slot) in existing_draws:
                    skipped.append(f"{draw_date} {slot}: resultado já observado")
                    continue
                hist = [d for d in draws if (d[0], d[1]) < (draw_date, slot)]
                if len(hist) < min_hist:
                    skipped.append(f"{draw_date} {slot}: histórico insuficiente")
                    continue
                cutoff = f"{hist[-1][0]} {hist[-1][1]}"
                input_hash = _history_hash(hist)
                for target in ("G2", "G3", "G4", "G5"):
                    for predictor in PREDICTORS:
                        key = (predictor, target, k, draw_date, slot)
                        if key in existing:
                            continue
                        seed = f"{predictor}|{target}|{k}|{draw_date}|{slot}"
                        picks = predict(hist, target, k, seed)
                        payload = {
                            "kind": "LIVE_PREDICTION", "predictor": predictor, "target": target,
                            "k": k, "date": draw_date, "slot": slot, "picks": picks,
                            "n_hist": len(hist), "cutoff": cutoff, "input_hash": input_hash,
                        }
                        row_hash = self._append_chain(con, payload)
                        con.execute(
                            "INSERT INTO x5_live_predictions(predictor,target,k,draw_date,draw_slot,picks,n_hist,"
                            "cutoff,input_hash,created_at,row_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                            (predictor, target, k, draw_date, slot, _canonical(picks), len(hist),
                             cutoff, input_hash, datetime.now().astimezone().isoformat(timespec="seconds"), row_hash)
                        )
                        existing.add(key)
                        inserted += 1
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()
        return {"inserted": inserted, "slots": sorted(set(slots)), "skipped": skipped}

    def score_live(self, store_db):
        """Pontua previsões G2..G5 quando o sorteio completo chega; não altera a previsão."""
        draws, _ = load_clean_draws(store_db)
        actual_by_slot = {(d[0], d[1]): d for d in draws}
        con = sqlite3.connect(self.db, timeout=30)
        scored = 0
        try:
            con.execute("PRAGMA foreign_keys=ON")
            con.execute("BEGIN IMMEDIATE")
            rows = con.execute(
                "SELECT p.id,p.predictor,p.target,p.draw_date,p.draw_slot,p.picks "
                "FROM x5_live_predictions p LEFT JOIN x5_live_outcomes o ON o.prediction_id=p.id "
                "WHERE o.prediction_id IS NULL ORDER BY p.draw_date,p.draw_slot,p.id"
            ).fetchall()
            for pid, predictor, target, day, slot, picks_json in rows:
                draw = actual_by_slot.get((day, slot))
                if draw is None:
                    continue
                actual = target_groups(draw, target)
                hit = int(bool(set(json.loads(picks_json)) & set(actual)))
                payload = {"kind": "LIVE_OUTCOME", "prediction_id": pid, "target": target,
                           "date": day, "slot": slot, "actual": actual, "hit": hit}
                score_hash = self._append_chain(con, payload)
                con.execute(
                    "INSERT INTO x5_live_outcomes(prediction_id,actual,hit,scored_at,score_hash) VALUES(?,?,?,?,?)",
                    (pid, _canonical(actual), hit, datetime.now().astimezone().isoformat(timespec="seconds"), score_hash)
                )
                scored += 1
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()
        return {"scored": scored}


    def verify(self):
        """Audita cadeia, vínculo de cada linha, snapshot, prefixos temporais e pontuação."""
        con = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)
        problems = []
        try:
            if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                problems.append("integrity_check falhou")

            prev, seq = GENESIS, 1
            chain_records = {}
            for n, old_prev, payload_json, record_hash in con.execute(
                "SELECT seq,previous_hash,payload,record_hash FROM x5_chain ORDER BY seq"
            ):
                try:
                    obj = json.loads(payload_json)
                except (TypeError, ValueError, json.JSONDecodeError):
                    problems.append(f"payload inválido na sequência {n}")
                    break
                if n != seq or old_prev != prev or _chain(prev, obj) != record_hash:
                    problems.append(f"cadeia quebrada na sequência {n}")
                    break
                if record_hash in chain_records:
                    problems.append(f"hash de cadeia duplicado na sequência {n}")
                    break
                chain_records[record_hash] = obj
                prev, seq = record_hash, seq + 1

            source_draws = []
            source_by_slot = {}
            source_index = {}
            for idx, draw_json, draw_hash in con.execute(
                "SELECT idx,draw_json,draw_hash FROM x5_source_events ORDER BY idx"
            ):
                if idx != len(source_draws) + 1:
                    problems.append(f"índice de snapshot fora de sequência: {idx}")
                    break
                if hashlib.sha256(draw_json.encode()).hexdigest() != draw_hash:
                    problems.append(f"snapshot da fonte divergente no índice {idx}")
                    break
                try:
                    item = json.loads(draw_json)
                    if len(item) != 3 or len(item[2]) != 5:
                        raise ValueError("formato de sorteio inválido")
                    draw = (str(item[0]), str(item[1]), tuple(str(x) for x in item[2]))
                except (TypeError, ValueError, json.JSONDecodeError):
                    problems.append(f"formato de snapshot inválido no índice {idx}")
                    break
                key = (draw[0], draw[1])
                if key in source_by_slot:
                    problems.append(f"sorteio duplicado no snapshot: {key}")
                    break
                source_index[key] = len(source_draws)
                source_by_slot[key] = draw
                source_draws.append(draw)

            prefix_hashes = {}
            def prefix_for(index):
                if index not in prefix_hashes:
                    prefix_hashes[index] = _history_hash(source_draws[:index])
                return prefix_hashes[index]

            def check_chain_row(row_hash, payload, label):
                if chain_records.get(row_hash) != payload:
                    problems.append(f"{label}: conteúdo da linha não corresponde ao registro encadeado")

            # Backtest: valida dados observados, hit e prefixo estritamente anterior.
            for row in con.execute(
                "SELECT predictor,target,k,draw_date,draw_slot,picks,actual,hit,n_hist,cutoff,input_hash,row_hash "
                "FROM x5_predictions ORDER BY draw_date,draw_slot,target,predictor"
            ):
                predictor,target,k,day,slot,picks_json,actual_json,hit,n_hist,cutoff,input_hash,row_hash = row
                key = (str(day), str(slot))
                idx = source_index.get(key)
                if idx is None or idx < 1:
                    problems.append(f"BACKTEST sem sorteio-fonte ou prefixo: {key}")
                    continue
                hist = source_draws[:idx]
                draw = source_by_slot[key]
                try:
                    picks = json.loads(picks_json)
                    actual = json.loads(actual_json)
                    expected_actual = target_groups(draw, target)
                    expected_cutoff = f"{hist[-1][0]} {hist[-1][1]}"
                    if int(n_hist) != idx or cutoff != expected_cutoff or input_hash != prefix_for(idx):
                        problems.append(f"BACKTEST com corte/histórico divergente: {key} {target}")
                    if actual != expected_actual or int(hit) != int(bool(set(picks) & set(expected_actual))):
                        problems.append(f"BACKTEST com resultado/acerto divergente: {key} {target}")
                    if len(picks) != int(k) or len(set(picks)) != len(picks) or any(int(g) not in range(1,26) for g in picks):
                        problems.append(f"BACKTEST com grupos previstos inválidos: {key} {target}")
                    payload = {
                        "kind": "BACKTEST", "predictor": predictor, "target": target, "k": int(k),
                        "date": day, "slot": slot, "picks": picks, "actual": actual,
                        "hit": int(hit), "n_hist": int(n_hist), "cutoff": cutoff,
                        "input_hash": input_hash,
                    }
                    check_chain_row(row_hash, payload, f"BACKTEST {key} {target}")
                except (TypeError, ValueError, json.JSONDecodeError):
                    problems.append(f"BACKTEST com JSON/campos inválidos: {key} {target}")

            # LIVE: valida que o histórico usado termina antes do horário-alvo.
            live_by_id = {}
            for row in con.execute(
                "SELECT id,predictor,target,k,draw_date,draw_slot,picks,n_hist,cutoff,input_hash,row_hash "
                "FROM x5_live_predictions ORDER BY draw_date,draw_slot,target,predictor"
            ):
                pid,predictor,target,k,day,slot,picks_json,n_hist,cutoff,input_hash,row_hash = row
                key = (str(day), str(slot))
                hist = [d for d in source_draws if (d[0], d[1]) < key]
                try:
                    picks = json.loads(picks_json)
                    expected_cutoff = f"{hist[-1][0]} {hist[-1][1]}" if hist else None
                    if not hist or int(n_hist) != len(hist) or cutoff != expected_cutoff or input_hash != _history_hash(hist):
                        problems.append(f"LIVE com corte/histórico divergente: {key} {target}")
                    if len(picks) != int(k) or len(set(picks)) != len(picks) or any(int(g) not in range(1,26) for g in picks):
                        problems.append(f"LIVE com grupos previstos inválidos: {key} {target}")
                    payload = {
                        "kind": "LIVE_PREDICTION", "predictor": predictor, "target": target,
                        "k": int(k), "date": day, "slot": slot, "picks": picks,
                        "n_hist": int(n_hist), "cutoff": cutoff, "input_hash": input_hash,
                    }
                    check_chain_row(row_hash, payload, f"LIVE {key} {target}")
                    live_by_id[pid] = (predictor,target,day,slot,picks)
                except (TypeError, ValueError, json.JSONDecodeError):
                    problems.append(f"LIVE com JSON/campos inválidos: {key} {target}")

            # Pontuação LIVE: resultado real deve coincidir com a posição solicitada.
            for pid,target,day,slot,actual_json,hit,score_hash in con.execute(
                "SELECT o.prediction_id,p.target,p.draw_date,p.draw_slot,o.actual,o.hit,o.score_hash "
                "FROM x5_live_outcomes o JOIN x5_live_predictions p ON p.id=o.prediction_id"
            ):
                draw = source_by_slot.get((str(day),str(slot)))
                try:
                    actual = json.loads(actual_json)
                    expected = target_groups(draw,target) if draw else None
                    picks = live_by_id.get(pid,(None,None,None,None,[]))[4]
                    if expected is None or actual != expected or int(hit) != int(bool(set(picks) & set(expected))):
                        problems.append(f"resultado LIVE divergente: {day} {slot} {target}")
                    payload = {
                        "kind": "LIVE_OUTCOME", "prediction_id": int(pid), "target": target,
                        "date": day, "slot": slot, "actual": actual, "hit": int(hit),
                    }
                    check_chain_row(score_hash,payload,f"resultado LIVE {day} {slot} {target}")
                except (TypeError, ValueError, json.JSONDecodeError):
                    problems.append(f"resultado LIVE inválido: {day} {slot} {target}")

            chain_count = con.execute("SELECT COUNT(*) FROM x5_chain").fetchone()[0]
            record_count = sum(
                con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                for table in ("x5_predictions","x5_live_predictions","x5_live_outcomes")
            )
            if chain_count != record_count:
                problems.append("quantidade de registros difere da cadeia")
            if len(chain_records) != chain_count:
                problems.append("quantidade de hashes únicos difere da cadeia")

            for table, keys in (
                ("x5_predictions","predictor,target,k,draw_date,draw_slot"),
                ("x5_live_predictions","predictor,target,k,draw_date,draw_slot"),
            ):
                dup = con.execute(
                    f"SELECT COUNT(*) FROM (SELECT {keys},COUNT(*) n FROM {table} GROUP BY {keys} HAVING n>1)"
                ).fetchone()[0]
                if dup:
                    problems.append(f"chaves duplicadas em {table}")
        finally:
            con.close()
        return {"ok": not problems, "problems": problems}

    def summary(self, k=DEFAULT_K):
        con = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        try:
            rows = con.execute(
                "SELECT target,predictor,COUNT(*) n,SUM(hit) hits,AVG(hit) rate,MIN(draw_date) first_date,"
                "MAX(draw_date) last_date FROM x5_predictions WHERE k=? GROUP BY target,predictor",
                (k,)
            ).fetchall()
            output = []
            for row in rows:
                n, hits = int(row["n"]), int(row["hits"])
                output.append({
                    "target": row["target"], "predictor": row["predictor"],
                    "n": n, "hits": hits, "rate": hits / n if n else 0,
                    "first_date": row["first_date"], "last_date": row["last_date"],
                })
            return sorted(output, key=lambda x: (x["target"], -x["rate"], -x["n"], x["predictor"]))
        finally:
            con.close()

    def live_rows(self, draw_date=None):
        con = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        try:
            sql = ("SELECT p.id,p.predictor,p.target,p.k,p.draw_date,p.draw_slot,p.picks,"
                   "p.n_hist,p.cutoff,o.actual,o.hit FROM x5_live_predictions p "
                   "LEFT JOIN x5_live_outcomes o ON o.prediction_id=p.id")
            args = ()
            if draw_date:
                sql += " WHERE p.draw_date=?"
                args = (draw_date,)
            sql += " ORDER BY p.draw_date,p.draw_slot,p.target,p.predictor"
            return [dict(r) for r in con.execute(sql, args)]
        finally:
            con.close()


def main():
    parser = argparse.ArgumentParser(description="Laboratório X5 walk-forward integrado")
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("backfill", "score", "verify", "summary"):
        p = sub.add_parser(name)
        p.add_argument("--db", required=True)
        if name in ("backfill", "score"):
            p.add_argument("--store", required=True)
        if name == "backfill":
            p.add_argument("--k", type=int, default=DEFAULT_K)
            p.add_argument("--min-hist", type=int, default=MIN_HIST)
            if name == "backfill":
                p.add_argument("--start-date", default="")
        if name == "summary":
            p.add_argument("--k", type=int, default=DEFAULT_K)
    p = sub.add_parser("forecast")
    p.add_argument("--db", required=True)
    p.add_argument("--store", required=True)
    p.add_argument("--date", required=True)
    p.add_argument("--slots", required=True, help="horários separados por vírgula")
    p.add_argument("--k", type=int, default=DEFAULT_K)
    p.add_argument("--min-hist", type=int, default=MIN_HIST)
    args = parser.parse_args()
    engine = X5Replay(args.db)
    engine.initialize()
    if args.cmd == "backfill":
        result = engine.run(args.store, args.k, args.min_hist, args.start_date or None)
    elif args.cmd == "score":
        result = engine.score_live(args.store)
    elif args.cmd == "forecast":
        result = engine.forecast_live(args.store, args.date,
                                      [x.strip() for x in args.slots.split(",") if x.strip()],
                                      args.k, args.min_hist)
    elif args.cmd == "verify":
        result = engine.verify()
    else:
        result = engine.summary(args.k)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    if args.cmd == "verify" and not result["ok"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
