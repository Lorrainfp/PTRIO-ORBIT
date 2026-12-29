#!/usr/bin/env python3
"""Read-only verification of the PT-RIO legacy migration in Supabase."""
import json, os, re, sys, urllib.request
from pathlib import Path

base = os.environ["SUPABASE_URL"].rstrip("/")
key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
report_path = os.environ.get("MIGRATION_REPORT", "migration-report/orbit-migration-report.json")
with open(report_path, encoding="utf-8") as f:
    report = json.load(f)
with open("reconciliation-catchup.json", encoding="utf-8") as f:
    catchup = json.load(f)

def request(path):
    req = urllib.request.Request(
        base + "/rest/v1/" + path,
        headers={"apikey": key, "Authorization": "Bearer " + key},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.loads(response.read() or b"[]")

def count(path):
    req = urllib.request.Request(
        base + "/rest/v1/" + path,
        headers={
            "apikey": key,
            "Authorization": "Bearer " + key,
            "Prefer": "count=exact",
            "Range": "0-0",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        match = re.search(r"/(\d+)$", response.headers.get("Content-Range", ""))
        if not match:
            raise RuntimeError("Supabase não retornou Content-Range exato para " + path.split("?")[0])
        return int(match.group(1))

queries = {
    "raw_captures_total": "orbit_raw_captures?select=id",
    "legacy_database_observations": "orbit_source_observations?select=id&parser_version=eq.legacy_database_v1",
    "legacy_html_observations": "orbit_source_observations?select=id&parser_version=eq.legacy_html_parser_v1",
    "quarantine_with_dedupe_key": "orbit_quarantine?select=id&dedupe_key=not.is.null",
    "archive_total": "orbit_legacy_archive?select=id",
    "archive_data_db": "orbit_legacy_archive?select=id&dataset_code=eq.LEGACY_DATA_DB",
    "archive_lab_db": "orbit_legacy_archive?select=id&dataset_code=eq.LEGACY_LAB_DB",
    "archive_lab_backup": "orbit_legacy_archive?select=id&dataset_code=eq.LEGACY_LAB_DB_PRE_TARGETS",
    "archive_jsonl": "orbit_legacy_archive?select=id&dataset_code=eq.LEGACY_JSONL",
    "reconciliation_audit_events": "orbit_audit_events?select=id&action=eq.RECONCILE",
}
actual = {name: count(path) for name, path in queries.items()}

universes = {}
for universe in ("PTI_REGULAR", "FEDERAL_OFICIAL", "DESCONHECIDA"):
    row = {
        "universe": universe,
        "events_total": count(f"orbit_draw_events?select=id&universe=eq.{universe}"),
    }
    for status in ("OFFICIAL_CONFIRMED", "CONSENSUS_SECONDARY", "CONFLICT",
                   "PENDING_RECONCILIATION", "INCOMPLETE", "SINGLE_SOURCE_ARCHIVE"):
        row["events_" + status.lower()] = count(
            f"orbit_draw_events?select=id&universe=eq.{universe}&status=eq.{status}"
        )
    universes[universe] = row

first = request("orbit_source_observations?select=draw_date&universe=eq.PTI_REGULAR&order=draw_date.asc&limit=1")
last = request("orbit_source_observations?select=draw_date&universe=eq.PTI_REGULAR&order=draw_date.desc&limit=1")
date_from = first[0]["draw_date"] if first else None
date_to = last[0]["draw_date"] if last else None

expected_reconciled = int(catchup.get("events_reconciled", 0))
parsed_html = int(report.get("raw_in_observations", 0))
persisted_html = actual["legacy_html_observations"]
regular_events = universes["PTI_REGULAR"]["events_total"]
result = {
    "verification_mode": "READ_ONLY_LIVE_DATABASE_AFTER_COMPLETE_RECONCILIATION",
    "migration_report": report,
    "reconciliation": catchup,
    "database_counts": actual,
    "legacy_html_rows_deduplicated": max(0, parsed_html - persisted_html),
    "historical_coverage_by_universe": list(universes.values()),
    "pti_regular_observation_date_range": {"from": date_from, "to": date_to},
    "checks": {
        "migration_report_has_zero_errors": len(report.get("errors", [])) == 0,
        "raw_sources_persisted": actual["raw_captures_total"] >= int(report.get("raw_sources", 0)),
        "legacy_database_observations_persisted": actual["legacy_database_observations"] >= int(report.get("legacy_observations", 0)),
        "legacy_html_evidence_persisted_and_deduplicated": 0 < persisted_html <= parsed_html,
        "quarantine_rows_persisted": actual["quarantine_with_dedupe_key"] >= int(report.get("quarantine", 0)),
        "legacy_archive_persisted": actual["archive_total"] >= int(report.get("archive_records", 0)),
        "archive_datasets_present": sum(actual[k] for k in ("archive_data_db", "archive_lab_db", "archive_lab_backup", "archive_jsonl")) > 0,
        "complete_reconciliation_reported": expected_reconciled > 0,
        "database_events_cover_reconciliation": regular_events >= expected_reconciled,
        "reconciliation_audit_events_cover_report": actual["reconciliation_audit_events"] >= expected_reconciled,
        "pti_regular_history_present": regular_events > 0 and date_from is not None and date_to is not None,
    },
}
result["all_checks_passed"] = all(result["checks"].values())
print("ORBIT_LIVE_DATABASE_VERIFICATION_BEGIN")
print(json.dumps(result, ensure_ascii=False, indent=2))
Path("database-verification.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
print("ORBIT_LIVE_DATABASE_VERIFICATION_END")
if not result["all_checks_passed"]:
    sys.exit(2)
