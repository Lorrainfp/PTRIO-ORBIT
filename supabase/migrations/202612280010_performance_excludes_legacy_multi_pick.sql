-- Exclude legacy multi-pick rows from official one-pick performance denominators.
create or replace view public.orbit_forecast_performance_by_engine as
select er.universe,fc.engine_id,fc.engine_version,fc.target,
       count(*) as forecasts_total,
       count(*) filter(where fc.status='SCORED' and ol.metrics->>'status' in ('HIT','MISS')) as evaluable,
       count(*) filter(where ol.metrics->>'status'='HIT') as hits,
       count(*) filter(where ol.metrics->>'status'='MISS') as misses,
       count(*) filter(where fc.status='PREREGISTERED') as pending,
       count(*) filter(where fc.status='VOID') as void,
       case when count(*) filter(where ol.metrics->>'status' in ('HIT','MISS'))=0 then null
            else count(*) filter(where ol.metrics->>'status'='HIT')::double precision /
                 count(*) filter(where ol.metrics->>'status' in ('HIT','MISS')) end as hit_rate
from public.orbit_forecasts fc
join public.orbit_engine_runs er on er.id=fc.engine_run_id
left join public.orbit_outcome_links ol on ol.forecast_id=fc.id
where fc.selected_group is not null
group by er.universe,fc.engine_id,fc.engine_version,fc.target;
grant select on public.orbit_forecast_performance_by_engine to anon,authenticated;

create or replace view public.orbit_forecast_performance_system as
select er.universe,fc.target,
       count(*) as forecasts_total,
       count(*) filter(where ol.metrics->>'status' in ('HIT','MISS')) as evaluable,
       count(*) filter(where ol.metrics->>'status'='HIT') as hits,
       count(*) filter(where ol.metrics->>'status'='MISS') as misses,
       count(*) filter(where fc.status='PREREGISTERED') as pending,
       count(*) filter(where fc.status='VOID') as void,
       count(distinct ol.event_id) filter(where ol.metrics->>'status' in ('HIT','MISS')) as evaluated_events,
       case when count(*) filter(where ol.metrics->>'status' in ('HIT','MISS'))=0 then null
            else count(*) filter(where ol.metrics->>'status'='HIT')::double precision /
                 count(*) filter(where ol.metrics->>'status' in ('HIT','MISS')) end as hit_rate
from public.orbit_forecasts fc
join public.orbit_engine_runs er on er.id=fc.engine_run_id
left join public.orbit_outcome_links ol on ol.forecast_id=fc.id
where fc.selected_group is not null
group by er.universe,fc.target;
grant select on public.orbit_forecast_performance_system to anon,authenticated;
