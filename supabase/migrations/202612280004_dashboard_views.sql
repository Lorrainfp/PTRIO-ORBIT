create or replace view public.orbit_engine_dashboard as
select r.id,r.engine_id,r.engine_version,r.mode,r.universe,r.target,r.slot,
       r.date_from,r.date_to,r.cutoff_at,r.dataset_sha256,r.result_summary,r.created_at
from public.orbit_engine_runs r
where r.universe='PTI_REGULAR';
grant select on public.orbit_engine_dashboard to anon,authenticated;

create or replace view public.orbit_engine_score_dashboard as
select r.id as engine_run_id,r.engine_id,r.engine_version,r.target,r.slot,r.created_at,
       s.animal_group,s.score,s.rank,s.details
from public.orbit_engine_runs r
join public.orbit_engine_scores s on s.engine_run_id=r.id
where r.universe='PTI_REGULAR';
grant select on public.orbit_engine_score_dashboard to anon,authenticated;

create or replace view public.orbit_forecast_dashboard as
select f.id,f.engine_id,f.engine_version,er.universe,f.target,f.target_date,f.target_slot,
       f.registered_at,f.cutoff_at,f.dataset_sha256,f.selected_groups,f.baseline_name,
       f.rationale,f.status,ol.metrics as evaluation_metrics,ol.scored_at,
       ev.status as event_status
from public.orbit_forecasts f
join public.orbit_engine_runs er on er.id=f.engine_run_id
left join public.orbit_outcome_links ol on ol.forecast_id=f.id
left join public.orbit_draw_events ev on ev.id=ol.event_id
where er.universe='PTI_REGULAR';
grant select on public.orbit_forecast_dashboard to anon,authenticated;

create or replace view public.orbit_forecast_score_dashboard as
select f.id as forecast_id,f.engine_id,f.engine_version,f.target,f.target_date,f.target_slot,
       s.animal_group,s.score,s.rank
from public.orbit_forecasts f
join public.orbit_engine_runs er on er.id=f.engine_run_id
join public.orbit_forecast_scores s on s.forecast_id=f.id
where er.universe='PTI_REGULAR';
grant select on public.orbit_forecast_score_dashboard to anon,authenticated;
