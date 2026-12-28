#!/usr/bin/env python3
"""Gate fail-closed de homologacao dos dados PT-RIO. Somente leitura."""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import forense

TZ = ZoneInfo("America/Sao_Paulo")


def _is_placeholder(row):
    try:
        value = json.loads(row.get("row_json") or "{}")
    except (TypeError, ValueError):
        return False
    milhar = str(value.get("milhar", "")).strip()
    return milhar == "0000"


def temporal_issue(event, obs):
    try:
        draw = datetime.strptime(
            event["draw_date"] + " " + event["draw_time"],
            "%Y-%m-%d %H:%M"
        ).replace(tzinfo=TZ)
    except (KeyError, TypeError, ValueError):
        return {"raw_id": obs.get("raw_id"), "reason": "evento_com_data_horario_invalido"}
    captured = obs.get("captured_at_utc")
    basis = obs.get("capture_time_basis") or "filename_timestamp"
    if not captured:
        captured = obs.get("ingested_at_utc")
        basis = "ingested_at_only" if captured else "unavailable"
    if not captured:
        return {"raw_id": obs.get("raw_id"), "reason": "captura_sem_timestamp",
                "capture_basis": basis}
    try:
        captured_dt = datetime.fromisoformat(captured).astimezone(TZ)
    except (TypeError, ValueError):
        return {"raw_id": obs.get("raw_id"), "reason": "timestamp_invalido",
                "capture_basis": basis}
    # Uma captura anterior ao horario programado nao pode comprovar o resultado.
    if captured_dt < draw:
        return {
            "raw_id": obs.get("raw_id"),
            "source": obs.get("source_name"),
            "capture_local": captured_dt.isoformat(),
            "event_local": draw.isoformat(),
            "date": event["draw_date"],
            "time": event["draw_time"],
            "position": event["position"],
            "milhar": obs.get("milhar"),
            "reason": "captura_anterior_ao_evento",
            "capture_basis": basis,
        }
    return None


def _active_conflict_counts(report):
    active_events = 0
    source_values = {}
    for event in report["events"]:
        values = set()
        for obs in event["observations"]:
            if obs.get("is_quarantined", False) or obs.get("is_temporally_quarantined", False):
                continue
            values.add(str(obs.get("milhar") or ""))
            key = (obs.get("source_name"), event["banca"], event["draw_date"],
                   event["draw_time"], event["position"])
            source_values.setdefault(key, set()).add(str(obs.get("milhar") or ""))
        if len(values) > 1:
            active_events += 1
    active_source_conflicts = sum(len(values) > 1 for values in source_values.values())
    return active_events, active_source_conflicts


def _zero_row_status(report):
    zero_files = [x for x in report["raw_file_details"]
                  if x["parse_runs"] > 0 and x["rows_ok"] == 0]
    benign_classes = {"SEM_RESULTADO_ATUAL_NO_CAPTURA", "PLACEHOLDERS_0000_SEM_RESULTADO"}
    no_result = [x for x in zero_files
                 if (x.get("zero_row_diagnostic") or {}).get("classification") in benign_classes]
    return len(zero_files) - len(no_result), no_result


def audit_gate(root):
    report = forense.audit(root)
    s = report["summary"]
    reasons = []
    temporal = []
    temporal_quarantined = []
    for event in report["events"]:
        for obs in event["observations"]:
            issue = temporal_issue(event, obs)
            if issue:
                if issue.get("reason") == "captura_anterior_ao_evento" and (
                        obs.get("is_quarantined", False) or obs.get("is_temporally_quarantined", False)):
                    temporal_quarantined.append(issue)
                else:
                    temporal.append(issue)

    placeholders = [x for x in report["rejected_rows"] if _is_placeholder(x)]
    unresolved_rejections = len(report["rejected_rows"]) - len(placeholders)
    unresolved_zero_rows, no_result_files = _zero_row_status(report)
    active_divergent, active_same_source = _active_conflict_counts(report)
    evidence_basis = {}
    for event in report["events"]:
        for obs in event["observations"]:
            basis = obs.get("capture_time_basis") or "unavailable"
            evidence_basis[basis] = evidence_basis.get(basis, 0) + 1
    checks = {
        "raw_hash_mismatch": s["hash_mismatch_files"],
        "raw_missing": s["raw_missing_files"],
        "raw_symlinks": s["raw_symlink_files"],
        "raw_without_parse": s["raw_without_parse_run"],
        "raw_zero_valid_rows": unresolved_zero_rows,
        "divergent_events": active_divergent,
        "same_source_conflicts": active_same_source,
        "group_mismatch_observations": s["group_mismatch_observations"],
        "milhar_missing_from_html": s["milhar_not_found_observations"],
        "unresolved_rejected_rows": unresolved_rejections,
        "pre_draw_or_unverifiable_observations": len(temporal),
    }
    for name, count in checks.items():
        if count:
            reasons.append(f"{name}={count}")
    result = {
        "status": "BLOCKED" if reasons else "PASS",
        "read_only": True,
        "checks": checks,
        "placeholder_0000_rows_classified_as_no_result": len(placeholders),
        "no_result_raw_files_classified": len(no_result_files),
        "no_result_raw_ids": [x["raw_id"] for x in no_result_files],
        "pre_draw_observations_quarantined": len(temporal_quarantined),
        "pre_draw_quarantined_evidence": temporal_quarantined,
        "quarantined_divergent_events": max(0, s["divergent_events"] - active_divergent),
        "quarantined_same_source_conflicts": max(0, s["same_source_conflicts"] - active_same_source),
        "temporal_evidence_basis_counts": evidence_basis,
        "temporal_evidence": temporal,
        "reasons": reasons,
    }
    return result


def main():
    root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
    out = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(root, "site", "homologacao.json")
    result = audit_gate(root)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
