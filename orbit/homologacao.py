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


def audit_gate(root):
    report = forense.audit(root)
    s = report["summary"]
    reasons = []
    temporal = []
    for event in report["events"]:
        try:
            draw = datetime.strptime(
                event["draw_date"] + " " + event["draw_time"],
                "%Y-%m-%d %H:%M"
            ).replace(tzinfo=TZ)
        except (KeyError, TypeError, ValueError):
            reasons.append("evento com data/horario invalido")
            continue
        for obs in event["observations"]:
            captured = obs.get("captured_at_utc")
            if not captured:
                temporal.append({"raw_id": obs.get("raw_id"), "reason": "captura_sem_timestamp"})
                continue
            try:
                captured_dt = datetime.fromisoformat(captured).astimezone(TZ)
            except ValueError:
                temporal.append({"raw_id": obs.get("raw_id"), "reason": "timestamp_invalido"})
                continue
            # Uma captura anterior ao horario programado nao pode comprovar o resultado.
            if captured_dt < draw:
                temporal.append({
                    "raw_id": obs.get("raw_id"),
                    "source": obs.get("source_name"),
                    "capture_local": captured_dt.isoformat(),
                    "event_local": draw.isoformat(),
                    "date": event["draw_date"],
                    "time": event["draw_time"],
                    "position": event["position"],
                    "milhar": obs["milhar"],
                })

    placeholders = [x for x in report["rejected_rows"] if _is_placeholder(x)]
    unresolved_rejections = len(report["rejected_rows"]) - len(placeholders)
    checks = {
        "raw_hash_mismatch": s["hash_mismatch_files"],
        "raw_missing": s["raw_missing_files"],
        "raw_symlinks": s["raw_symlink_files"],
        "raw_without_parse": s["raw_without_parse_run"],
        "raw_zero_valid_rows": s["raw_parsed_zero_rows"],
        "divergent_events": s["divergent_events"],
        "same_source_conflicts": s["same_source_conflicts"],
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
