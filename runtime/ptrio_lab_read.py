"""PT-RIO laboratorio V1 - leitura e verificacao do livro-razao. TESTE / NAO HOMOLOGADO."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time

from ptrio_lab_core import GENESIS, NTESTS, chance, wilson, poisson_binomial_sf, mde


def _chain(ev):
    return hashlib.sha256(json.dumps(ev, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class LabRead:
    @staticmethod
    def _digest(con, run_id):
        legacy = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='preds_legacy'").fetchone()
        source = "preds_legacy" if legacy and con.execute(
            "SELECT 1 FROM preds_legacy WHERE run_id=? LIMIT 1", (run_id,)).fetchone() else "preds"
        rows = [list(map(str, r)) for r in con.execute(f"SELECT * FROM {source} WHERE run_id=? ORDER BY id", (run_id,))]
        rows += [list(map(str, r)) for r in con.execute("SELECT * FROM outcomes WHERE run_id=? ORDER BY pred_id", (run_id,))]
        return hashlib.sha256(json.dumps(rows).encode()).hexdigest()

    # ---------- leitura ----------
    def summary(self):
        con = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        grouped = {}
        records = con.execute(
            "SELECT p.mode,p.predictor,p.target,p.k,p.draw_date,p.draw_slot,o.hit,o.actual "
            "FROM preds p JOIN outcomes o ON o.pred_id=p.id "
            "ORDER BY p.mode,p.target,p.predictor,p.draw_date,p.draw_slot,p.id"
        ).fetchall()
        doubles = {(r["mode"], r["predictor"], r["draw_date"], r["draw_slot"])
                   for r in records if r["target"] == "TODOS" and int(r["k"]) == 2}
        for r in records:
            target, k = r["target"], int(r["k"])
            if target == "TODOS" and k == 3 and (
                r["mode"], r["predictor"], r["draw_date"], r["draw_slot"]
            ) in doubles:
                continue
            try:
                actual = json.loads(r["actual"])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"resultado inválido na previsão {r['predictor']}/{target}") from exc
            if not isinstance(actual, list):
                raise ValueError(f"resultado sem lista de posições em {r['predictor']}/{target}")
            exposure = len(actual) if target == "TODOS" else 5
            if target == "TODOS" and not 1 <= exposure <= 5:
                raise ValueError(f"exposição inválida em TODOS: {exposure} posições")
            p0 = chance(target, k, exposure)
            key = (r["mode"], r["predictor"], target, k)
            grouped.setdefault(key, []).append((int(r["hit"]), p0))
        rows = []
        for (mode, predictor, target, k), observations in sorted(grouped.items()):
            n = len(observations)
            h = sum(hit for hit, _ in observations)
            probabilities = [p for _, p in observations]
            p0 = sum(probabilities) / n
            lo, hi = wilson(h, n)
            pv = poisson_binomial_sf(h, probabilities)
            verdict = "indistinguivel do acaso"
            if pv < 0.05 / NTESTS and mode == "LIVE" and n >= 100:
                verdict = "ACIMA DO ACASO (fora da amostra, corrigido)"
            elif pv < 0.05 / NTESTS and mode == "BACKTEST":
                verdict = "candidato (so backtest; confirmar ao vivo)"
            elif pv < 0.05 and mode == "BACKTEST":
                verdict = "sinal fraco (sem correcao; provavel acaso)"
            rows.append({"mode": mode, "predictor": predictor, "target": target, "k": k, "n": n,
                         "hits": h, "rate": h / n, "chance": p0, "lo": lo, "hi": hi, "p": pv,
                         "mde": mde(n, p0), "verdict": verdict})
        con.close()
        return rows

    def series(self, mode="BACKTEST"):
        con = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)
        out = {}
        records = con.execute(
            "SELECT p.predictor,p.target,p.k,p.draw_date,p.draw_slot,o.hit FROM preds p "
            "JOIN outcomes o ON o.pred_id=p.id WHERE p.mode=? ORDER BY p.draw_date,p.draw_slot,p.id",
            (mode,),
        ).fetchall()
        doubles = {(r[0], r[3], r[4]) for r in records if r[1] == "TODOS" and int(r[2]) == 2}
        for pred, tg, k, draw_date, draw_slot, hit in records:
            if tg == "TODOS" and int(k) == 3 and (pred, draw_date, draw_slot) in doubles:
                continue
            out.setdefault((tg, pred), []).append(hit)
        con.close()
        return out

    def live_rows(self, limit=40):
        con = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        rows = [dict(r) for r in con.execute(
            "SELECT p.draw_date,p.draw_slot,p.predictor,p.target,p.k,p.picks,o.actual,o.hit FROM preds p "
            "LEFT JOIN outcomes o ON o.pred_id=p.id WHERE p.mode='LIVE' ORDER BY p.draw_date DESC,p.draw_slot DESC,"
            "p.id LIMIT ?", (limit,))]
        doubles = {(r["draw_date"], r["draw_slot"], r["predictor"])
                   for r in rows if r["target"] == "TODOS" and int(r["k"]) == 2}
        rows = [r for r in rows if not (
            r["target"] == "TODOS" and int(r["k"]) == 3 and
            (r["draw_date"], r["draw_slot"], r["predictor"]) in doubles
        )]
        con.close()
        return rows

    def journal(self, limit=15):
        con = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        rows = []
        for r in con.execute("SELECT event_time, ref FROM lab_log WHERE event='RUN_DONE' ORDER BY id DESC LIMIT ?", (limit,)):
            j = json.loads(r["ref"])
            rows.append([time.strftime("%Y-%m-%d %H:%M", time.localtime(r["event_time"])), j["kind"],
                         json.dumps(j["summary"], ensure_ascii=False)[:90]])
        con.close()
        return rows

    def verify(self):
        problems = []
        con = sqlite3.connect(f"file:{self.db}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            problems.append("integrity_check falhou")
        prev, exp = GENESIS, 1
        for r in con.execute("SELECT * FROM lab_log ORDER BY id"):
            ev = {"seq": r["id"], "event": r["event"], "ref": r["ref"], "event_time": r["event_time"],
                  "previous_hash": r["previous_hash"]}
            if r["id"] != exp or r["previous_hash"] != prev or _chain(ev) != r["record_hash"]:
                problems.append(f"cadeia quebrada no id {r['id']}")
                break
            prev, exp = r["record_hash"], exp + 1
            if r["event"] == "RUN_DONE":
                j = json.loads(r["ref"])
                if self._digest(con, j["run"]) != j["digest"]:
                    problems.append(f"linhas da execucao {j['run']} diferem do registrado")
        con.close()
        return {"ok": not problems, "problems": problems}


