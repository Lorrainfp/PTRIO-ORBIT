#!/usr/bin/env python3
"""Parse PostgreSQL migration syntax without connecting to a database."""
from pathlib import Path
from pglast import parse_sql
root=Path(__file__).resolve().parents[2]
files=sorted((root/"supabase/migrations").glob("*.sql"))+sorted((root/"supabase/bootstrap").glob("*.sql"))
if not files:raise SystemExit("No migration files")
for path in files:
    parse_sql(path.read_text(encoding="utf-8"))
    print("SQL_OK",path.name)
print("MIGRATIONS_PARSED",len(files))
