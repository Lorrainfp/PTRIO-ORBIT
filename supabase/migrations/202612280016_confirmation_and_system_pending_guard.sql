-- Correct event confirmation and system-level pending counts.
-- Applied after 202612280015; earlier migrations remain immutable.

create or replace function public.orbit_confirm_event(p_event_id uuid,p_reason text)
returns void
language plpgsql
security definer
set search_path=public
as $$
declare
  v_status text;
  v_consensus_positions integer;
begin
  if coalesce(trim(p_reason),'')='' then
    raise exception 'Motivo da confirmação obrigatório';
  end if;

  select status
    into v_status
  from public.orbit_draw_events
  where id=p_event_id
  for update;

  if not found then
    raise exception 'Evento inexistente';
  end if;

  if v_status <> 'CONSENSUS_SECONDARY' then
    raise exception 'Evento não elegível para confirmação: %',v_status;
  end if;

  select count(*)
    into v_consensus_positions
  from (
    select distinct on (position)
      position,
      evidence_source_count
    from public.orbit_draw_prizes
    where event_id=p_event_id
    order by position,version desc
  ) latest
  where evidence_source_count >= 2;

  if v_consensus_positions <> 5 then
    raise exception 'Confirmação exige cinco posições distintas com consenso de pelo menos duas fontes';
  end if;

  update public.orbit_draw_events
  set status='OFFICIAL_CONFIRMED',
      confirmed_at=now(),
      confirmation_note=p_reason
  where id=p_event_id;

  insert into public.orbit_audit_events(entity_type,entity_id,action,reason)
  values('draw_event',p_event_id::text,'OFFICIAL_CONFIRM',p_reason);
end;
$$;

revoke all on function public.orbit_confirm_event(uuid,text) from public,anon,authenticated;
grant execute on function public.orbit_confirm_event(uuid,text) to service_role;

create or replace view public.orbit_forecast_performance_system as
with pick_performance as (
 select er.universe,fc.target,
        count(*) as forecasts_total,
        count(*) filter(where ol.metrics->>'status' in ('HIT','MISS')) as evaluable,
        count(*) filter(where ol.metrics->>'status'='HIT') as hits,
        count(*) filter(where ol.metrics->>'status'='MISS') as misses,
        count(*) filter(where fc.status='PREREGISTERED' and ol.metrics is null) as pending,
        count(*) filter(where fc.status='VOID') as void,
        case when count(*) filter(where ol.metrics->>'status' in ('HIT','MISS'))=0 then null
             else count(*) filter(where ol.metrics->>'status'='HIT')::double precision /
                  count(*) filter(where ol.metrics->>'status' in ('HIT','MISS')) end as hit_rate
 from public.orbit_forecasts fc
 join public.orbit_engine_runs er on er.id=fc.engine_run_id
 left join public.orbit_outcome_links ol on ol.forecast_id=fc.id
 where fc.selected_group is not null
 group by er.universe,fc.target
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
