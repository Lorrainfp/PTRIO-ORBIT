create table if not exists public.orbit_legacy_archive (
 id uuid primary key default gen_random_uuid(),
 dataset_code text not null,
 record_type text not null,
 legacy_key text not null,
 source_file text not null,
 source_sha256 text not null,
 payload jsonb not null,
 imported_at timestamptz not null default now(),
 unique(dataset_code,record_type,legacy_key,source_sha256)
);
alter table public.orbit_legacy_archive enable row level security;
grant select on public.orbit_legacy_archive to authenticated;
grant all on public.orbit_legacy_archive to service_role;
create index if not exists orbit_legacy_archive_lookup on public.orbit_legacy_archive(dataset_code,record_type);
create or replace view public.orbit_historical_coverage as
select universe,
       min(draw_date) as date_from,
       max(draw_date) as date_to,
       count(*) as events_total,
       count(*) filter(where status='OFFICIAL_CONFIRMED') as events_official_confirmed,
       count(*) filter(where status='CONSENSUS_SECONDARY') as events_consensus_secondary,
       count(*) filter(where status='CONFLICT') as events_conflict,
       count(*) filter(where status='PENDING_RECONCILIATION') as events_pending
from public.orbit_draw_events
group by universe;
grant select on public.orbit_historical_coverage to anon,authenticated;

alter table public.orbit_quarantine add column if not exists dedupe_key text;
create unique index if not exists orbit_quarantine_dedupe_key on public.orbit_quarantine(dedupe_key) where dedupe_key is not null;
