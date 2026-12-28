-- Structured stage telemetry for component-level diagnosis and operational alerts.
create table if not exists public.orbit_stage_runs (
  id bigint generated always as identity primary key,
  correlation_id uuid,
  component text not null,
  stage text not null,
  engine_id text,
  universe text,
  target text,
  slot time,
  status text not null check(status in ('STARTED','SUCCESS','PARTIAL','FAILED','SKIPPED')),
  started_at timestamptz not null default now(),
  finished_at timestamptz,
  duration_ms integer,
  records_in integer not null default 0,
  records_out integer not null default 0,
  records_rejected integer not null default 0,
  retry_count integer not null default 0,
  error_code text,
  error_message text,
  details jsonb not null default '{}'::jsonb
);
create index if not exists orbit_stage_runs_recent
  on public.orbit_stage_runs(component,stage,started_at desc);
create index if not exists orbit_stage_runs_correlation
  on public.orbit_stage_runs(correlation_id,started_at);
alter table public.orbit_stage_runs enable row level security;

create or replace view public.orbit_stage_health as
select component,stage,
       max(started_at) as last_started_at,
       max(finished_at) as last_finished_at,
       (array_agg(status order by started_at desc))[1] as last_status,
       count(*) filter(where started_at>=now()-interval '24 hours') as runs_24h,
       count(*) filter(where status='FAILED' and started_at>=now()-interval '24 hours') as failures_24h,
       count(*) filter(where status='PARTIAL' and started_at>=now()-interval '24 hours') as partial_24h,
       coalesce(max(duration_ms) filter(where started_at>=now()-interval '24 hours'),0) as max_duration_ms_24h
from public.orbit_stage_runs
group by component,stage;
grant select on public.orbit_stage_health to anon,authenticated;
