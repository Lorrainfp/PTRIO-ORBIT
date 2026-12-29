#!/usr/bin/env python3
"""Capture non-secret Supabase/PostgreSQL recovery metadata and verify Auth row counts."""
from __future__ import annotations

import argparse
import base64
import json
import re
import subprocess
from pathlib import Path

SQL = r"""
CREATE TEMP TABLE orbit_auth_counts (table_name text PRIMARY KEY, row_count bigint NOT NULL);
DO $orbit$
DECLARE item record;
DECLARE n bigint;
BEGIN
  IF to_regnamespace('auth') IS NOT NULL THEN
    FOR item IN
      SELECT c.relname
      FROM pg_class c JOIN pg_namespace nsp ON nsp.oid=c.relnamespace
      WHERE nsp.nspname='auth' AND c.relkind IN ('r','p')
      ORDER BY c.relname
    LOOP
      EXECUTE format('SELECT count(*) FROM auth.%I', item.relname) INTO n;
      INSERT INTO orbit_auth_counts VALUES (item.relname, n);
    END LOOP;
  END IF;
END
$orbit$;

CREATE TEMP TABLE orbit_optional_inventory (kind text, item jsonb);
DO $orbit$
BEGIN
  IF to_regclass('cron.job') IS NOT NULL THEN
    EXECUTE $q$
      INSERT INTO orbit_optional_inventory
      SELECT 'cron_jobs', jsonb_build_object(
        'jobid', jobid, 'schedule', schedule, 'active', active,
        'command_fingerprint_md5', md5(command))
      FROM cron.job
    $q$;
  END IF;
  IF to_regclass('vault.secrets') IS NOT NULL THEN
    EXECUTE $q$
      INSERT INTO orbit_optional_inventory
      SELECT 'vault_secret_metadata', jsonb_build_object(
        'name', name, 'updated_at', updated_at)
      FROM vault.secrets
    $q$;
  END IF;
END
$orbit$;

SELECT jsonb_pretty(jsonb_build_object(
  'captured_at_utc', to_char(clock_timestamp() AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"'),
  'database', jsonb_build_object(
    'name', current_database(), 'server_version', current_setting('server_version'),
    'server_version_num', current_setting('server_version_num')),
  'extensions', COALESCE((SELECT jsonb_agg(jsonb_build_object(
    'name', e.extname, 'version', e.extversion, 'schema', n.nspname) ORDER BY e.extname)
    FROM pg_extension e JOIN pg_namespace n ON n.oid=e.extnamespace), '[]'::jsonb),
  'schemas', COALESCE((SELECT jsonb_agg(nspname ORDER BY nspname)
    FROM pg_namespace WHERE nspname !~ '^pg_' AND nspname <> 'information_schema'), '[]'::jsonb),
  'auth_table_counts', COALESCE((SELECT jsonb_object_agg(table_name, row_count ORDER BY table_name)
    FROM orbit_auth_counts), '{}'::jsonb),
  'cron_jobs', COALESCE((SELECT jsonb_agg(item ORDER BY item->>'jobid')
    FROM orbit_optional_inventory WHERE kind='cron_jobs'), '[]'::jsonb),
  'vault_secret_metadata', COALESCE((SELECT jsonb_agg(item ORDER BY item->>'name')
    FROM orbit_optional_inventory WHERE kind='vault_secret_metadata'), '[]'::jsonb),
  'database_settings', COALESCE((SELECT jsonb_object_agg(name, setting ORDER BY name)
    FROM pg_settings
    WHERE name !~* '(password|passphrase|secret|token|credential|private|key|conninfo|command|uri|url|certificate|cert|ssl|archive)'
      AND name NOT IN ('data_directory','config_file','hba_file','ident_file','ssl_key_file','ssl_cert_file')), '{}'::jsonb),
  'role_database_settings', COALESCE((
    SELECT jsonb_agg(jsonb_build_object('role_oid', s.setrole, 'database_oid', s.setdatabase,
      'settings', to_jsonb(array(SELECT v FROM unnest(s.setconfig) v
        WHERE v !~* '(password|passphrase|secret|token|credential|private|key|conninfo|command|uri|url|certificate|cert|ssl|archive)'))))
    FROM pg_db_role_setting s), '[]'::jsonb),
  'publications', COALESCE((SELECT jsonb_agg(jsonb_build_object(
    'name', pubname, 'all_tables', puballtables, 'insert', pubinsert,
    'update', pubupdate, 'delete', pubdelete, 'truncate', pubtruncate) ORDER BY pubname)
    FROM pg_publication), '[]'::jsonb),
  'policies', COALESCE((SELECT jsonb_agg(jsonb_build_object(
    'schema', schemaname, 'table', tablename, 'name', policyname,
    'permissive', permissive, 'roles', roles, 'command', cmd,
    'using', qual, 'check', with_check) ORDER BY schemaname, tablename, policyname)
    FROM pg_policies WHERE schemaname IN ('public','auth','storage','realtime','vault')), '[]'::jsonb)
));
"""

