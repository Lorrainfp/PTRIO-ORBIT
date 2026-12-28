-- Extend scoring with a telemetry record after each confirmed event is evaluated.
-- Automatically score preregistered one-group forecasts only after official confirmation.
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
  event_cutoff timestamptz;
  scoring_status text;
  scoring_metrics jsonb;\n  scored_count integer := 0;\n  affected_count integer := 0;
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
    insert into public.orbit_audit_events(entity_type,entity_id,action,reason,payload)
    values('draw_event',new.id::text,'FORECAST_SCORING_BLOCKED',
           'Evento confirmado sem cinco posições distintas',
           jsonb_build_object('observed_positions',coalesce(cardinality(observed),0)));
    return new;
  end if;

  event_cutoff := ((new.draw_date + new.draw_slot) at time zone 'America/Sao_Paulo');

  for f in
    select fc.id,fc.target,fc.selected_group,fc.cutoff_at,er.universe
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
      is_hit := f.selected_group = any(observed);
      scoring_status := case when is_hit then 'HIT' else 'MISS' end;
    else
      observed_group := observed[substring(f.target from 2)::integer];
      is_hit := f.selected_group = observed_group;
      scoring_status := case when is_hit then 'HIT' else 'MISS' end;
    end if;

    scoring_metrics := jsonb_build_object(
      'status',scoring_status,
      'hit',is_hit,
      'selected_group',f.selected_group,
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

    insert into public.orbit_outcome_links(forecast_id,event_id,metrics)
    values(f.id,new.id,scoring_metrics)
    on conflict(forecast_id,event_id) do nothing;

    update public.orbit_forecasts
       set status='SCORED'
     where id=f.id and status='PREREGISTERED';
  end loop;

  insert into public.orbit_audit_events(entity_type,entity_id,action,payload)
  values('draw_event',new.id::text,'FORECASTS_SCORED',
         jsonb_build_object('universe',new.universe,'draw_date',new.draw_date,'draw_slot',new.draw_slot));
  return new;
end;
$$;

drop trigger if exists orbit_score_forecasts_after_confirmation on public.orbit_draw_events;
create trigger orbit_score_forecasts_after_confirmation
after insert or update of status on public.orbit_draw_events
for each row
when (new.status='OFFICIAL_CONFIRMED')
execute function public.orbit_score_event_forecasts();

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
group by er.universe,fc.target;
grant select on public.orbit_forecast_performance_system to anon,authenticated;
