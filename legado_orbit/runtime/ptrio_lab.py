"""PT-RIO laboratorio V1 - LIVRO-RAZAO append-only (backtest, previsao ao vivo, pontuacao). TESTE / NAO HOMOLOGADO."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from ptrio_lab_read import LabRead, _chain
from ptrio_lab_migrate import migrate as migrate_legacy_targets
from ptrio_lab_core import (GENESIS, SLOTS, TARGETS, DEFAULT_K, MIN_HIST, MAX_STALE_DAYS, NTESTS, PREDICTORS,
                            LabRefusal, groups_of, is_hit, chance, wilson, binom_sf, mde, load_draws, rolling)

# ---------------- livro-razao ----------------
TABLES = ("runs", "preds", "outcomes", "lab_log")
SCHEMA = [
    """CREATE TABLE runs(id INTEGER PRIMARY KEY, kind TEXT NOT NULL, params TEXT NOT NULL, started_at INTEGER NOT NULL)""",
    """CREATE TABLE preds(
       id INTEGER PRIMARY KEY, run_id INTEGER NOT NULL REFERENCES runs(id),
       mode TEXT NOT NULL CHECK(mode IN('BACKTEST','LIVE')), predictor TEXT NOT NULL,
       target TEXT NOT NULL CHECK(target IN('G1','G2','G3','G4','G5','TODOS')), k INTEGER NOT NULL CHECK(k BETWEEN 1 AND 24),
       draw_date TEXT NOT NULL, draw_slot TEXT NOT NULL, picks TEXT NOT NULL, n_hist INTEGER NOT NULL,
       cutoff TEXT NOT NULL, input_hash TEXT NOT NULL, stale_days INTEGER NOT NULL, created_at INTEGER NOT NULL,
       UNIQUE(mode,predictor,target,k,draw_date,draw_slot))""",
    """CREATE TABLE outcomes(
       pred_id INTEGER PRIMARY KEY REFERENCES preds(id), run_id INTEGER NOT NULL REFERENCES runs(id),
       actual TEXT NOT NULL, hit INTEGER NOT NULL CHECK(hit IN(0,1)), scored_at INTEGER NOT NULL)""",
    """CREATE TABLE lab_log(id INTEGER PRIMARY KEY, event TEXT NOT NULL, ref TEXT NOT NULL, event_time INTEGER NOT NULL,
       previous_hash TEXT NOT NULL, record_hash TEXT NOT NULL)""",
    """CREATE TRIGGER lab_chain BEFORE INSERT ON lab_log WHEN NEW.previous_hash <>
       COALESCE((SELECT record_hash FROM lab_log ORDER BY id DESC LIMIT 1),'GENESIS')
       BEGIN SELECT RAISE(ABORT,'lab chain broken'); END""",
    """CREATE TRIGGER outcome_after_pred BEFORE INSERT ON outcomes WHEN NEW.scored_at <
       (SELECT created_at FROM preds WHERE id=NEW.pred_id)
       BEGIN SELECT RAISE(ABORT,'outcome before prediction'); END""",
]
for _t in TABLES:
    SCHEMA.append(f"CREATE TRIGGER {_t}_nu BEFORE UPDATE ON {_t} BEGIN SELECT RAISE(ABORT,'{_t} append-only'); END")
    SCHEMA.append(f"CREATE TRIGGER {_t}_nd BEFORE DELETE ON {_t} BEGIN SELECT RAISE(ABORT,'{_t} append-only'); END")


class Lab(LabRead):
    def __init__(self, root, clock=None, now=None):
        self.root = Path(root)
        self.db = self.root / "lab.db"
        if self.db.is_file() and not self.db.is_symlink():
            migrate_legacy_targets(self.db)
        self._clock = clock or (lambda: int(time.time()))
        self._now = now or datetime.now

    def initialize(self):
        if not self.root.parent.is_dir() or self.root.parent.is_symlink():
            raise RuntimeError("Diretorio pai invalido.")
        if self.root.exists() or self.root.is_symlink():
            raise FileExistsError("Laboratorio ja existe: sobrescrita proibida.")
        self.root.mkdir(mode=0o700)
        fd = os.open(self.db, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
        con = sqlite3.connect(str(self.db), isolation_level=None)
        try:
            con.execute("BEGIN IMMEDIATE")
            for s in SCHEMA:
                con.execute(s)
            con.execute("COMMIT")
        finally:
            con.close()

    @contextmanager
    def _tx(self):
        if self.db.is_symlink() or not self.db.is_file():
            raise RuntimeError("Banco do laboratorio ausente ou simbolico.")
        con = sqlite3.connect(str(self.db), timeout=10, isolation_level=None)
        con.row_factory = sqlite3.Row
        try:
            con.execute("PRAGMA foreign_keys=ON")
            con.execute("BEGIN IMMEDIATE")
            try:
                yield con
                con.execute("COMMIT")
            except BaseException:
                if con.in_transaction:
                    con.execute("ROLLBACK")
                raise
        finally:
            con.close()

    def _log(self, con, event, ref):
        r = con.execute("SELECT id,record_hash FROM lab_log ORDER BY id DESC LIMIT 1").fetchone()
        seq, prev = ((r["id"] + 1), r["record_hash"]) if r else (1, GENESIS)
        ev = {"seq": seq, "event": event, "ref": ref, "event_time": self._clock(), "previous_hash": prev}
        con.execute("INSERT INTO lab_log(id,event,ref,event_time,previous_hash,record_hash) VALUES(?,?,?,?,?,?)",
                    (seq, event, ref, ev["event_time"], prev, _chain(ev)))

    def _run(self, con, kind, params):
        return con.execute("INSERT INTO runs(kind,params,started_at) VALUES(?,?,?)",
                           (kind, json.dumps(params, sort_keys=True), self._clock())).lastrowid

    def _done(self, con, run_id, kind, summary):
        self._log(con, "RUN_DONE", json.dumps({"run": run_id, "kind": kind, "digest": self._digest(con, run_id),
                                               "summary": summary}, sort_keys=True))

    # ---------- operacoes ----------
    def backtest(self, store_db, k=DEFAULT_K, min_hist=MIN_HIST):
        draws, skipped = load_draws(store_db)
        ih = rolling(draws)
        per = NTESTS
        with self._tx() as con:
            have = {(r["d"], r["t"], r["target"], int(r["k"])) for r in con.execute(
                "SELECT draw_date d, draw_slot t, target, k FROM preds WHERE mode='BACKTEST' "
                "GROUP BY draw_date, draw_slot, target, k HAVING COUNT(*)=?", (len(PREDICTORS),))}
            expected = {tg: (2 if tg == "TODOS" else k) for tg in TARGETS}
            todo = [i for i in range(min_hist, len(draws))
                    if any(groups_of(draws[i], tg) and
                           (draws[i][0], draws[i][1], tg, expected[tg]) not in have
                           for tg in TARGETS)]
            if not todo:
                return {"added": 0, "draws": len(draws), "incompletos": skipped}
            run = self._run(con, "BACKTEST", {"k_default": k, "k_todos": 2, "min_hist": min_hist, "draws": len(draws)})
            now, added = self._clock(), 0
            for i in todo:
                d, t, ms = draws[i]
                hist = draws[:i]
                cutoff = f"{hist[-1][0]} {hist[-1][1]}"
                for pname, fn in PREDICTORS.items():
                    for tg in TARGETS:
                        actual_groups = groups_of(draws[i], tg)
                        if not actual_groups:
                            continue
                        target_k = 2 if tg == "TODOS" else k
                        picks = fn(hist, tg, target_k, f"{pname}|{tg}|{target_k}|{d}|{t}")
                        cur = con.execute(
                            "INSERT OR IGNORE INTO preds(run_id,mode,predictor,target,k,draw_date,draw_slot,picks,n_hist,"
                            "cutoff,input_hash,stale_days,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (run, "BACKTEST", pname, tg, target_k, d, t, json.dumps(picks), i, cutoff, ih[i], 0, now))
                        if cur.rowcount != 1:
                            continue
                        con.execute("INSERT INTO outcomes(pred_id,run_id,actual,hit,scored_at) VALUES(?,?,?,?,?)",
                                    (cur.lastrowid, run, json.dumps(groups_of(draws[i], tg)),
                                     is_hit(draws[i], tg, picks), now))
                        added += 1
            res = {"added": added, "draws": len(draws), "incompletos": skipped}
            self._done(con, run, "BACKTEST", res)
            return res

    def prever(self, store_db, date_s, slot, k=DEFAULT_K):
        try:
            tdate = datetime.strptime(date_s, "%Y-%m-%d").date()
        except ValueError:
            raise LabRefusal("data invalida (use AAAA-MM-DD)")
        if slot not in SLOTS:
            raise LabRefusal("slot invalido (use um de: " + ", ".join(SLOTS) + ")")
        draws, _ = load_draws(store_db)
        if len(draws) < MIN_HIST:
            raise LabRefusal(f"historico insuficiente ({len(draws)} sorteios; minimo {MIN_HIST})")
        if any((x[0], x[1]) == (date_s, slot) for x in draws):
            raise LabRefusal("o alvo ja consta nos dados: previsao retroativa nao e permitida")
        last = draws[-1]
        if (date_s, slot) <= (last[0], last[1]):
            raise LabRefusal(f"alvo anterior ao ultimo sorteio conhecido ({last[0]} {last[1]})")
        lag = (tdate - date.fromisoformat(last[0])).days
        if lag > MAX_STALE_DAYS:
            raise LabRefusal(f"dados defasados: ultimo sorteio {last[0]} {last[1]}, alvo {date_s} {slot} ({lag} dias). "
                             f"Atualize os dados antes de gerar palpites")
        if datetime.strptime(f"{date_s} {slot}", "%Y-%m-%d %H:%M") <= self._now():
            raise LabRefusal("o horario do alvo ja passou no relogio local: previsao precisa ser anterior ao sorteio")
        ih = rolling(draws)[-1]
        out, created = {}, 0
        try:
            with self._tx() as con:
                run = self._run(con, "PREVER", {"date": date_s, "slot": slot, "k_default": k, "k_todos": 2})
                now = self._clock()
                for pname, fn in PREDICTORS.items():
                    for tg in TARGETS:
                        target_k = 2 if tg == "TODOS" else k
                        picks = fn(draws, tg, target_k, f"{pname}|{tg}|{target_k}|{date_s}|{slot}")
                        cur = con.execute(
                            "INSERT OR IGNORE INTO preds(run_id,mode,predictor,target,k,draw_date,draw_slot,picks,n_hist,"
                            "cutoff,input_hash,stale_days,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (run, "LIVE", pname, tg, target_k, date_s, slot, json.dumps(picks), len(draws),
                             f"{last[0]} {last[1]}", ih, lag, now))
                        created += cur.rowcount
                        row = con.execute("SELECT picks FROM preds WHERE mode='LIVE' AND predictor=? AND target=? AND k=? "
                                          "AND draw_date=? AND draw_slot=?", (pname, tg, target_k, date_s, slot)).fetchone()
                        out[(pname, tg)] = json.loads(row["picks"])
                if not created:
                    raise _Rollback()
                self._done(con, run, "PREVER", {"target": f"{date_s} {slot}", "created": created, "n_hist": len(draws)})
        except _Rollback:
            pass
        return out, created

    def pontuar(self, store_db):
        draws, _ = load_draws(store_db)
        idx = {(d[0], d[1]): d for d in draws}
        with self._tx() as con:
            ready = []
            for p in con.execute("SELECT p.* FROM preds p LEFT JOIN outcomes o ON o.pred_id=p.id "
                                 "WHERE p.mode='LIVE' AND o.pred_id IS NULL ORDER BY p.id"):
                x = idx.get((p["draw_date"], p["draw_slot"]))
                if x and groups_of(x, p["target"]):
                    ready.append((p, x))
            if not ready:
                return {"scored": 0}
            run = self._run(con, "PONTUAR", {"pending": len(ready)})
            now = self._clock()
            for p, x in ready:
                picks = json.loads(p["picks"])
                con.execute("INSERT INTO outcomes(pred_id,run_id,actual,hit,scored_at) VALUES(?,?,?,?,?)",
                            (p["id"], run, json.dumps(groups_of(x, p["target"])), is_hit(x, p["target"], picks), now))
            self._done(con, run, "PONTUAR", {"scored": len(ready)})
            return {"scored": len(ready)}


class _Rollback(Exception):
    """Interna: nada novo a gravar (previsao ja registrada antes)."""