def run_psql(url: str, sql: str) -> str:
    result = subprocess.run(
        ["psql", url, "-X", "-qAt", "-v", "ON_ERROR_STOP=1"],
        input=sql, check=True, capture_output=True, text=True, timeout=90,
    )
    return result.stdout.strip()

def capture(url: str, output: Path) -> None:
    raw = run_psql(url, SQL)
    data = json.loads(raw)
    vault_raw = run_psql(
        url,
        "SELECT COALESCE(jsonb_agg(jsonb_build_object('name', name, "
        "'description', description, 'secret', decrypted_secret) ORDER BY name NULLS LAST, created_at), '[]'::jsonb) "
        "FROM vault.decrypted_secrets",
    )
    vault_secrets = json.loads(vault_raw)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output.parent / "vault-secrets.json").write_text(
        json.dumps(vault_secrets, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("DATABASE_CATALOG_CAPTURED")
    print(f"AUTH_TABLES_INVENTORIED={len(data['auth_table_counts'])}")
    print(f"EXTENSIONS_INVENTORIED={len(data['extensions'])}")
    print(f"CRON_JOBS_INVENTORIED={len(data['cron_jobs'])}")
    print(f"VAULT_SECRETS_CAPTURED={len(vault_secrets)}")

def restore_vault(url: str, secrets_path: Path) -> None:
    entries = json.loads(secrets_path.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise SystemExit("Formato inválido do inventário Vault")
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("secret"), str):
            raise SystemExit("Registro Vault incompleto")
        if entry.get("name") is not None and not isinstance(entry["name"], str):
            raise SystemExit("Nome Vault inválido")
        if entry.get("description") is not None and not isinstance(entry["description"], str):
            raise SystemExit("Descrição Vault inválida")
    payload = base64.b64encode(json.dumps(entries, ensure_ascii=False, separators=(",", ":")).encode()).decode()
    sql = (
        "WITH payload AS (SELECT convert_from(decode('" + payload + "', 'base64'), 'UTF8')::jsonb AS entries), "
        "inserted AS (SELECT vault.create_secret(entry->>'secret', NULLIF(entry->>'name',''), "
        "COALESCE(entry->>'description','')) FROM payload, jsonb_array_elements(entries) AS entry) "
        "SELECT count(*) FROM inserted"
    )
    inserted = int(run_psql(url, sql) or "0")
    if inserted != len(entries):
        raise SystemExit(f"VAULT_RESTORE_COUNT_MISMATCH: esperado={len(entries)}, criado={inserted}")
    actual = json.loads(run_psql(
        url,
        "SELECT COALESCE(jsonb_agg(jsonb_build_object('name', name, "
        "'description', description, 'secret', decrypted_secret) ORDER BY name NULLS LAST, created_at), '[]'::jsonb) "
        "FROM vault.decrypted_secrets",
    ))
    expected_set = sorted(json.dumps(
        {"name": x.get("name"), "description": x.get("description") or "", "secret": x["secret"]},
        sort_keys=True,
    ) for x in entries)
    actual_set = sorted(json.dumps(
        {"name": x.get("name"), "description": x.get("description") or "", "secret": x["secret"]},
        sort_keys=True,
    ) for x in actual)
    if actual_set != expected_set:
        raise SystemExit("VAULT_RESTORE_CONTENT_MISMATCH")
    print(f"VAULT_SECRETS_RESTORED_AND_VERIFIED={len(entries)}")

def verify_auth(url: str, expected_path: Path) -> None:
    expected = json.loads(expected_path.read_text(encoding="utf-8")).get("auth_table_counts", {})
    # These rows are local Supabase Auth bootstrap metadata, not project identities.
    expected = {name: count for name, count in expected.items() if name not in {"instances", "schema_migrations"}}
    mismatches = []
    for table, count in expected.items():
        if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_]*", table):
            raise SystemExit(f"Nome de tabela Auth inválido: {table!r}")
        actual = int(run_psql(url, f'SELECT count(*) FROM auth."{table}"'))
        if actual != int(count):
            mismatches.append(f"{table}: esperado={count}, restaurado={actual}")
    if mismatches:
        raise SystemExit("AUTH_RESTORE_COUNT_MISMATCH: " + "; ".join(mismatches))
    print(f"AUTH_TABLE_COUNTS_VERIFIED={len(expected)}")

def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    cap = sub.add_parser("capture")
    cap.add_argument("--database-url", required=True)
    cap.add_argument("--output", required=True, type=Path)
    verify = sub.add_parser("verify-auth")
    verify.add_argument("--database-url", required=True)
    verify.add_argument("--expected", required=True, type=Path)
    vault = sub.add_parser("restore-vault")
    vault.add_argument("--database-url", required=True)
    vault.add_argument("--secrets-file", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "capture":
        capture(args.database_url, args.output)
    elif args.command == "verify-auth":
        verify_auth(args.database_url, args.expected)
    else:
        restore_vault(args.database_url, args.secrets_file)

if __name__ == "__main__":
    main()
