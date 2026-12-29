#!/usr/bin/env python3
"""Read-only verification of the PT-RIO legacy migration in Supabase."""
import json, os, re, sys, urllib.request

base = os.environ["SUPABASE_URL"].rstrip("/")
key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
report_path = os.environ.get("MIGRATION_REPORT", "migration-report/orbit-migration-report.json")
with open(report_path, encoding="utf-8") as f:
    report = json.load(f)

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
        content_range = response.headers.get("Content-Range", "")
        match = re.search(r"/(\\d+)$", content_range)
        if not match:
            raise RuntimeError("Supabase não retornou Content-Range exato para " + path.split("?")[0])
        return int(match.group(1))

checks = {
    "raw_captures_total": "orbit_raw_captures?select=id",
    "legacy_database_observations": "orbit_source_observations?select=id&parser_version=eq.legacy_database_v1",
    "legacy_html_observations": "orbit_source_observations?select=id&parser_version=eq.legacy_html_parser_v1",
    "quarantine_with_dedupe_key": "orbit_quarantine?select=id&dedupe_key=not.is.null",
    "archive_data_db": "orbit_legacy_archive?select=id&dataset_code=eq.LEGACY_DATA_DB",
    "archive_lab_db": "orbit_legacy_archive?select=id&dataset_code=eq.LEGACY_LAB_DB",
    "archive_lab_backup": "orbit_legacy_archive?select=id&dataset_code=eq.LEGACY_LAB_DB_PRE_TARGETS",
    "archive_jsonl": "orbit_legacy_archive?select=id&dataset_code=eq.LEGACY_JSONL",
    "regular_events_total": "orbit_draw_events?select=id&universe=eq.PTI_REGULAR",
    "reconciliation_audit_events": "orbit_audit_events?select=id&action=eq.RECONCILE",
}
actual = {name: count(path) for name, path in checks.items()}
result = {
    "verification_mode": "READ_ONLY_LIVE_DATABASE",
    "migration_report": report,
    "database_counts": actual,
    "checks": {
        "migration_report_has_zero_errors": len(report.get("errors", [])) == 0,
        "legacy_database_observations_present": actual["legacy_database_observations"] > 0,
        "legacy_archive_present": sum(actual[k] for k in ("archive_data_db", "archive_lab_db", "archive_lab_backup", "archive_jsonl")) > 0,
        "reconciled_events_present": actual["reconciliation_audit_events"] >= int(report.get("reconciled_events", 0)),
    },
}
result["all_checks_passed"] = all(result["checks"].values())
print("ORBIT_LIVE_DATABASE_VERIFICATION_BEGIN")
print(json.dumps(result, ensure_ascii=False, indent=2))
print("ORBIT_LIVE_DATABASE_VERIFICATION_END")
if not result["all_checks_passed"]:
    sys.exit(2)
