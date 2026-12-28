-- Separate collection enablement from reconciliation eligibility.
-- Existing disabled sources remain excluded until explicitly reviewed.
alter table public.orbit_sources
  add column if not exists reconciliation_eligible boolean not null default false;
update public.orbit_sources
set reconciliation_eligible = enabled
where reconciliation_eligible is distinct from enabled;

create index if not exists orbit_sources_reconciliation_eligible
  on public.orbit_sources(id) where reconciliation_eligible = true;

-- A single auditable definition of observations allowed into reconciliation.
-- Match by FK when available; legacy imports may only have capture/event coordinates.
create or replace view public.orbit_clean_observations as
select o.*
from public.orbit_source_observations o
join public.orbit_sources s on s.id=o.source_id
where s.reconciliation_eligible = true
  and not exists (
    select 1
    from public.orbit_quarantine q
    where q.source_observation_id=o.id
       or (
         q.source_observation_id is null
         and q.raw_capture_id=o.raw_capture_id
         and q.universe=o.universe
         and q.draw_date=o.draw_date
         and q.draw_slot=o.draw_slot
         and q.position=o.position
       )
  );
grant select on public.orbit_clean_observations to service_role;

-- Latest eligible, non-quarantined observation per source only.
-- Preserve all raw observations; this function changes only the reconciliation input.
create or replace function public.orbit_reconcile_event(p_date date,p_slot time,p_universe text default 'PTI_REGULAR')
returns jsonb language plpgsql security definer set search_path=public as $$
declare
  ev_id uuid; current_status text; pos integer; distinct_n integer; src_n integer;
  chosen char(4); grp integer; conflicts integer:=0; completed integer:=0;
  status_value text:='CONSENSUS_SECONDARY'; srcs text[];
  current_milhar char(4); next_version integer;
begin
  insert into public.orbit_draw_events(universe,draw_date,draw_slot)
  values(p_universe,p_date,p_slot)
  on conflict(universe,draw_date,draw_slot) do nothing;

  select id,status into ev_id,current_status
  from public.orbit_draw_events
  where universe=p_universe and draw_date=p_date and draw_slot=p_slot
  for update;

  if current_status='OFFICIAL_CONFIRMED' then
    insert into public.orbit_audit_events(entity_type,entity_id,action,reason,payload)
    values('draw_event',ev_id::text,'RECONCILIATION_AFTER_CONFIRMATION_BLOCKED',
      'Evento oficial preservado; nova evidência exige revisão corretiva explícita',
      jsonb_build_object('universe',p_universe,'date',p_date,'slot',p_slot));
    return jsonb_build_object('event_id',ev_id,'status','OFFICIAL_CONFIRMED',
      'blocked_after_confirmation',true,'reason','OFFICIAL_EVENT_IMMUTABLE_TO_AUTOMATIC_RECONCILIATION');
  end if;

  for pos in 1..5 loop
    with latest_by_source as (
      select distinct on(o.source_id) o.source_id,o.milhar
      from public.orbit_clean_observations o
      where o.universe=p_universe and o.draw_date=p_date
        and o.draw_slot=p_slot and o.position=pos
      order by o.source_id,o.observed_at desc,o.id desc
    )
    select count(distinct l.milhar),count(distinct l.source_id),min(l.milhar),
      array_agg(distinct s.code order by s.code)
    into distinct_n,src_n,chosen,srcs
    from latest_by_source l
    join public.orbit_sources s on s.id=l.source_id;

    if distinct_n>1 then
      conflicts:=conflicts+1;
    elsif distinct_n=1 and src_n>=2 then
      grp:=case when right(chosen,2)='00' then 25
        else ((right(chosen,2)::int-1)/4)+1 end;
      select milhar into current_milhar
      from public.orbit_draw_prizes
      where event_id=ev_id and position=pos order by version desc limit 1;
      if current_milhar is distinct from chosen then
        select coalesce(max(version),0)+1 into next_version
        from public.orbit_draw_prizes where event_id=ev_id and position=pos;
        insert into public.orbit_draw_prizes
          (event_id,position,version,milhar,animal_group,evidence_source_count,evidence_sources)
        values(ev_id,pos,next_version,chosen,grp,src_n,srcs);
      end if;
      completed:=completed+1;
    else
      status_value:='INCOMPLETE';
    end if;
  end loop;

  if conflicts>0 then status_value:='CONFLICT';
  elsif completed<5 then status_value:='PENDING_RECONCILIATION';
  end if;

  update public.orbit_draw_events
  set status=status_value,last_reconciled_at=clock_timestamp()
  where id=ev_id;

  insert into public.orbit_audit_events(entity_type,entity_id,action,payload)
  values('draw_event',ev_id::text,'RECONCILE',
    jsonb_build_object('status',status_value,'positions_consensus',completed,
      'conflicting_positions',conflicts,'date',p_date,'slot',p_slot,
      'observation_policy','LATEST_ELIGIBLE_NON_QUARANTINED_PER_SOURCE'));

  return jsonb_build_object('event_id',ev_id,'status',status_value,
    'positions_consensus',completed,'conflicting_positions',conflicts,
    'observation_policy','LATEST_ELIGIBLE_NON_QUARANTINED_PER_SOURCE');
end $$;

revoke all on function public.orbit_reconcile_event(date,time,text) from public,anon,authenticated;
grant execute on function public.orbit_reconcile_event(date,time,text) to service_role;
