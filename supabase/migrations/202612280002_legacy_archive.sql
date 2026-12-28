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

create index if not exists orbit_source_obs_event_lookup on public.orbit_source_observations(universe,draw_date,draw_slot,position);
create index if not exists orbit_draw_events_status_date on public.orbit_draw_events(universe,status,draw_date,draw_slot);
create index if not exists orbit_draw_prizes_latest on public.orbit_draw_prizes(event_id,position,version desc);
create index if not exists orbit_raw_captures_source_time on public.orbit_raw_captures(source_id,captured_at desc);
drop view if exists public.orbit_service_health;
create view public.orbit_service_health as
select
 (select max(finished_at) from orbit_collector_runs where status in ('SUCCESS','PARTIAL')) as last_collector_success,
 (select max(started_at) from orbit_collector_runs) as last_collector_run,
 (select status from orbit_collector_runs order by started_at desc limit 1) as last_collector_status,
 (select max(created_at) from orbit_engine_runs) as last_engine_run,
 (select max(snapshot_date) from orbit_daily_snapshots) as latest_snapshot_date,
 (select count(*) from orbit_quarantine) as quarantine_count,
 (select count(*) from orbit_draw_events where status='CONFLICT') as conflict_count,
 (select count(*) from orbit_draw_events where status='OFFICIAL_CONFIRMED') as confirmed_events;
grant select on public.orbit_service_health to anon,authenticated;

create or replace function public.orbit_reject_legacy_mutation() returns trigger language plpgsql as $$
begin raise exception 'Arquivo histórico imutável: não edite nem apague evidência importada'; end $$;
do $$
begin
 drop trigger if exists orbit_legacy_archive_immutable on public.orbit_legacy_archive;
 create trigger orbit_legacy_archive_immutable before update or delete on public.orbit_legacy_archive
 for each row execute function public.orbit_reject_legacy_mutation();
 drop trigger if exists orbit_quarantine_immutable on public.orbit_quarantine;
 create trigger orbit_quarantine_immutable before update or delete on public.orbit_quarantine
 for each row execute function public.orbit_reject_legacy_mutation();
end $$;

create table if not exists public.orbit_backfill_months (
 source_id uuid not null references public.orbit_sources(id),
 month_start date not null,
 status text not null check(status in ('RUNNING','COMPLETED','FAILED','ROBOTS_BLOCKED','NO_ARCHIVE')),
 pages_found integer not null default 0,
 pages_parsed integer not null default 0,
 observations_inserted integer not null default 0,
 error_text text,
 started_at timestamptz not null default now(),
 completed_at timestamptz,
 primary key(source_id,month_start)
);
alter table public.orbit_backfill_months enable row level security;
grant all on public.orbit_backfill_months to service_role;
create or replace function public.orbit_reconcile_month(p_from date,p_to date,p_universe text default 'PTI_REGULAR')
returns integer language plpgsql security definer set search_path=public as $$
declare r record; n integer:=0;
begin
 for r in select distinct draw_date,draw_slot from orbit_source_observations
  where universe=p_universe and draw_date between p_from and p_to
  order by draw_date,draw_slot
 loop
  perform orbit_reconcile_event(r.draw_date,r.draw_slot,p_universe); n:=n+1;
 end loop;
 return n;
end $$;
grant execute on function public.orbit_reconcile_month(date,date,text) to service_role;
