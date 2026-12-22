"""Motor X5: replay historico walk-forward para P1..P5 e X5 (geral).

Banco separado de lab.db: nao altera nem apaga o livro-razao LIVE V1.
Cada previsao e gerada apenas com sorteios anteriores ao alvo; o resultado
real so e usado depois para pontuar. Execucao idempotente e cadeia SHA-256.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sqlite3
from datetime import datetime
from pathlib import Path

TARGETS = ("P1", "P2", "P3", "P4", "P5", "X5")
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
        rows = con.execute(
            "SELECT draw_date d, draw_time t, position p, milhar m FROM v_clean_results "
            "ORDER BY draw_date, draw_time, position, id"
        )
        grouped = {}
        for row in rows:
            grouped.setdefault((row["d"], row["t"]), {}).setdefault(int(row["p"]), set()).add(str(row["m"]))
    finally:
        con.close()
    draws, skipped = [], 0
    for (day, slot), positions in sorted(grouped.items()):
        if sorted(positions) == [1, 2, 3, 4, 5] and all(len(positions[p]) == 1 for p in range(1, 6)):
            draws.append((day, slot, tuple(next(iter(positions[p])) for p in range(1, 6))))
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
      predictor TEXT NOT NULL, target TEXT NOT NULL CHECK(target IN('P1','P2','P3','P4','P5','X5')),
      k INTEGER NOT NULL, draw_date TEXT NOT NULL, draw_slot TEXT NOT NULL,
      picks TEXT NOT NULL, actual TEXT NOT NULL, hit INTEGER NOT NULL CHECK(hit IN(0,1)),
      n_hist INTEGER NOT NULL, cutoff TEXT NOT NULL, input_hash TEXT NOT NULL,
      row_hash TEXT NOT NULL, UNIQUE(predictor,target,k,draw_date,draw_slot)
    );
    CREATE TABLE IF NOT EXISTS x5_chain(
      seq INTEGER PRIMARY KEY, previous_hash TEXT NOT NULL, payload TEXT NOT NULL, record_hash TEXT NOT NULL
    );
    CREATE TRIGGER IF NOT EXISTS x5_predictions_no_update BEFORE UPDATE ON x5_predictions
      BEGIN SELECT RAISE(ABORT,'X5 append-only'); END;
    CREATE TRIGGER IF NOT EXISTS x5_predictions_no_delete BEFORE DELETE ON x5_predictions
      BEGIN SELECT RAISE(ABORT,'X5 append-only'); END;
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

    def run(self, store_db, k=DEFAULT_K, min_hist=MIN_HIST):
        if not 1 <= k <= 24 or min_hist < 1:
            raise ValueError("parametros invalidos")
        draws, skipped = load_clean_draws(store_db)
        if len(draws) <= min_hist:
            raise ValueError(f"historico insuficiente: {len(draws)} sorteios completos")
        source_hash = _history_hash(draws)
        con = sqlite3.connect(self.db, timeout=30)
        inserted = 0
        try:
            con.execute("PRAGMA foreign_keys=ON")
            _schema(con)
            con.execute("BEGIN IMMEDIATE")
            prior = con.execute("SELECT value FROM x5_meta WHERE key='source_hash'").fetchone()
            if prior and prior[0] != source_hash:
                # Historico mudou: nao sobrescrever silenciosamente resultados antigos.
                # A nova versao deve ser explicitamente versionada em outro banco.
                raise RuntimeError("historico-fonte mudou; preserve este banco e inicie nova versao X5")
            run_id = con.execute(
                "INSERT INTO x5_runs(started_at,source_hash,draw_count,skipped_count,k,min_hist,inserted) "
                "VALUES(?,?,?,?,?,?,0)",
                (datetime.now().astimezone().isoformat(timespec="seconds"), source_hash, len(draws), skipped, k, min_hist)
            ).lastrowid
            existing = {(r[0], r[1], r[2], r[3], r[4]) for r in con.execute(
                "SELECT predictor,target,k,draw_date,draw_slot FROM x5_predictions"
            )}
            previous = con.execute("SELECT record_hash FROM x5_chain ORDER BY seq DESC LIMIT 1").fetchone()
            prev_hash = previous[0] if previous else GENESIS
            seq = con.execute("SELECT COALESCE(MAX(seq),0)+1 FROM x5_chain").fetchone()[0]
            for i in range(min_hist, len(draws)):
                draw = draws[i]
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
                            "predictor": predictor, "target": target, "k": k,
                            "date": draw[0], "slot": draw[1], "picks": picks,
                            "actual": actual, "hit": hit, "n_hist": i,
                            "cutoff": cutoff, "input_hash": input_hash,
                        }
                        row_hash = _chain(prev_hash, payload)
                        con.execute(
                            "INSERT INTO x5_predictions(run_id,predictor,target,k,draw_date,draw_slot,picks,actual,hit,"
                            "n_hist,cutoff,input_hash,row_hash) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (run_id, predictor, target, k, draw[0], draw[1], _canonical(picks),
                             _canonical(actual), hit, i, cutoff, input_hash, row_hash)
                        )
                        con.execute(
                            "INSERT INTO x5_chain(seq,previous_hash,payload,record_hash) VALUES(?,?,?,?)",
                            (seq, prev_hash, _canonical(payload), row_hash)
                        )
                        prev_hash, seq = row_hash, seq + 1
                        existing.add(key)
                        inserted += 1
            con.execute("UPDATE x5_runs SET inserted=? WHERE id=?", (inserted, run_id))
            con.execute("INSERT INTO x5_meta(key,value) VALUES('source_hash',?) "
                        "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (source_hash,))
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()
        return {"inserted": inserted, "draws": len(draws), "skipped": skipped,
                "targets": list(TARGETS), "predictors": len(PREDICTORS), "k": k}

    def verify(self):
        con = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)
        problems = []
        try:
            if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                problems.append("integrity_check falhou")
            prev, seq = GENESIS, 1
            for n, old_prev, payload, record_hash in con.execute(
                "SELECT seq,previous_hash,payload,record_hash FROM x5_chain ORDER BY seq"
            ):
                obj = json.loads(payload)
                if n != seq or old_prev != prev or _chain(prev, obj) != record_hash:
                    problems.append(f"cadeia quebrada na sequencia {n}")
                    break
                prev, seq = record_hash, seq + 1
            bad = con.execute(
                "SELECT COUNT(*) FROM x5_predictions p WHERE p.row_hash NOT IN "
                "(SELECT record_hash FROM x5_chain)"
            ).fetchone()[0]
            if bad:
                problems.append(f"{bad} previsoes sem hash correspondente")
            dup = con.execute(
                "SELECT COUNT(*) FROM (SELECT predictor,target,k,draw_date,draw_slot,COUNT(*) n "
                "FROM x5_predictions GROUP BY 1,2,3,4,5 HAVING n>1)"
            ).fetchone()[0]
            if dup:
                problems.append("chaves duplicadas")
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
