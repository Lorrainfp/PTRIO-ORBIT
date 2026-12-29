-- Add a stable idempotency key for imported quarantine evidence.
-- Existing rows remain untouched; NULL keys are allowed for legacy/manual entries.
alter table public.orbit_quarantine
  add column if not exists dedupe_key text;

do $$
begin
  if not exists (
    select 1 from pg_constraint
    where conrelid = 'public.orbit_quarantine'::regclass
      and conname = 'orbit_quarantine_dedupe_key_key'
  ) then
    alter table public.orbit_quarantine
      add constraint orbit_quarantine_dedupe_key_key unique (dedupe_key);
  end if;
end $$;
