-- Complete operational health fields consumed by the audit panel.
-- Existing columns are retained in their original order for CREATE OR REPLACE compatibility.
create or replace view public.orbit_service_health_complete as
select
 (select max(finished_at) from public.orbit_collector_runs where status='SUCCESS') as last_collector_success,
 (select max(started_at) from public.orbit_collector_runs) as last_collector_run,
 (select status from public.orbit_collector_runs order by started_at desc limit 1) as last_collector_status,
 (select count(*) from public.orbit_quarantine) as quarantine_count,
 (select count(*) from public.orbit_draw_events where status='CONFLICT') as conflict_count,
 (select count(*) from public.orbit_draw_events where status='OFFICIAL_CONFIRMED') as confirmed_events,
 (select max(created_at) from public.orbit_engine_runs) as last_engine_run,
 (select max(snapshot_date) from public.orbit_daily_snapshots) as latest_snapshot_date,
 (select count(*) from public.orbit_draw_events where status in ('PENDING_RECONCILIATION','INCOMPLETE')) as pending_events,
 (select count(*) from (
    select event_id
    from (
      select distinct on (event_id,position) event_id,position,evidence_source_count
      from public.orbit_draw_prizes
      order by event_id,position,version desc
    ) latest_prizes
    group by event_id
    having count(*)=5 and bool_and(evidence_source_count=1)
  ) single_source) as single_source_events;
grant select on public.orbit_service_health_complete to anon,authenticated;
