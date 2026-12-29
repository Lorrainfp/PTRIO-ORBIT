-- Preserve partial TODOS outcomes in every performance denominator and dashboard.
-- A partial result is evaluated, but is not a full hit.
create or replace view public.orbit_forecast_performance_by_engine as
select er.universe,fc.engine_id,fc.engine_version,fc.target,
       count(*) as forecasts_total,
       count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) as evaluable,
       count(*) filter(where ol.metrics->>'status'='HIT') as hits,
       count(*) filter(where ol.metrics->>'status'='MISS') as misses,
       count(*) filter(where fc.status='PREREGISTERED' and ol.metrics is null) as pending,
       count(*) filter(where fc.status='VOID') as void,
       case when count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL'))=0 then null
            else count(*) filter(where ol.metrics->>'status'='HIT')::double precision /
                 count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) end as hit_rate,
       count(*) filter(where ol.metrics->>'status'='PARTIAL') as partials
from public.orbit_forecasts fc
join public.orbit_engine_runs er on er.id=fc.engine_run_id
left join public.orbit_outcome_links ol on ol.forecast_id=fc.id
where fc.selected_group is not null
group by er.universe,fc.engine_id,fc.engine_version,fc.target;
grant select on public.orbit_forecast_performance_by_engine to anon,authenticated;

create or replace view public.orbit_forecast_performance_system as
with pick_performance as (
 select er.universe,fc.target,
        count(*) as forecasts_total,
        count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) as evaluable,
        count(*) filter(where ol.metrics->>'status'='HIT') as hits,
        count(*) filter(where ol.metrics->>'status'='MISS') as misses,
        count(*) filter(where fc.status='PREREGISTERED' and ol.metrics is null) as pending,
        count(*) filter(where fc.status='VOID') as void,
        case when count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL'))=0 then null
             else count(*) filter(where ol.metrics->>'status'='HIT')::double precision /
                  count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) end as hit_rate,
        count(*) filter(where ol.metrics->>'status'='PARTIAL') as partials
 from public.orbit_forecasts fc
 join public.orbit_engine_runs er on er.id=fc.engine_run_id
 left join public.orbit_outcome_links ol on ol.forecast_id=fc.id
 where fc.selected_group is not null
 group by er.universe,fc.target
),
engine_sets as (
 select er.universe,fc.target,fc.target_slot,fc.calendar_status,ol.event_id,fc.engine_version,
        count(distinct fc.engine_id) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) as engines_evaluable,
        count(distinct fc.engine_id) filter(where ol.metrics->>'status'='HIT') as engines_hit
 from public.orbit_forecasts fc
 join public.orbit_engine_runs er on er.id=fc.engine_run_id
 join public.orbit_outcome_links ol on ol.forecast_id=fc.id
 where fc.selected_group is not null and ol.event_id is not null
 group by er.universe,fc.target,fc.target_slot,fc.calendar_status,ol.event_id,fc.engine_version
),
set_summary as (
 select universe,target,
        count(distinct event_id) as evaluated_events,
        count(*) as evaluated_engine_sets,
        count(*) filter(where engines_evaluable=8) as complete_engine_sets,
        count(*) filter(where engines_evaluable=8 and engines_hit>0) as engine_sets_with_any_hit
 from engine_sets
 group by universe,target
)
select p.universe,p.target,p.forecasts_total,p.evaluable,p.hits,p.misses,p.pending,p.void,
       coalesce(s.evaluated_events,0) as evaluated_events,
       p.hit_rate,
       coalesce(s.evaluated_engine_sets,0) as evaluated_engine_sets,
       coalesce(s.complete_engine_sets,0) as complete_engine_sets,
       coalesce(s.engine_sets_with_any_hit,0) as engine_sets_with_any_hit,
       case when coalesce(s.complete_engine_sets,0)=0 then null
            else s.engine_sets_with_any_hit::double precision/s.complete_engine_sets end as engine_set_hit_rate,
       p.partials
from pick_performance p
left join set_summary s on s.universe=p.universe and s.target=p.target;
grant select on public.orbit_forecast_performance_system to anon,authenticated;

