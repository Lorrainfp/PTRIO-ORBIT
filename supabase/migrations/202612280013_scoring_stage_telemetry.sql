-- Extend scoring with a telemetry record after each confirmed event is evaluated.
-- Score one positional group for G1-G5 and two required groups for TODOS.
create or replace function public.orbit_score_event_forecasts()
returns trigger
language plpgsql
security definer
set search_path=public
as $$
declare
  f record;
  observed smallint[];
  observed_group smallint;
  is_hit boolean;
  hit_count integer;
  selected_groups smallint[];
  event_cutoff timestamptz;
  scoring_status text;
  scoring_metrics jsonb;
  scored_count integer := 0;
  affected_count integer := 0;
  attempted_count integer := 0;
  stage_started_at timestamptz := clock_timestamp();
begin
  if new.status <> 'OFFICIAL_CONFIRMED' then
    return new;
  end if;
  if tg_op = 'UPDATE' and old.status = 'OFFICIAL_CONFIRMED' then
    return new;
  end if;

  select array_agg(p.animal_group order by p.position)
    into observed
  from (
    select distinct on (position) position,animal_group
    from public.orbit_draw_prizes
    where event_id=new.id
    order by position,version desc
  ) p;

  if coalesce(cardinality(observed),0) <> 5 then
    insert into public.orbit_stage_runs(
      component,stage,universe,status,started_at,finished_at,duration_ms,
      records_in,records_out,records_rejected,error_code,error_message,details
    ) values (
      'SCORING','APPLY_CONFIRMED_OUTCOMES',new.universe,'FAILED',
      stage_started_at,clock_timestamp(),
      greatest(0,(extract(epoch from (clock_timestamp()-stage_started_at))*1000)::integer),
      coalesce(cardinality(observed),0),0,1,'INCOMPLETE_CONFIRMED_EVENT',
      'Evento confirmado sem cinco posições distintas',
      jsonb_build_object('event_id',new.id,'observed_positions',coalesce(cardinality(observed),0))
    );
    insert into public.orbit_audit_events(entity_type,entity_id,action,reason,payload)
    values('draw_event',new.id::text,'FORECAST_SCORING_BLOCKED',
           'Evento confirmado sem cinco posições distintas',
           jsonb_build_object('observed_positions',coalesce(cardinality(observed),0)));
    return new;
  end if;

  event_cutoff := ((new.draw_date + new.draw_slot) at time zone 'America/Sao_Paulo');

  for f in
    select fc.id,fc.target,fc.selected_group,fc.selected_groups,fc.cutoff_at,er.universe
    from public.orbit_forecasts fc
    join public.orbit_engine_runs er on er.id=fc.engine_run_id
    where er.universe=new.universe
      and fc.target_date=new.draw_date
      and fc.target_slot=new.draw_slot
      and fc.selected_group is not null
      and fc.status='PREREGISTERED'
      and fc.cutoff_at < event_cutoff
      and fc.registered_at < event_cutoff
  loop
    observed_group := null;
    if f.target='TODOS' then
      selected_groups := f.selected_groups;
      select count(*) into hit_count
      from unnest(selected_groups) as picked(group_id)
      where picked.group_id = any(observed);
      is_hit := hit_count=2;
      scoring_status := case when hit_count=2 then 'HIT' when hit_count=1 then 'PARTIAL' else 'MISS' end;
    else
      selected_groups := array[f.selected_group]::smallint[];
      observed_group := observed[substring(f.target from 2)::integer];
      hit_count := case when f.selected_group = observed_group then 1 else 0 end;
      is_hit := hit_count=1;
      scoring_status := case when is_hit then 'HIT' else 'MISS' end;
    end if;

    scoring_metrics := jsonb_build_object(
      'status',scoring_status,
      'hit',is_hit,
      'hit_count',hit_count,
      'selected_group',f.selected_group,
      'selected_groups',selected_groups,
      'observed_group',observed_group,
      'observed_groups',observed,
      'target',f.target,
      'universe',new.universe,
      'scoring_unit',case when f.target='TODOS' then 'EVENT_ANY_POSITION' else 'POSITIONAL_GROUP' end,
      'event_id',new.id,
      'event_confirmed_at',new.confirmed_at,
      'forecast_cutoff_at',f.cutoff_at,
      'scored_at',now()
    );

    attempted_count := attempted_count + 1;
    insert into public.orbit_outcome_links(forecast_id,event_id,metrics)
    values(f.id,new.id,scoring_metrics)
    on conflict(forecast_id,event_id) do nothing;
    get diagnostics affected_count = row_count;
    scored_count := scored_count + affected_count;

    -- Forecast rows are immutable. Scored state is derived from the append-only outcome link.
  end loop;

  -- Reconta os vínculos persistidos para que a telemetria represente a apuração
  -- efetivamente disponível, sem depender do ROW_COUNT do INSERT ON CONFLICT.
  select count(*) into scored_count
  from public.orbit_outcome_links
  where event_id=new.id and metrics->>'status' in ('HIT','MISS','PARTIAL');

  insert into public.orbit_stage_runs(
    component,stage,universe,status,started_at,finished_at,duration_ms,
    records_in,records_out,details
  ) values (
    'SCORING','APPLY_CONFIRMED_OUTCOMES',new.universe,
    case when scored_count>0 then 'SUCCESS' else 'SKIPPED' end,
    stage_started_at,clock_timestamp(),
    greatest(0,(extract(epoch from (clock_timestamp()-stage_started_at))*1000)::integer),
    attempted_count,scored_count,
    jsonb_build_object('event_id',new.id,'draw_date',new.draw_date,'draw_slot',new.draw_slot,'attempted',attempted_count,'new_outcome_links',scored_count)
  );

  insert into public.orbit_audit_events(entity_type,entity_id,action,payload)
  values('draw_event',new.id::text,'FORECASTS_SCORED',
         jsonb_build_object('universe',new.universe,'draw_date',new.draw_date,'draw_slot',new.draw_slot,'attempted',attempted_count,'new_outcome_links',scored_count));
  return new;
