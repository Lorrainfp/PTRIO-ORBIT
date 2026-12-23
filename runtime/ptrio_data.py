"""PT-RIO pipeline de dados (offline, V1).

Escopo: apenas arquivos LOCAIS. Nenhuma coleta remota, nenhuma rede.
- Preserva originais (copia somente-leitura nomeada pelo SHA-256, nunca sobrescreve).
- Registra tudo em banco append-only (triggers) com cadeia SHA-256 de eventos.
- Valida linhas; rejeitadas ficam guardadas com o motivo.
- Divergencia entre fontes -> ambas as observacoes vao para QUARENTENA.
  NAO existe funcao de resolucao: a autoridade de reconciliacao (A09) nao esta estabelecida.
LIMITE: quem roda como o mesmo usuario do SO pode alterar arquivos e triggers; a verificacao detecta, nao impede.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
from contextlib import contextmanager
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path

GENESIS = "GENESIS"
MAX_RAW = 50 * 1024 * 1024
MAX_CSV = 20 * 1024 * 1024
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
MILHAR_RE = re.compile(r"^\d{4}$")

TABLES = ("raw_sources", "parse_runs", "observations", "rejected_rows",
          "divergences", "quarantine", "ingest_log")

TEMPORAL_QUARANTINE_VIEW = """CREATE VIEW v_temporal_quarantine AS
    SELECT o.id AS observation_id,o.raw_id,o.banca,o.draw_date,o.draw_time,o.position,
           o.milhar,o.grupo,r.original_name,
           datetime(substr(r.original_name,1,4)||'-'||substr(r.original_name,5,2)||'-'||
                    substr(r.original_name,7,2)||' '||substr(r.original_name,10,2)||':'||
                    substr(r.original_name,12,2)||':'||substr(r.original_name,14,2)) AS captured_at_utc,
           datetime(o.draw_date||' '||o.draw_time,'+3 hours') AS event_at_utc
    FROM observations o JOIN raw_sources r ON r.id=o.raw_id
    WHERE substr(r.original_name,1,15) GLOB
          '20[0-9][0-9][0-9][0-9][0-9][0-9]T[0-9][0-9][0-9][0-9][0-9][0-9]'
      AND substr(r.original_name,16,1)='Z'
      AND datetime(substr(r.original_name,1,4)||'-'||substr(r.original_name,5,2)||'-'||
                   substr(r.original_name,7,2)||' '||substr(r.original_name,10,2)||':'||
                   substr(r.original_name,12,2)||':'||substr(r.original_name,14,2))
          < datetime(o.draw_date||' '||o.draw_time,'+3 hours')"""

CLEAN_RESULTS_VIEW = """CREATE VIEW v_clean_results AS
    SELECT o.* FROM observations o
    WHERE NOT EXISTS (SELECT 1 FROM quarantine q WHERE q.observation_id=o.id)
      AND NOT EXISTS (SELECT 1 FROM v_temporal_quarantine tq WHERE tq.observation_id=o.id)"""

SCHEMA = [
    """CREATE TABLE raw_sources(
       id INTEGER PRIMARY KEY,
       sha256 TEXT NOT NULL UNIQUE,
       size INTEGER NOT NULL,
       source_name TEXT NOT NULL,
       original_name TEXT NOT NULL,
       stored_rel TEXT NOT NULL,
       ingested_at INTEGER NOT NULL)""",
    """CREATE TABLE parse_runs(
       id INTEGER PRIMARY KEY,
       raw_id INTEGER NOT NULL REFERENCES raw_sources(id),
       parser_name TEXT NOT NULL,
       parser_version TEXT NOT NULL,
       run_at INTEGER NOT NULL,
       rows_total INTEGER NOT NULL,
       rows_ok INTEGER NOT NULL,
       rows_rejected INTEGER NOT NULL)""",
    """CREATE TABLE observations(
       id INTEGER PRIMARY KEY,
       raw_id INTEGER NOT NULL REFERENCES raw_sources(id),
       run_id INTEGER NOT NULL REFERENCES parse_runs(id),
       banca TEXT NOT NULL,
       draw_date TEXT NOT NULL,
       draw_time TEXT NOT NULL,
       position INTEGER NOT NULL CHECK(position BETWEEN 1 AND 5),
       milhar TEXT NOT NULL CHECK(length(milhar)=4 AND milhar NOT GLOB '*[^0-9]*'),
       grupo INTEGER NOT NULL CHECK(grupo BETWEEN 1 AND 25),
       UNIQUE(raw_id,banca,draw_date,draw_time,position))""",
    """CREATE TABLE rejected_rows(
       id INTEGER PRIMARY KEY,
       run_id INTEGER NOT NULL REFERENCES parse_runs(id),
       row_number INTEGER NOT NULL,
       reason TEXT NOT NULL,
       row_json TEXT NOT NULL)""",
    """CREATE TABLE divergences(
       id INTEGER PRIMARY KEY,
       obs_a INTEGER NOT NULL REFERENCES observations(id),
       obs_b INTEGER NOT NULL REFERENCES observations(id),
       banca TEXT NOT NULL,
       draw_date TEXT NOT NULL,
       draw_time TEXT NOT NULL,
       position INTEGER NOT NULL,
       detected_at INTEGER NOT NULL,
       status TEXT NOT NULL DEFAULT 'OPEN' CHECK(status='OPEN'),
       UNIQUE(obs_a,obs_b))""",
    """CREATE TABLE quarantine(
       observation_id INTEGER PRIMARY KEY REFERENCES observations(id),
       divergence_id INTEGER NOT NULL REFERENCES divergences(id))""",
    """CREATE TABLE ingest_log(
       id INTEGER PRIMARY KEY,
       event TEXT NOT NULL,
       ref TEXT NOT NULL,
       event_time INTEGER NOT NULL,
       previous_hash TEXT NOT NULL,
       record_hash TEXT NOT NULL)""",
    TEMPORAL_QUARANTINE_VIEW,
    CLEAN_RESULTS_VIEW,
    """CREATE TRIGGER ingest_chain BEFORE INSERT ON ingest_log
       WHEN NEW.previous_hash <>
            COALESCE((SELECT record_hash FROM ingest_log ORDER BY id DESC LIMIT 1),'GENESIS')
       BEGIN SELECT RAISE(ABORT,'ingest chain broken'); END""",
]
for _t in TABLES:
    SCHEMA.append(f"CREATE TRIGGER {_t}_no_update BEFORE UPDATE ON {_t} "
                  f"BEGIN SELECT RAISE(ABORT,'{_t} is append-only'); END")
    SCHEMA.append(f"CREATE TRIGGER {_t}_no_delete BEFORE DELETE ON {_t} "
                  f"BEGIN SELECT RAISE(ABORT,'{_t} is append-only'); END")


def grupo_from_milhar(milhar: str) -> int:
    dezena = int(milhar[-2:])
    return 25 if dezena == 0 else (dezena - 1) // 4 + 1


def _chain_hash(ev: dict) -> str:
    raw = json.dumps(ev, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _write_new(path: Path, payload: bytes, mode=0o600) -> None:
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, mode)
    try:
        view, off = memoryview(payload), 0
        while off < len(view):
            n = os.write(fd, view[off:])
            if n <= 0:
                raise OSError("Gravacao incompleta.")
            off += n
        os.fsync(fd)
    finally:
        os.close(fd)


def _parse_date(text: str) -> str:
    s = (text or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError("data invalida")


def validate_row(r: dict, today: date):
    """Retorna (linha_limpa, None) ou (None, motivo)."""
    banca = " ".join(str(r.get("banca", "")).split()).upper()
    if not banca or len(banca) > 40:
        return None, "banca invalida"
    if "FEDERAL" in banca:
        return None, "Loteria Federal fora do escopo"
    praca = str(r.get("praca", "") or "").strip().upper()
    if praca and praca != "RJ":
        return None, "praca fora do escopo (somente RJ)"
    try:
        d = _parse_date(r.get("data", ""))
    except ValueError:
        return None, "data invalida"
    if date.fromisoformat(d) > today:
        return None, "data futura"
    hora = str(r.get("hora", "")).strip()
    if not TIME_RE.match(hora):
        return None, "hora invalida"
    try:
        pos = int(str(r.get("posicao", "")).strip())
    except ValueError:
        return None, "posicao invalida"
    if not 1 <= pos <= 5:
        return None, "posicao fora de 1..5"
    milhar = str(r.get("milhar", "")).strip()
    if not MILHAR_RE.match(milhar):
        return None, "milhar invalida (4 digitos)"
    g = grupo_from_milhar(milhar)
    given = str(r.get("grupo", "") or "").strip()
    if given:
        if not given.isdigit() or int(given) != g:
            return None, f"grupo inconsistente (informado {given}, derivado {g})"
    return {"banca": banca, "draw_date": d, "draw_time": hora, "position": pos,
            "milhar": milhar, "grupo": g}, None


class _Tables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables, self.stack = [], []
        self.links = self.scripts = 0
        self._cell = None
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            t = []
            self.tables.append(t)
            self.stack.append(t)
        elif tag == "tr" and self.stack:
            self.stack[-1].append([])
        elif tag in ("td", "th") and self.stack and self.stack[-1]:
            self._cell = []
        elif tag == "a" and any(k == "href" for k, _ in attrs):
            self.links += 1
        elif tag in ("script", "style"):
            self._skip += 1
            if tag == "script":
                self.scripts += 1
        elif tag == "br" and self._cell is not None:
            self._cell.append(" ")

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None and self.stack and self.stack[-1]:
            self.stack[-1][-1].append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "table" and self.stack:
            self.stack.pop()
        elif tag in ("script", "style") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip and self._cell is not None:
            self._cell.append(data)


def inspect_html(path, max_tables=6, max_rows=8) -> dict:
    p = Path(path)
    if p.is_symlink() or not p.is_file() or p.stat().st_size > MAX_RAW:
        raise ValueError("Arquivo invalido.")
    raw = p.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    ps = _Tables()
    ps.feed(text)
    ps.close()
    rows = sum(len(t) for t in ps.tables)
    cells = sum(len(r) for t in ps.tables for r in t)
    return {
        "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
        "tables": len(ps.tables), "rows": rows, "cells": cells,
        "links": ps.links, "scripts": ps.scripts,
        "jsonld_blocks": len(re.findall(r"application/ld\+json", text, re.I)),
        "preview": [{"table": i, "rows": t[:max_rows]}
                    for i, t in enumerate(ps.tables[:max_tables])],
    }


class DataStore:
    def __init__(self, root, clock=None):
        self.root = Path(root)
        self.db = self.root / "data.db"
        self._clock = clock or (lambda: int(time.time()))

    def initialize(self):
        parent = self.root.parent
        if not parent.is_dir() or parent.is_symlink():
            raise RuntimeError("Diretorio pai invalido.")
        if self.root.exists() or self.root.is_symlink():
            raise FileExistsError("Raiz ja existe: sobrescrita proibida.")
        self.root.mkdir(mode=0o700)
        (self.root / "raw").mkdir(mode=0o700)
        _write_new(self.db, b"")
        con = sqlite3.connect(str(self.db), isolation_level=None)
        try:
            con.execute("BEGIN IMMEDIATE")
            for st in SCHEMA:
                con.execute(st)
            if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RuntimeError("Integridade inicial invalida.")
            con.execute("COMMIT")
        except Exception:
            if con.in_transaction:
                con.execute("ROLLBACK")
            raise
        finally:
            con.close()

    def ensure_views(self):
        """Atualiza apenas as views; não altera nem remove observações ou arquivos."""
        if self.db.is_symlink() or not self.db.is_file():
            raise RuntimeError("Banco ausente ou simbolico.")
        with self._tx() as con:
            views = {r["name"]: (r["sql"] or "") for r in con.execute(
                "SELECT name,sql FROM sqlite_master WHERE type='view'"
            )}
            clean_sql = views.get("v_clean_results", "").lower()
            if "v_temporal_quarantine" in views and "v_temporal_quarantine" in clean_sql:
                return False
            con.execute("DROP VIEW IF EXISTS v_clean_results")
            con.execute("DROP VIEW IF EXISTS v_temporal_quarantine")
            con.execute(TEMPORAL_QUARANTINE_VIEW)
            con.execute(CLEAN_RESULTS_VIEW)
            self._log(con, "TEMPORAL_QUARANTINE_VIEW_INSTALLED", "v_clean_results:v2")
            return True

    @contextmanager
    def _tx(self):
        if self.db.is_symlink() or not self.db.is_file():
            raise RuntimeError("Banco ausente ou simbolico.")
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
        row = con.execute("SELECT id,record_hash FROM ingest_log ORDER BY id DESC LIMIT 1").fetchone()
        seq = (row["id"] + 1) if row else 1
        prev = row["record_hash"] if row else GENESIS
        ev = {"seq": seq, "event": event, "ref": str(ref),
              "event_time": self._clock(), "previous_hash": prev}
        con.execute("INSERT INTO ingest_log(id,event,ref,event_time,previous_hash,record_hash)"
                    " VALUES(?,?,?,?,?,?)",
                    (seq, event, ev["ref"], ev["event_time"], prev, _chain_hash(ev)))

    # ---------- ingestao ----------
    def ingest_raw(self, src, source_name):
        p = Path(src)
        if p.is_symlink() or not p.is_file():
            raise ValueError("Origem invalida ou simbolica.")
        if p.stat().st_size > MAX_RAW:
            raise ValueError("Arquivo grande demais.")
        name = " ".join(str(source_name).split())
        if not name or len(name) > 60:
            raise ValueError("Nome de fonte invalido.")
        data = p.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        with self._tx() as con:
            row = con.execute("SELECT id FROM raw_sources WHERE sha256=?", (sha,)).fetchone()
            if row:
                return row["id"], sha, False
            ext = p.suffix.lower()
            if not re.fullmatch(r"\.[a-z0-9]{1,8}", ext):
                ext = ".bin"
            rel = f"raw/{sha}{ext}"
            dest = self.root / rel
            # Recupera com seguranca um bruto orfao de uma transacao interrompida.
            if dest.is_symlink():
                raise ValueError("Destino bruto simbolico: recusado.")
            if dest.exists():
                if not dest.is_file() or dest.stat().st_size != len(data):
                    raise ValueError("Destino bruto existente com tamanho/tipo divergente.")
                if hashlib.sha256(dest.read_bytes()).hexdigest() != sha:
                    raise ValueError("Destino bruto existente com hash divergente.")
            else:
                _write_new(dest, data, 0o600)
                os.chmod(dest, 0o400)
            cur = con.execute(
                "INSERT INTO raw_sources(sha256,size,source_name,original_name,stored_rel,ingested_at)"
                " VALUES(?,?,?,?,?,?)", (sha, len(data), name, p.name, rel, self._clock()))
            self._log(con, "INGEST_RAW", sha)
            return cur.lastrowid, sha, True

    def import_rows(self, raw_id, rows, parser_name, parser_version, today=None):
        today = today or date.today()
        ok, bad, seen = [], [], set()
        with self._tx() as con:
            if not con.execute("SELECT 1 FROM raw_sources WHERE id=?", (raw_id,)).fetchone():
                raise ValueError("Fonte bruta inexistente.")
            for n, r in enumerate(rows, 1):
                clean, why = validate_row(r, today)
                if clean:
                    key = (clean["banca"], clean["draw_date"], clean["draw_time"], clean["position"])
                    if key in seen:
                        clean, why = None, "duplicado na mesma fonte"
                    elif con.execute(
                            "SELECT 1 FROM observations WHERE raw_id=? AND banca=? AND draw_date=?"
                            " AND draw_time=? AND position=?", (raw_id,) + key).fetchone():
                        clean, why = None, "ja importado desta fonte"
                    else:
                        seen.add(key)
                if clean:
                    ok.append(clean)
                else:
                    bad.append((n, why, json.dumps(r, ensure_ascii=False, default=str)))
            run = con.execute(
                "INSERT INTO parse_runs(raw_id,parser_name,parser_version,run_at,rows_total,rows_ok,rows_rejected)"
                " VALUES(?,?,?,?,?,?,?)",
                (raw_id, parser_name, str(parser_version), self._clock(), len(rows), len(ok), len(bad)))
            run_id = run.lastrowid
            for n, why, js in bad:
                con.execute("INSERT INTO rejected_rows(run_id,row_number,reason,row_json) VALUES(?,?,?,?)",
                            (run_id, n, why, js))
            div = 0
            for c in ok:
                cur = con.execute(
                    "INSERT INTO observations(raw_id,run_id,banca,draw_date,draw_time,position,milhar,grupo)"
                    " VALUES(?,?,?,?,?,?,?,?)",
                    (raw_id, run_id, c["banca"], c["draw_date"], c["draw_time"], c["position"],
                     c["milhar"], c["grupo"]))
                oid = cur.lastrowid
                others = con.execute(
                    "SELECT id,milhar FROM observations WHERE raw_id<>? AND banca=? AND draw_date=?"
                    " AND draw_time=? AND position=?",
                    (raw_id, c["banca"], c["draw_date"], c["draw_time"], c["position"])).fetchall()
                for o in others:
                    if o["milhar"] == c["milhar"]:
                        continue
                    a, b = sorted((o["id"], oid))
                    d = con.execute(
                        "INSERT INTO divergences(obs_a,obs_b,banca,draw_date,draw_time,position,detected_at)"
                        " VALUES(?,?,?,?,?,?,?)",
                        (a, b, c["banca"], c["draw_date"], c["draw_time"], c["position"], self._clock()))
                    for x in (a, b):
                        con.execute("INSERT OR IGNORE INTO quarantine(observation_id,divergence_id) VALUES(?,?)",
                                    (x, d.lastrowid))
                    self._log(con, "DIVERGENCE", d.lastrowid)
                    div += 1
            self._log(con, "PARSE_RUN", run_id)
            return {"run_id": run_id, "total": len(rows), "ok": len(ok),
                    "rejected": len(bad), "divergences": div}

    def import_csv(self, raw_id, csv_path, today=None):
        p = Path(csv_path)
        if p.is_symlink() or not p.is_file() or p.stat().st_size > MAX_CSV:
            raise ValueError("CSV invalido.")
        text = p.read_text(encoding="utf-8-sig")
        first = text.splitlines()[0] if text.strip() else ""
        delim = ";" if first.count(";") > first.count(",") else ","
        rd = csv.DictReader(text.splitlines(), delimiter=delim)
        rd.fieldnames = [(h or "").strip().lower() for h in (rd.fieldnames or [])]
        need = {"banca", "data", "hora", "posicao", "milhar"}
        if not need.issubset(set(rd.fieldnames)):
            raise ValueError("CSV precisa das colunas: " + ",".join(sorted(need)))
        return self.import_rows(raw_id, list(rd), "csv_v1", "1", today=today)

    # ---------- consulta e verificacao ----------
    def report(self):
        with self._tx() as con:
            q = lambda s: con.execute(s).fetchone()[0]
            return {
                "fontes_brutas": q("SELECT COUNT(*) FROM raw_sources"),
                "execucoes": q("SELECT COUNT(*) FROM parse_runs"),
                "observacoes": q("SELECT COUNT(*) FROM observations"),
                "rejeitadas": q("SELECT COUNT(*) FROM rejected_rows"),
                "divergencias_abertas": q("SELECT COUNT(*) FROM divergences WHERE status='OPEN'"),
                "em_quarentena_por_divergencia": q("SELECT COUNT(*) FROM quarantine"),
                "em_quarentena_temporal": q("SELECT COUNT(*) FROM v_temporal_quarantine"),
                "em_quarentena": q("SELECT COUNT(*) FROM (SELECT observation_id FROM quarantine UNION SELECT observation_id FROM v_temporal_quarantine)"),
                "resultados_limpos": q("SELECT COUNT(*) FROM v_clean_results"),
            }

    def verify(self):
        problems = []
        with self._tx() as con:
            if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                problems.append("integrity_check falhou")
            if con.execute("PRAGMA foreign_key_check").fetchone() is not None:
                problems.append("foreign_key_check falhou")
            views = {r["name"]: (r["sql"] or "") for r in con.execute(
                "SELECT name,sql FROM sqlite_master WHERE type='view'"
            )}
            if "v_temporal_quarantine" not in views or "v_temporal_quarantine" not in views.get("v_clean_results", "").lower():
                problems.append("views de quarentena temporal ausentes ou desatualizadas")
            for r in con.execute("SELECT * FROM raw_sources ORDER BY id"):
                f = self.root / r["stored_rel"]
                if f.is_symlink() or not f.is_file():
                    problems.append(f"original ausente: {r['stored_rel']}")
                    continue
                data = f.read_bytes()
                if hashlib.sha256(data).hexdigest() != r["sha256"] or len(data) != r["size"]:
                    problems.append(f"original ALTERADO: {r['stored_rel']}")
            prev, exp = GENESIS, 1
            for r in con.execute("SELECT * FROM ingest_log ORDER BY id"):
                ev = {"seq": r["id"], "event": r["event"], "ref": r["ref"],
                      "event_time": r["event_time"], "previous_hash": r["previous_hash"]}
                if r["id"] != exp or r["previous_hash"] != prev or _chain_hash(ev) != r["record_hash"]:
                    problems.append(f"cadeia de eventos quebrada no id {r['id']}")
                    break
                prev, exp = r["record_hash"], exp + 1
            for r in con.execute("SELECT id,milhar,grupo FROM observations"):
                if grupo_from_milhar(r["milhar"]) != r["grupo"]:
                    problems.append(f"grupo inconsistente na observacao {r['id']}")
        return {"ok": not problems, "problems": problems}


def _main(argv):
    if len(argv) < 3:
        print("uso: ptrio_data.py RAIZ init|ingest ARQ FONTE|inspect ARQ|import-csv RAW_ID CSV|report|verify")
        return 2
    root, cmd, args = argv[1], argv[2], argv[3:]
    s = DataStore(root)
    if cmd == "init":
        s.initialize(); print("criado:", root)
        return 0
    if cmd in {"ingest", "import-csv", "report", "verify"}:
        s.ensure_views()
    if cmd == "ingest":
        print(s.ingest_raw(args[0], args[1]))
    elif cmd == "inspect":
        print(json.dumps(inspect_html(args[0]), indent=2, ensure_ascii=False))
    elif cmd == "import-csv":
        print(s.import_csv(int(args[0]), args[1]))
    elif cmd == "report":
        print(json.dumps(s.report(), indent=2))
    elif cmd == "verify":
        v = s.verify(); print(json.dumps(v, indent=2, ensure_ascii=False)); return 0 if v["ok"] else 1
    else:
        print("comando desconhecido"); return 2
    return 0


if __name__ == "__main__":
    sys.exit(_main(sys.argv))