create or replace view public.orbit_forecast_performance_by_engine_slot as
select er.universe,fc.engine_id,fc.engine_version,fc.target,fc.target_slot,
       count(*) as forecasts_total,
       count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) as evaluable,
       count(*) filter(where ol.metrics->>'status'='HIT') as hits,
       count(*) filter(where ol.metrics->>'status'='MISS') as misses,
       count(*) filter(where fc.status='PREREGISTERED' and ol.metrics is null) as pending,
       count(*) filter(where fc.status='VOID') as void,
       case when count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL'))=0 then null
            else count(*) filter(where ol.metrics->>'status'='HIT')::double precision /
                 count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) end as hit_rate,
       count(*) filter(where ol.metrics->>'status'='PARTIAL') as partials
from public.orbit_forecasts fc
join public.orbit_engine_runs er on er.id=fc.engine_run_id
left join public.orbit_outcome_links ol on ol.forecast_id=fc.id
where fc.selected_group is not null
group by er.universe,fc.engine_id,fc.engine_version,fc.target,fc.target_slot;
grant select on public.orbit_forecast_performance_by_engine_slot to anon,authenticated;

create or replace view public.orbit_forecast_performance_system_slot as
with pick_performance as (
 select er.universe,fc.target,fc.target_slot,
        count(*) as forecasts_total,
        count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) as evaluable,
        count(*) filter(where ol.metrics->>'status'='HIT') as hits,
        count(*) filter(where ol.metrics->>'status'='MISS') as misses,
        count(*) filter(where fc.status='PREREGISTERED' and ol.metrics is null) as pending,
        count(*) filter(where fc.status='VOID') as void,
        case when count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL'))=0 then null
             else count(*) filter(where ol.metrics->>'status'='HIT')::double precision /
                  count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) end as hit_rate,
        count(*) filter(where ol.metrics->>'status'='PARTIAL') as partials
 from public.orbit_forecasts fc
 join public.orbit_engine_runs er on er.id=fc.engine_run_id
 left join public.orbit_outcome_links ol on ol.forecast_id=fc.id
 where fc.selected_group is not null
 group by er.universe,fc.target,fc.target_slot
),
engine_sets as (
 select er.universe,fc.target,fc.target_slot,fc.calendar_status,ol.event_id,fc.engine_version,
        count(distinct fc.engine_id) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) as engines_evaluable,
        count(distinct fc.engine_id) filter(where ol.metrics->>'status'='HIT') as engines_hit
 from public.orbit_forecasts fc
 join public.orbit_engine_runs er on er.id=fc.engine_run_id
 join public.orbit_outcome_links ol on ol.forecast_id=fc.id
 where fc.selected_group is not null and ol.event_id is not null
 group by er.universe,fc.target,fc.target_slot,fc.calendar_status,ol.event_id,fc.engine_version
),
set_summary as (
 select universe,target,target_slot,
        count(distinct event_id) as evaluated_events,
        count(*) as evaluated_engine_sets,
        count(*) filter(where engines_evaluable=8) as complete_engine_sets,
        count(*) filter(where engines_evaluable=8 and engines_hit>0) as engine_sets_with_any_hit
 from engine_sets
 group by universe,target,target_slot
)
select p.universe,p.target,p.target_slot,p.forecasts_total,p.evaluable,p.hits,p.misses,p.pending,p.void,p.hit_rate,
       coalesce(s.evaluated_events,0) as evaluated_events,
       coalesce(s.evaluated_engine_sets,0) as evaluated_engine_sets,
       coalesce(s.complete_engine_sets,0) as complete_engine_sets,
       coalesce(s.engine_sets_with_any_hit,0) as engine_sets_with_any_hit,
       case when coalesce(s.complete_engine_sets,0)=0 then null
            else s.engine_sets_with_any_hit::double precision/s.complete_engine_sets end as engine_set_hit_rate,
       p.partials
from pick_performance p
left join set_summary s on s.universe=p.universe and s.target=p.target and s.target_slot=p.target_slot;
grant select on public.orbit_forecast_performance_system_slot to anon,authenticated;