end;
$$;

drop trigger if exists orbit_score_forecasts_after_confirmation on public.orbit_draw_events;
create trigger orbit_score_forecasts_after_confirmation
after insert or update of status on public.orbit_draw_events
for each row
when (new.status='OFFICIAL_CONFIRMED')
execute function public.orbit_score_event_forecasts();

create or replace view public.orbit_forecast_dashboard as
select f.id,f.engine_id,f.engine_version,er.universe,f.target,f.target_date,f.target_slot,
       f.registered_at,f.cutoff_at,f.dataset_sha256,f.selected_groups,f.selected_group,
       f.probability_status,f.score_semantics,f.baseline_name,f.rationale,
       case when ol.metrics->>'status' in ('HIT','MISS','PARTIAL') then 'SCORED' else f.status end as status,
       f.calendar_status,ol.metrics as evaluation_metrics,ol.scored_at,ev.status as event_status
from public.orbit_forecasts f
join public.orbit_engine_runs er on er.id=f.engine_run_id
left join public.orbit_outcome_links ol on ol.forecast_id=f.id
left join public.orbit_draw_events ev on ev.id=ol.event_id;
grant select on public.orbit_forecast_dashboard to anon,authenticated;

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
                 count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) end as hit_rate
from public.orbit_forecasts fc
join public.orbit_engine_runs er on er.id=fc.engine_run_id
left join public.orbit_outcome_links ol on ol.forecast_id=fc.id
where fc.selected_group is not null
group by er.universe,fc.engine_id,fc.engine_version,fc.target;
grant select on public.orbit_forecast_performance_by_engine to anon,authenticated;

