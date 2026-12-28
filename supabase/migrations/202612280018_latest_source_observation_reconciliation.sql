-- Reconcile only the latest observation per source; preserve prior observations as evidence.
create or replace function public.orbit_reconcile_event(p_date date,p_slot time,p_universe text default 'PTI_REGULAR')
returns jsonb
language plpgsql
security definer
set search_path=public
as $$
declare
  ev_id uuid;
  pos integer;
  distinct_n integer;
  src_n integer;
  chosen char(4);
  grp integer;
  conflicts integer:=0;
  completed integer:=0;
  status_value text:='CONSENSUS_SECONDARY';
  srcs text[];
  current_milhar char(4);
  next_version integer;
begin
  insert into public.orbit_draw_events(universe,draw_date,draw_slot)
  values(p_universe,p_date,p_slot)
  on conflict(universe,draw_date,draw_slot) do update set last_reconciled_at=now()
  returning id into ev_id;

  for pos in 1..5 loop
    with latest_by_source as (
      select distinct on(o.source_id)
        o.source_id,o.milhar
      from public.orbit_source_observations o
      where o.universe=p_universe
        and o.draw_date=p_date
        and o.draw_slot=p_slot
        and o.position=pos
      order by o.source_id,o.observed_at desc,o.id desc
    )
    select count(distinct l.milhar),
           count(distinct l.source_id),
           min(l.milhar),
           array_agg(distinct s.code order by s.code)
      into distinct_n,src_n,chosen,srcs
    from latest_by_source l
    join public.orbit_sources s on s.id=l.source_id;

    if distinct_n>1 then
      conflicts:=conflicts+1;
    elsif distinct_n=1 and src_n>=2 then
      grp:=case when right(chosen,2)='00' then 25 else ((right(chosen,2)::int-1)/4)+1 end;
      select milhar into current_milhar
      from public.orbit_draw_prizes
      where event_id=ev_id and position=pos
      order by version desc limit 1;
      if current_milhar is distinct from chosen then
        select coalesce(max(version),0)+1 into next_version
        from public.orbit_draw_prizes
        where event_id=ev_id and position=pos;
        insert into public.orbit_draw_prizes(event_id,position,version,milhar,animal_group,evidence_source_count,evidence_sources)
        values(ev_id,pos,next_version,chosen,grp,src_n,srcs);
      end if;
      completed:=completed+1;
    else
      status_value:='INCOMPLETE';
    end if;
  end loop;

  if conflicts>0 then
    status_value:='CONFLICT';
  elsif completed<5 then
    status_value:='PENDING_RECONCILIATION';
  end if;

  update public.orbit_draw_events
  set status=status_value,last_reconciled_at=clock_timestamp()
  where id=ev_id;

  insert into public.orbit_audit_events(entity_type,entity_id,action,payload)
  values('draw_event',ev_id::text,'RECONCILE',
         jsonb_build_object('status',status_value,'positions_consensus',completed,
                            'conflicting_positions',conflicts,'date',p_date,'slot',p_slot,
                            'observation_policy','LATEST_PER_SOURCE'));
  return jsonb_build_object('event_id',ev_id,'status',status_value,
                            'positions_consensus',completed,'conflicting_positions',conflicts,
                            'observation_policy','LATEST_PER_SOURCE');
end;
$$;

revoke all on function public.orbit_reconcile_event(date,time,text) from public,anon,authenticated;
grant execute on function public.orbit_reconcile_event(date,time,text) to service_role;

-- Confirmation requires a current consensus, not just five historical prize rows.
create or replace function public.orbit_confirm_event(p_event_id uuid,p_reason text)
returns void
language plpgsql
security definer
set search_path=public
as $$
declare
  v_status text;
  v_universe text;
  v_date date;
  v_slot time;
  v_reconciled_at timestamptz;
  v_consensus_positions integer;
begin
  if coalesce(trim(p_reason),'')='' then
    raise exception 'Motivo da confirmação obrigatório';
  end if;

  select status,universe,draw_date,draw_slot,last_reconciled_at
    into v_status,v_universe,v_date,v_slot,v_reconciled_at
  from public.orbit_draw_events
  where id=p_event_id
  for update;

  if not found then
    raise exception 'Evento inexistente';
  end if;
  if v_status <> 'CONSENSUS_SECONDARY' then
    raise exception 'Evento não elegível para confirmação: %',v_status;
  end if;
  if v_reconciled_at is null or exists(
    select 1
    from public.orbit_source_observations o
    where o.universe=v_universe and o.draw_date=v_date and o.draw_slot=v_slot
      and o.observed_at>v_reconciled_at
  ) then
    raise exception 'Há observações posteriores à última reconciliação; reconcilie novamente antes de confirmar';
  end if;

  select count(*)
    into v_consensus_positions
  from (
    select distinct on(position) position,evidence_source_count
    from public.orbit_draw_prizes
    where event_id=p_event_id
    order by position,version desc
  ) latest
  where evidence_source_count>=2;

  if v_consensus_positions<>5 then
    raise exception 'Confirmação exige cinco posições distintas com consenso de pelo menos duas fontes';
  end if;

  update public.orbit_draw_events
  set status='OFFICIAL_CONFIRMED',confirmed_at=now(),confirmation_note=p_reason
  where id=p_event_id;

  insert into public.orbit_audit_events(entity_type,entity_id,action,reason)
  values('draw_event',p_event_id::text,'OFFICIAL_CONFIRM',p_reason);
end;
$$;

revoke all on function public.orbit_confirm_event(uuid,text) from public,anon,authenticated;
grant execute on function public.orbit_confirm_event(uuid,text) to service_role;
