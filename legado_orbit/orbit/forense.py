#!/usr/bin/env python3
"""Auditoria forense somente leitura dos resultados e HTMLs originais do PT-RIO ORBIT.

Uso:
  python3 orbit/forense.py . [pasta_saida]

Nao altera SQLite, observacoes, fontes brutas ou arquivos HTML originais.
"""
import csv
import hashlib
import html
import json
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta


def ro(path):
    return sqlite3.connect("file:" + os.path.abspath(path) + "?mode=ro", uri=True)


def grupo_calculado(milhar):
    s = str(milhar or "").strip().zfill(4)
    if not re.fullmatch(r"\d{4}", s):
        return None
    n = int(s[-2:])
    return 25 if n == 0 else ((n - 1) // 4) + 1


def captured_at(name):
    m = re.search(r"(20\d{6}T\d{6}Z)", str(name or ""))
    if not m:
        return None
    try:
        return datetime.strptime(m.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).isoformat()
    except ValueError:
        return None


def epoch_utc(value):
    try:
        return datetime.fromtimestamp(int(value), timezone.utc).isoformat()
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def is_temporally_quarantined(row):
    captured = row.get("captured_at_utc")
    if not captured:
        return False
    try:
        local_tz = timezone(timedelta(hours=-3))
        capture_dt = datetime.fromisoformat(captured).astimezone(local_tz)
        event_dt = datetime.strptime(
            f"{row['draw_date']} {row['draw_time']}", "%Y-%m-%d %H:%M"
        ).replace(tzinfo=local_tz)
        return capture_dt < event_dt
    except (KeyError, TypeError, ValueError):
        return False


def rejected_is_placeholder(row):
    try:
        value = json.loads(row.get("row_json") or "{}")
    except (TypeError, ValueError):
        return False
    return str(value.get("milhar", "")).strip() == "0000"


def diagnose_zero_rows(root, source_name, text, original_name=None):
    """Distingue ausência de resultado atual de falha de extração."""
    if not text:
        return {"classification": "HTML_INDISPONIVEL", "parsed_rows": 0,
                "labels": 0, "ignored_tables": 0}
    runtime = os.path.join(root, "runtime")
    if runtime not in sys.path:
        sys.path.insert(0, runtime)
    try:
        from ptrio_parsers import PARSERS
        entry = PARSERS.get(str(source_name or "").strip().upper())
        if not entry:
            return {"classification": "FONTE_SEM_PARSER_REGISTRADO", "parsed_rows": 0,
                    "labels": 0, "ignored_tables": 0}
        parsed = entry[1](text)
        rows = len(parsed.get("rows", []))
        labels = len(parsed.get("labels", []))
        ignored = int(parsed.get("ignored_tables", 0))
        if rows:
            kind = "PARSER_REPROCESSA_LINHAS_VALIDAS"
        elif labels:
            kind = "ROTULO_DE_RESULTADO_SEM_LINHAS_VALIDAS"
        elif ignored:
            kind = "TABELAS_PRESENTES_SEM_RECONHECIMENTO"
        else:
            kind = "SEM_RESULTADO_PT_RIO_RECONHECIDO"
        result = {"classification": kind, "parsed_rows": rows,
                  "labels": labels, "ignored_tables": ignored}
        source = str(source_name or "").strip().upper()
        if source == "PIXNOBICHO":
            normalized = text.replace("\\", "")
            m = re.search(
                r'"pt-rio"\s*:\s*\{\s*"prizes"\s*:\s*\{[\s\S]{0,5000}?'
                r'"lastResult"\s*:\s*\{\s*"time"\s*:\s*"([^"]+)"\s*,\s*'
                r'"date"\s*:\s*"([^"]+)"',
                normalized, re.I
            )
            capture = captured_at(original_name)
            if m and capture:
                try:
                    last_date = None
                    for date_format in ("%Y-%m-%d", "%d-%m-%y", "%d/%m/%Y"):
                        try:
                            last_date = datetime.strptime(m.group(2), date_format).date()
                            break
                        except ValueError:
                            continue
                    if last_date is None:
                        raise ValueError("formato de data não reconhecido")
                    capture_date = datetime.fromisoformat(capture).astimezone(
                        timezone(timedelta(hours=-3))
                    ).date()
                    result["source_last_result_date"] = last_date.isoformat()
                    result["source_last_result_time"] = m.group(1)
                    if last_date < capture_date:
                        result["classification"] = "SEM_RESULTADO_ATUAL_NO_CAPTURA"
                        result["evidence"] = (
                            f"último resultado PT-RIO da página em {last_date.isoformat()} "
                            f"{m.group(1)}, anterior à captura de {capture_date.isoformat()}"
                        )
                    elif last_date == capture_date:
                        result["classification"] = "RESULTADO_ATUAL_EMBEDDED_NAO_PARSEADO"
                        result["evidence"] = "a página contém resultado PT-RIO da própria data, mas o parser não extraiu linhas"
                except ValueError:
                    result["evidence"] = "data do último resultado PT-RIO não pôde ser validada"
        elif source == "RESULTADO_FACIL" and re.search(
                r'Nenhum\s+Resultado\s+Encontrado', text, re.I):
            result["classification"] = "SEM_RESULTADO_ATUAL_NO_CAPTURA"
            result["evidence"] = "HTML exibe explicitamente Nenhum Resultado Encontrado"
        return result
    except Exception as exc:
        return {"classification": "ERRO_NO_DIAGNOSTICO_" + type(exc).__name__,
                "parsed_rows": 0, "labels": 0, "ignored_tables": 0}


def resolve_raw(root, stored_rel):
    rel = str(stored_rel or "")
    if not rel:
        return None
    rel = rel.replace("\\", "/")
    if os.path.isabs(rel) or ".." in rel.split("/"):
        return None
    candidates = [
        os.path.join(root, "data", "store", rel),
        os.path.join(root, "data", rel),
        os.path.join(root, rel),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return candidates[0]


def read_rows(db_path):
    con = ro(db_path)
    con.row_factory = sqlite3.Row
    raw_cols = {r["name"] for r in con.execute("PRAGMA table_info(raw_sources)")}
    obs_cols = {r["name"] for r in con.execute("PRAGMA table_info(observations)")}
    required_raw = {"id", "source_name", "original_name", "sha256", "stored_rel"}
    required_obs = {"raw_id", "draw_date", "draw_time", "position", "milhar", "grupo", "banca"}
    if not required_raw.issubset(raw_cols):
        raise RuntimeError("raw_sources sem colunas: " + ", ".join(sorted(required_raw - raw_cols)))
    if not required_obs.issubset(obs_cols):
        raise RuntimeError("observations sem colunas: " + ", ".join(sorted(required_obs - obs_cols)))
    run_expr = "o.run_id" if "run_id" in obs_cols else "NULL AS run_id"
    ingest_expr = "r.ingested_at" if "ingested_at" in raw_cols else "NULL AS ingested_at"
    sql = (
        "SELECT o.id AS observation_id,o.draw_date,o.draw_time,o.position,o.milhar,o.grupo,o.banca," + run_expr + ","
        "r.id AS raw_id,r.source_name,r.original_name,r.sha256,r.stored_rel," + ingest_expr + " "
        "FROM observations o JOIN raw_sources r ON r.id=o.raw_id "
        "ORDER BY o.draw_date,o.draw_time,o.position,r.source_name,r.id"
    )
    rows = [dict(r) for r in con.execute(sql)]
    con.close()
    return rows


def load_raw_info(root, raw_source):
    p = resolve_raw(root, raw_source.get("stored_rel"))
    entry = {"raw_path": p, "raw_exists": bool(p and os.path.isfile(p) and not os.path.islink(p)),
             "raw_symlink": bool(p and os.path.islink(p)), "sha256_actual": None,
             "hash_ok": None, "text": None, "read_error": None}
    if entry["raw_symlink"]:
        entry["read_error"] = "symlink recusado"
    elif entry["raw_exists"]:
        try:
            with open(p, "rb") as fh:
                data = fh.read()
            entry["sha256_actual"] = hashlib.sha256(data).hexdigest()
            entry["hash_ok"] = entry["sha256_actual"].lower() == str(raw_source.get("sha256") or "").lower()
            entry["text"] = data.decode("utf-8", "replace")
        except Exception as e:
            entry["read_error"] = type(e).__name__ + ": " + str(e)
    return entry


def inspect_raw(root, row, cache=None):
    cache = cache if cache is not None else {}
    rid = row.get("raw_id")
    if rid not in cache:
        cache[rid] = load_raw_info(root, row)
    entry = cache[rid]
    out = {"raw_path": entry["raw_path"], "raw_exists": entry["raw_exists"],
           "raw_symlink": entry["raw_symlink"], "sha256_expected": row.get("sha256"),
           "sha256_actual": entry["sha256_actual"], "hash_ok": entry["hash_ok"],
           "html_contains_milhar": None, "html_context": ""}
    if entry["read_error"]:
        out["read_error"] = entry["read_error"]
        return out
    if not entry["raw_exists"]:
        return out
    m = str(row.get("milhar") or "").zfill(4)
    match = re.search(re.escape(m), entry["text"])
    out["html_contains_milhar"] = bool(match)
    if match:
        a, b = max(0, match.start() - 100), min(len(entry["text"]), match.end() + 100)
        out["html_context"] = re.sub(r"\s+", " ", entry["text"][a:b])[:240]
    return out


def read_rejected_rows(db_path):
    con = ro(db_path)
    con.row_factory = sqlite3.Row
    try:
        rows = [dict(r) for r in con.execute(
            "SELECT rr.id AS rejected_id,pr.raw_id,rs.source_name,rs.original_name,"
            "pr.parser_name,pr.parser_version,pr.run_at,rr.row_number,rr.reason,rr.row_json "
            "FROM rejected_rows rr JOIN parse_runs pr ON pr.id=rr.run_id "
            "JOIN raw_sources rs ON rs.id=pr.raw_id ORDER BY pr.raw_id,rr.row_number,rr.id"
        )]
    except sqlite3.OperationalError:
        rows = []
    con.close()
    return rows


def audit(root):
    db = os.path.join(root, "data", "store", "data.db")
    if not os.path.isfile(db):
        raise FileNotFoundError("Banco nao encontrado: " + db)
    rows = read_rows(db)
    rejected_rows = read_rejected_rows(db)
    con = ro(db)
    con.row_factory = sqlite3.Row
    try:
        quarantine_ids = {int(r[0]) for r in con.execute("SELECT observation_id FROM quarantine")}
    except sqlite3.OperationalError:
        quarantine_ids = set()
    raw_cols = {r["name"] for r in con.execute("PRAGMA table_info(raw_sources)")}
    ingest_expr = "ingested_at" if "ingested_at" in raw_cols else "NULL AS ingested_at"
    raw_sources = [dict(r) for r in con.execute(
        "SELECT id,source_name,original_name,sha256,stored_rel," + ingest_expr +
        " FROM raw_sources ORDER BY id"
    )]
    try:
        parse_rows = con.execute(
            "SELECT raw_id,COUNT(*),COALESCE(SUM(rows_ok),0),COALESCE(SUM(rows_rejected),0) "
            "FROM parse_runs GROUP BY raw_id"
        ).fetchall()
    except sqlite3.OperationalError:
        parse_rows = []
    con.close()
    parse_stats = {r[0]: {"runs": r[1], "ok": r[2], "rejected": r[3]} for r in parse_rows}
    obs_count = Counter(x["raw_id"] for x in rows)
    raw_cache = {x["id"]: load_raw_info(root, x) for x in raw_sources}
    raw_by_id = {x["id"]: x for x in raw_sources}

    groups = defaultdict(list)
    source_values = defaultdict(lambda: defaultdict(set))
    for row in rows:
        row["milhar"] = str(row.get("milhar") or "").zfill(4)
        row["grupo_calculado"] = grupo_calculado(row["milhar"])
        row["grupo_confere"] = row["grupo_calculado"] is not None and int(row.get("grupo") or -1) == row["grupo_calculado"]
        row["captured_at_utc"] = captured_at(row.get("original_name"))
        raw_meta = raw_by_id.get(row["raw_id"], {})
        row["ingested_at_utc"] = epoch_utc(raw_meta.get("ingested_at"))
        row["temporal_evidence_utc"] = row["captured_at_utc"] or row["ingested_at_utc"]
        row["capture_time_basis"] = ("filename_timestamp" if row["captured_at_utc"]
                                     else "ingested_at_only" if row["ingested_at_utc"]
                                     else "unavailable")
        row["is_quarantined"] = int(row["observation_id"]) in quarantine_ids
        row["is_temporally_quarantined"] = is_temporally_quarantined(row)
        row.update(inspect_raw(root, row, raw_cache))
        key = (row["banca"], row["draw_date"], row["draw_time"], int(row["position"]))
        groups[key].append(row)
        source_values[(row["source_name"], key)][row["milhar"]].add(row["raw_id"])

    events = []
    for key, items in sorted(groups.items()):
        vals = defaultdict(list)
        for x in items:
            vals[x["milhar"]].append(x)
        sources_by_value = {
            v: sorted({x["source_name"] for x in xs}) for v, xs in vals.items()
        }
        counts = {v: len(xs) for v, xs in vals.items()}
        ordered = sorted(items, key=lambda x: (x.get("temporal_evidence_utc") or "", x["raw_id"]))
        earliest = ordered[0]["milhar"] if ordered else None
        latest = ordered[-1]["milhar"] if ordered else None
        events.append({
            "banca": key[0], "draw_date": key[1], "draw_time": key[2], "position": key[3],
            "distinct_values": sorted(vals),
            "distinct_value_count": len(vals),
            "capture_count": len(items),
            "distinct_source_count": len({x["source_name"] for x in items}),
            "sources_by_value": sources_by_value,
            "counts_by_value": counts,
            "earliest_value": earliest, "latest_value": latest,
            "temporal_change": len(vals) > 1 and earliest != latest,
            "status": "DIVERGENCIA" if len(vals) > 1 else "CONVERGENTE_NAS_COLETAS",
            "observations": items,
        })

    source_conflicts = []
    for (source, key), values in source_values.items():
        if len(values) > 1:
            source_conflicts.append({
                "source_name": source, "banca": key[0], "draw_date": key[1], "draw_time": key[2],
                "position": key[3], "values": sorted(values),
            })

    raw_file_details = []
    for raw in raw_sources:
        info = raw_cache[raw["id"]]
        stats = parse_stats.get(raw["id"], {"runs": 0, "ok": 0, "rejected": 0})
        zero_diag = (diagnose_zero_rows(root, raw["source_name"], info["text"], raw["original_name"])
                     if stats["runs"] > 0 and stats["ok"] == 0 else None)
        raw_rejected = [x for x in rejected_rows if x["raw_id"] == raw["id"]]
        if zero_diag and raw_rejected and all(rejected_is_placeholder(x) for x in raw_rejected):
            zero_diag["classification"] = "PLACEHOLDERS_0000_SEM_RESULTADO"
            zero_diag["evidence"] = f"{len(raw_rejected)} linhas rejeitadas; todas são placeholders 0000"
        raw_file_details.append({
            "raw_id": raw["id"], "source_name": raw["source_name"],
            "zero_row_diagnostic": zero_diag,
            "original_name": raw["original_name"], "stored_rel": raw["stored_rel"],
            "sha256_expected": raw["sha256"], "sha256_actual": info["sha256_actual"],
            "raw_exists": info["raw_exists"], "raw_symlink": info["raw_symlink"],
            "hash_ok": info["hash_ok"], "read_error": info["read_error"],
            "observation_count": obs_count.get(raw["id"], 0),
            "quarantined_observations": sum(1 for x in rows if x["raw_id"] == raw["id"] and x["is_quarantined"]),
            "temporal_quarantined_observations": sum(1 for x in rows if x["raw_id"] == raw["id"] and x["is_temporally_quarantined"]),
            "parse_runs": stats["runs"], "rows_ok": stats["ok"], "rows_rejected": stats["rejected"],
            "captured_at_utc": captured_at(raw["original_name"]),
            "ingested_at_utc": epoch_utc(raw.get("ingested_at")),
            "temporal_evidence_utc": captured_at(raw["original_name"]) or epoch_utc(raw.get("ingested_at")),
            "capture_time_basis": ("filename_timestamp" if captured_at(raw["original_name"])
                                   else "ingested_at_only" if epoch_utc(raw.get("ingested_at"))
                                   else "unavailable"),
        })

    total = len(rows)
    missing_raw = sum(not x["raw_exists"] and not x["raw_symlink"] for x in raw_file_details)
    symlink_raw = sum(x["raw_symlink"] for x in raw_file_details)
    hash_bad = sum(x["hash_ok"] is False for x in raw_file_details)
    repeated_observations = sum(max(0, e["capture_count"] - e["distinct_value_count"]) for e in events)
    html_missing = sum(x["html_contains_milhar"] is False for x in rows if x["raw_exists"])
    group_bad = sum(not x["grupo_confere"] for x in rows)
    summary = {
        "observations": total,
        "quarantined_observations": sum(bool(x["is_quarantined"]) for x in rows),
        "temporal_quarantined_observations": sum(bool(x["is_temporally_quarantined"]) for x in rows),
        "events": len(events),
        "divergent_events": sum(e["distinct_value_count"] > 1 for e in events),
        "same_source_conflicts": len(source_conflicts),
        "raw_files": len(raw_sources),
        "raw_missing_files": missing_raw,
        "raw_symlink_files": symlink_raw,
        "raw_unreferenced_files": sum(x["observation_count"] == 0 for x in raw_file_details),
        "raw_without_parse_run": sum(x["parse_runs"] == 0 for x in raw_file_details),
        "raw_unparsed_ids": [x["raw_id"] for x in raw_file_details if x["parse_runs"] == 0],
        "raw_parsed_zero_rows": sum(x["parse_runs"] > 0 and x["rows_ok"] == 0 for x in raw_file_details),
        "parse_rows_rejected": sum(x["rows_rejected"] for x in raw_file_details),
        "repeated_observations": repeated_observations,
        "hash_mismatch_files": hash_bad,
        "milhar_not_found_observations": html_missing,
        "group_mismatch_observations": group_bad,
        "sources": sorted({x["source_name"] for x in raw_sources}),
        "read_only": True,
    }
    return {"summary": summary, "events": events, "source_conflicts": source_conflicts,
            "raw_file_details": raw_file_details, "rejected_rows": rejected_rows}


def render_html(report):
    s = report["summary"]
    esc = html.escape
    cards = "".join(
        "<div class='k'><b>" + esc(str(v)) + "</b><span>" + esc(k) + "</span></div>"
        for k, v in [
            ("Observacoes", s["observations"]), ("Posicoes auditadas", s["events"]),
            ("Repeticoes do mesmo valor", s["repeated_observations"]),
            ("Posicoes divergentes", s["divergent_events"]),
            ("Conflitos na mesma fonte", s["same_source_conflicts"]),
            ("Arquivos brutos", s["raw_files"]), ("HTMLs ausentes", s["raw_missing_files"]),
            ("HTMLs com symlink", s["raw_symlink_files"]),
            ("Sem observacoes", s["raw_unreferenced_files"]),
            ("Sem parse registrado", s["raw_without_parse_run"]),
            ("Parse sem linhas validas", s["raw_parsed_zero_rows"]),
            ("Linhas rejeitadas", s["parse_rows_rejected"]),
            ("Hashes divergentes", s["hash_mismatch_files"]),
            ("Milhar nao localizada (observacoes)", s["milhar_not_found_observations"]),
            ("Grupos inconsistentes (observacoes)", s["group_mismatch_observations"]),
        ]
    )
    trs = []
    for e in report["events"]:
        if e["distinct_value_count"] <= 1:
            continue
        vals = []
        for v in e["distinct_values"]:
            src = ", ".join(e["sources_by_value"].get(v, []))
            vals.append(v + " (" + src + "; " + str(e["counts_by_value"].get(v, 0)) + " coletas)")
        trs.append(
            "<tr><td>" + esc(e["banca"]) + "</td><td>" + esc(e["draw_date"]) + "</td><td>" + esc(e["draw_time"]) +
            "</td><td>" + str(e["position"]) + "</td><td>" + esc(" | ".join(vals)) +
            "</td><td>" + esc(str(e["earliest_value"])) + " → " + esc(str(e["latest_value"])) +
            "</td></tr>"
        )
    detail = []
    for e in report["events"]:
        for x in e["observations"]:
            detail.append(
                "<tr><td>" + esc(x["banca"]) + "</td><td>" +
                esc(x["draw_date"] + " " + x["draw_time"]) + "</td><td>" +
                str(x["position"]) + "</td><td>" + esc(x["milhar"]) + "</td><td>" +
                esc(x["source_name"]) + "</td><td>" + esc(str(x.get("run_id") or "-")) +
                "</td><td>" + esc(str(x["raw_id"])) + "</td><td>" +
                esc(str(x.get("captured_at_utc") or "-")) + "</td><td>" +
                esc(str(x.get("ingested_at_utc") or "-")) + "</td><td>" +
                esc(str(x.get("capture_time_basis") or "-")) + "</td><td>" +
                ("SIM" if x.get("is_quarantined") else "NAO") + "</td><td>" +
                ("SIM" if x.get("is_temporally_quarantined") else "NAO") + "</td><td>" +
                ("OK" if x["hash_ok"] else ("FALHA" if x["hash_ok"] is False else "AUSENTE")) +
                "</td><td>" + ("SIM" if x["html_contains_milhar"] else ("NAO" if x["html_contains_milhar"] is False else "-")) +
                "</td><td>" + esc(x.get("html_context", "")) + "</td><td>" +
                ("OK" if x["grupo_confere"] else "DIVERGE") + "</td></tr>"
            )
    rejected_trs = []
    for x in report["rejected_rows"]:
        rejected_trs.append(
            "<tr><td>" + str(x["raw_id"]) + "</td><td>" + esc(x["source_name"]) +
            "</td><td>" + esc(x["original_name"]) + "</td><td>" + esc(x["parser_name"]) +
            "</td><td>" + str(x["row_number"]) + "</td><td>" + esc(x["reason"]) +
            "</td><td><code>" + esc(x["row_json"]) + "</code></td></tr>"
        )
    raw_trs = []
    for x in report["raw_file_details"]:
        estado = "SYMLINK" if x["raw_symlink"] else ("OK" if x["raw_exists"] else "AUSENTE")
        sha = "OK" if x["hash_ok"] else ("FALHA" if x["hash_ok"] is False else "—")
        raw_trs.append(
            "<tr><td>" + str(x["raw_id"]) + "</td><td>" + esc(x["source_name"]) +
            "</td><td>" + esc(x["original_name"]) + "</td><td>" + esc(x["stored_rel"]) +
            "</td><td>" + estado + "</td><td>" + sha + "</td><td>" +
            str(x["observation_count"]) + "</td><td>" + str(x["quarantined_observations"]) +
            "</td><td>" + str(x["temporal_quarantined_observations"]) +
            "</td><td>" + str(x["parse_runs"]) +
            "</td><td>" + str(x["rows_ok"]) + "</td><td>" + str(x["rows_rejected"]) +
            "</td><td>" + esc((x.get("zero_row_diagnostic") or {}).get("classification", "—")) +
            "</td><td>" + str((x.get("zero_row_diagnostic") or {}).get("labels", "—")) +
            "</td><td>" + str((x.get("zero_row_diagnostic") or {}).get("ignored_tables", "—")) +
            "</td><td>" + esc((x.get("zero_row_diagnostic") or {}).get("evidence", "—")) +
            "</td></tr>"
        )
    from painel_tema import CSS_DOCUMENTOS
    return """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>PT-RIO - auditoria forense</title></head>
<style>""" + CSS_DOCUMENTOS + """</style><body><main><header><h1>PT-RIO ORBIT — auditoria forense</h1>
<p class="sub">Somente leitura. Nenhum resultado, banco ou HTML original foi alterado. Horários de captura em UTC.</p></header>
<div class="grid">""" + cards + """</div>
<section><h2>Posicoes divergentes</h2><p class="note">Contagem de coletas mede repeticao, nao independencia estatistica. Fontes podem compartilhar o mesmo fornecedor.</p>
<table><tr><th>Banca</th><th>Sorteio</th><th>Horario</th><th>Pos.</th><th>Valores e fontes</th><th>Primeiro → ultimo</th></tr>""" + "".join(trs) + """</table></section>
<section><h2>Evidencias por observacao</h2><table><tr><th>Banca</th><th>Sorteio</th><th>Pos.</th><th>Milhar</th><th>Fonte</th><th>Run</th><th>Raw</th><th>Captura UTC</th><th>Ingestão UTC</th><th>Base temporal</th><th>Quarentena</th><th>Quarentena temporal</th><th>SHA</th><th>Milhar no HTML</th><th>Trecho HTML</th><th>Grupo</th></tr>""" + "".join(detail) + """</table></section>
<section><h2>Inventario completo de arquivos brutos</h2><table><tr><th>Raw ID</th><th>Fonte</th><th>Arquivo original</th><th>Caminho</th><th>Arquivo</th><th>SHA</th><th>Observacoes</th><th>Em quarentena</th><th>Quarentena temporal</th><th>Execucoes parser</th><th>Linhas validas</th><th>Rejeitadas</th><th>Diagnostico zero linhas</th><th>Rotulos</th><th>Tabelas ignoradas</th><th>Evidência</th></tr>""" + "".join(raw_trs) + """</table></section>
<section><h2>Linhas rejeitadas pelo parser</h2><table><tr><th>Raw ID</th><th>Fonte</th><th>Arquivo</th><th>Parser</th><th>Linha</th><th>Motivo</th><th>Dados</th></tr>""" + "".join(rejected_trs) + """</table></section>
<section><h2>Conflitos dentro da mesma fonte</h2><ul>""" + "".join(
        "<li>" + esc(x["source_name"]) + " — " + esc(x["banca"]) + " — " + esc(x["draw_date"]) + " " +
        esc(x["draw_time"]) + " pos. " + str(x["position"]) + ": " +
        esc(", ".join(x["values"])) + "</li>" for x in report["source_conflicts"]
    ) + """</ul></section></main></body></html>"""


def gerar(root, outdir=None):
    report = audit(root)
    outdir = outdir or os.path.join(root, "site")
    os.makedirs(outdir, exist_ok=True)
    json_path = os.path.join(outdir, "forense.json")
    html_path = os.path.join(outdir, "forense.html")
    txt_path = os.path.join(outdir, "forense_resumo.txt")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(render_html(report))
    s = report["summary"]
    with open(txt_path, "w", encoding="utf-8") as f:
        for k, v in s.items():
            f.write(str(k) + ": " + str(v) + "\n")
        for e in report["events"]:
            if e["distinct_value_count"] > 1:
                f.write(
                    "DIVERGENCIA " + e["draw_date"] + " " + e["draw_time"] +
                    " pos=" + str(e["position"]) + " valores=" +
                    ",".join(e["distinct_values"]) + "\n"
                )
    return report, html_path


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    out = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
    report, path = gerar(root, out)
    print("AUDITORIA FORENSE — SOMENTE LEITURA")
    for k, v in report["summary"].items():
        print(k + ": " + str(v))
    print("HTML:", path)
    for x in report["raw_file_details"]:
        if x["parse_runs"] == 0:
            print("RAW_SEM_PARSE:", x["raw_id"], x["source_name"], x["original_name"], x["stored_rel"])
        elif x["rows_rejected"]:
            print("RAW_COM_REJEICAO:", x["raw_id"], x["source_name"], x["original_name"],
                  "validas=", x["rows_ok"], "rejeitadas=", x["rows_rejected"])
    for x in report["rejected_rows"]:
        print("LINHA_REJEITADA:", x["raw_id"], x["source_name"], x["original_name"],
              "linha=", x["row_number"], "motivo=", x["reason"], "dados=", x["row_json"])
    print("JSON:", os.path.join(out or os.path.join(root, "site"), "forense.json"))


if __name__ == "__main__":
    main()