create or replace view public.orbit_forecast_performance_system as
select er.universe,fc.target,
       count(*) as forecasts_total,
       count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) as evaluable,
       count(*) filter(where ol.metrics->>'status'='HIT') as hits,
       count(*) filter(where ol.metrics->>'status'='MISS') as misses,
       count(*) filter(where fc.status='PREREGISTERED') as pending,
       count(*) filter(where fc.status='VOID') as void,
       count(distinct ol.event_id) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) as evaluated_events,
       case when count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL'))=0 then null
            else count(*) filter(where ol.metrics->>'status'='HIT')::double precision /
                 count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) end as hit_rate
from public.orbit_forecasts fc
join public.orbit_engine_runs er on er.id=fc.engine_run_id
left join public.orbit_outcome_links ol on ol.forecast_id=fc.id
where fc.selected_group is not null
group by er.universe,fc.target;
grant select on public.orbit_forecast_performance_system to anon,authenticated;

-- Keep slot-level pending counts consistent with append-only outcome links.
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
                 count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) end as hit_rate
from public.orbit_forecasts fc
join public.orbit_engine_runs er on er.id=fc.engine_run_id
left join public.orbit_outcome_links ol on ol.forecast_id=fc.id
where fc.selected_group is not null
group by er.universe,fc.engine_id,fc.engine_version,fc.target,fc.target_slot;
grant select on public.orbit_forecast_performance_by_engine_slot to anon,authenticated;

create or replace view public.orbit_forecast_performance_system_slot as
select er.universe,fc.target,fc.target_slot,
       count(*) as forecasts_total,
       count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) as evaluable,
       count(*) filter(where ol.metrics->>'status'='HIT') as hits,
       count(*) filter(where ol.metrics->>'status'='MISS') as misses,
       count(*) filter(where fc.status='PREREGISTERED' and ol.metrics is null) as pending,
       count(*) filter(where fc.status='VOID') as void,
       case when count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL'))=0 then null
            else count(*) filter(where ol.metrics->>'status'='HIT')::double precision /
                 count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) end as hit_rate
from public.orbit_forecasts fc
join public.orbit_engine_runs er on er.id=fc.engine_run_id
left join public.orbit_outcome_links ol on ol.forecast_id=fc.id
where fc.selected_group is not null
group by er.universe,fc.target,fc.target_slot;
grant select on public.orbit_forecast_performance_system_slot to anon,authenticated;

-- Distinguish pooled pick accuracy from the chance that a complete eight-engine set has at least one hit.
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
                  count(*) filter(where ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) end as hit_rate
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
            else s.engine_sets_with_any_hit::double precision/s.complete_engine_sets end as engine_set_hit_rate
from pick_performance p
left join set_summary s on s.universe=p.universe and s.target=p.target;
grant select on public.orbit_forecast_performance_system to anon,authenticated;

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
                  count(*) filter(where ol.metrics->>'status' in ('HIT','MISS')) end as hit_rate
 from public.orbit_forecasts fc
 join public.orbit_engine_runs er on er.id=fc.engine_run_id
 left join public.orbit_outcome_links ol on ol.forecast_id=fc.id
 where fc.selected_group is not null
 group by er.universe,fc.target,fc.target_slot
),
engine_sets as (
 select er.universe,fc.target,fc.target_slot,fc.calendar_status,ol.event_id,fc.engine_version,
        count(distinct fc.engine_id) filter(where ol.metrics->>'status' in ('HIT','MISS')) as engines_evaluable,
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
select p.*,
       coalesce(s.evaluated_events,0) as evaluated_events,
       coalesce(s.evaluated_engine_sets,0) as evaluated_engine_sets,
       coalesce(s.complete_engine_sets,0) as complete_engine_sets,
       coalesce(s.engine_sets_with_any_hit,0) as engine_sets_with_any_hit,
       case when coalesce(s.complete_engine_sets,0)=0 then null
            else s.engine_sets_with_any_hit::double precision/s.complete_engine_sets end as engine_set_hit_rate
from pick_performance p
left join set_summary s on s.universe=p.universe and s.target=p.target and s.target_slot=p.target_slot;
grant select on public.orbit_forecast_performance_system_slot to anon,authenticated;
