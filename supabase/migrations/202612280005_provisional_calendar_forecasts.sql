alter table public.orbit_forecasts
 add column if not exists calendar_status text not null default 'VALIDATED'
 check(calendar_status in ('VALIDATED','PROVISIONAL'));
drop index if exists public.orbit_forecast_prereg_identity;
create unique index orbit_forecast_prereg_identity
 on public.orbit_forecasts(engine_id,engine_version,target_date,target_slot,target,calendar_status);

drop view if exists public.orbit_forecast_dashboard;
create view public.orbit_forecast_dashboard as
select f.id,f.engine_id,f.engine_version,er.universe,f.target,f.target_date,f.target_slot,
       f.registered_at,f.cutoff_at,f.dataset_sha256,f.selected_groups,f.baseline_name,
       f.rationale,f.status,f.calendar_status,ol.metrics as evaluation_metrics,ol.scored_at,
       ev.status as event_status
from public.orbit_forecasts f
join public.orbit_engine_runs er on er.id=f.engine_run_id
left join public.orbit_outcome_links ol on ol.forecast_id=f.id
left join public.orbit_draw_events ev on ev.id=ol.event_id
where er.universe='PTI_REGULAR';
grant select on public.orbit_forecast_dashboard to anon,authenticated;
