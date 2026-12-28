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
  and s.universe = o.universe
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
  chosen char(4); grp integer; conflicts integer:=0; completed integer:=0; single_positions integer:=0;
  status_value text; srcs text[];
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
    elsif distinct_n=1 then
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
      if src_n>=2 then completed:=completed+1;
      else single_positions:=single_positions+1;
      end if;
    end if;
  end loop;

  if conflicts>0 then status_value:='CONFLICT';
  elsif completed=5 then status_value:='CONSENSUS_SECONDARY';
  elsif completed+single_positions=5 then status_value:='SINGLE_SOURCE_ARCHIVE';
  else status_value:='PENDING_RECONCILIATION';
  end if;

  update public.orbit_draw_events
  set status=status_value,last_reconciled_at=clock_timestamp()
  where id=ev_id;

  insert into public.orbit_audit_events(entity_type,entity_id,action,payload)
  values('draw_event',ev_id::text,'RECONCILE',
    jsonb_build_object('status',status_value,'positions_consensus',completed,
      'conflicting_positions',conflicts,'single_source_positions',single_positions,
      'date',p_date,'slot',p_slot,
      'observation_policy','LATEST_ELIGIBLE_NON_QUARANTINED_PER_SOURCE'));

  return jsonb_build_object('event_id',ev_id,'status',status_value,
    'positions_consensus',completed,'single_source_positions',single_positions,
    'conflicting_positions',conflicts,
    'observation_policy','LATEST_ELIGIBLE_NON_QUARANTINED_PER_SOURCE');
end $$;

-- Legacy two-pick scoring is retained for archived forecasts, but it must obey
-- the same strict event cutoff as the current one-pick scoring trigger.
create or replace function public.orbit_score_forecasts_for_event(p_event_id uuid)
returns integer language plpgsql security definer set search_path=public as $$
declare
  ev record; f record; actuals smallint[]; actual_group smallint; actual_rank integer;
  top1 smallint; selected smallint[]; top3 smallint[]; hits integer; top1hits integer;
  positions_hit integer; metrics jsonb; n integer:=0; pos integer; score_count integer;
  event_cutoff timestamptz;
begin
  select id,universe,draw_date,draw_slot,status
    into ev from public.orbit_draw_events where id=p_event_id;
  if not found or ev.status<>'OFFICIAL_CONFIRMED' then
    raise exception 'Evento precisa estar OFFICIAL_CONFIRMED';
  end if;

  select array_agg(p.animal_group order by p.position) into actuals
  from public.orbit_draw_prizes p
  where p.event_id=p_event_id
    and p.version=(select max(p2.version) from public.orbit_draw_prizes p2
                   where p2.event_id=p.event_id and p2.position=p.position);
  if coalesce(array_length(actuals,1),0)<>5 then
    raise exception 'Evento confirmado precisa conter G1-G5';
  end if;
  event_cutoff := ((ev.draw_date + ev.draw_slot) at time zone 'America/Sao_Paulo');

  for f in
    select fc.id,fc.target,fc.engine_run_id,fc.calendar_status
    from public.orbit_forecasts fc
    join public.orbit_engine_runs er on er.id=fc.engine_run_id
    where er.universe=ev.universe
      and fc.target_date=ev.draw_date
      and fc.target_slot=ev.draw_slot
      and fc.status='PREREGISTERED'
      and fc.cutoff_at<event_cutoff
      and fc.registered_at<event_cutoff
  loop
    if exists(select 1 from public.orbit_outcome_links
              where forecast_id=f.id and event_id=p_event_id) then
      continue;
    end if;

    select count(*) into score_count
    from public.orbit_forecast_scores where forecast_id=f.id;
    if score_count<>25 then
      raise exception 'Previsão % possui % escores; esperado 25',f.id,score_count;
    end if;

    select animal_group into top1
    from public.orbit_forecast_scores where forecast_id=f.id order by rank limit 1;
    select array_agg(animal_group order by rank) into selected
    from public.orbit_forecast_scores where forecast_id=f.id and rank<=2;
    if coalesce(array_length(selected,1),0)<>2 then
      raise exception 'Previsão % precisa conter exatamente dois grupos selecionados',f.id;
    end if;
    select array_agg(animal_group order by rank) into top3
    from public.orbit_forecast_scores where forecast_id=f.id and rank<=3;

    if f.target='TODOS' then
      select count(*) into hits
      from unnest(coalesce(selected,'{}'::smallint[])) s where s=any(actuals);
      select count(*) into positions_hit
      from unnest(actuals) a where a=any(coalesce(selected,'{}'::smallint[]));
      select count(*) into top1hits from unnest(actuals) a where a=top1;
      metrics=jsonb_build_object('target','TODOS','calendar_status',f.calendar_status,
        'actual_groups',actuals,'selection_size',2,'selected_groups',selected,
        'selected_group_hits',hits,'full_hit',(hits=2),'partial_hit',(hits=1),
        'no_hit',(hits=0),'positions_covered',positions_hit,
        'top1_positions_hit',top1hits,'top3_alternative_groups',top3);
    else
      pos=substring(f.target from 2)::integer;
      actual_group=actuals[pos];
      select rank into actual_rank from public.orbit_forecast_scores
      where forecast_id=f.id and animal_group=actual_group;
      metrics=jsonb_build_object('target',f.target,'calendar_status',f.calendar_status,
        'actual_group',actual_group,'actual_rank',actual_rank,'selection_size',2,
        'selected_groups',selected,'selected_hit',(actual_group=any(coalesce(selected,'{}'::smallint[]))),
        'top1_hit',(actual_rank=1),'top2_hit',(actual_rank<=2),
        'top3_alternative_hit',(actual_rank<=3),
        'reciprocal_rank',case when actual_rank>0 then 1.0/actual_rank else 0 end,
        'top3_alternative_groups',top3);
    end if;

    insert into public.orbit_outcome_links(forecast_id,event_id,metrics)
    values(f.id,p_event_id,metrics) on conflict(forecast_id,event_id) do nothing;
    insert into public.orbit_audit_events(entity_type,entity_id,action,payload)
    values('forecast',f.id::text,'SCORED',jsonb_build_object('event_id',p_event_id,'metrics',metrics));
    n=n+1;
  end loop;
  return n;
end $$;

-- Human-reviewed historical archive records remain candidates until explicitly confirmed.
-- A single-source archive is never auto-promoted; confirmation requires a reason and five positions.
create or replace function public.orbit_confirm_event(p_event_id uuid,p_reason text)
returns void language plpgsql security definer set search_path=public as 'declare
  v_status text; v_universe text; v_date date; v_slot time; v_reconciled_at timestamptz;
  v_valid_positions integer; v_single_positions integer;
begin
  if coalesce(trim(p_reason),'''')='''' then raise exception ''Motivo da confirmação obrigatório''; end if;
  select status,universe,draw_date,draw_slot,last_reconciled_at
    into v_status,v_universe,v_date,v_slot,v_reconciled_at
  from public.orbit_draw_events where id=p_event_id for update;
  if not found then raise exception ''Evento inexistente''; end if;
  if v_status not in (''CONSENSUS_SECONDARY'',''SINGLE_SOURCE_ARCHIVE'') then
    raise exception ''Evento não elegível para confirmação: %'',v_status;
  end if;
  if v_reconciled_at is null or exists(
    select 1 from public.orbit_source_observations o
    where o.universe=v_universe and o.draw_date=v_date and o.draw_slot=v_slot
      and o.observed_at>v_reconciled_at
  ) then
    raise exception ''Há observações posteriores à última reconciliação; reconcilie novamente antes de confirmar'';
  end if;
  select count(*) filter(where evidence_source_count >=
      case when v_status=''CONSENSUS_SECONDARY'' then 2 else 1 end),
    count(*) filter(where evidence_source_count=1)
    into v_valid_positions,v_single_positions
  from (
    select distinct on(position) position,evidence_source_count
    from public.orbit_draw_prizes where event_id=p_event_id
    order by position,version desc
  ) latest;
  if v_valid_positions<>5 then
    raise exception ''Confirmação exige cinco posições com evidência elegível para o status %'',v_status;
  end if;
  if v_status=''SINGLE_SOURCE_ARCHIVE'' and v_single_positions=0 then
    raise exception ''Evento SINGLE_SOURCE_ARCHIVE precisa conter ao menos uma posição de fonte única'';
  end if;
  update public.orbit_draw_events
  set status=''OFFICIAL_CONFIRMED'',confirmed_at=now(),confirmation_note=p_reason
  where id=p_event_id;
  insert into public.orbit_audit_events(entity_type,entity_id,action,reason,payload)
  values(''draw_event'',p_event_id::text,''OFFICIAL_CONFIRM'',p_reason,
    jsonb_build_object(''previous_status'',v_status,''date'',v_date,''slot'',v_slot,
      ''manual_homologation'',true,''single_source_positions'',v_single_positions));
  perform public.orbit_score_forecasts_for_event(p_event_id);
end;';
revoke all on function public.orbit_reconcile_event(date,time,text) from public,anon,authenticated;
revoke all on function public.orbit_confirm_event(uuid,text) from public,anon,authenticated;
grant execute on function public.orbit_confirm_event(uuid,text) to service_role;
grant execute on function public.orbit_reconcile_event(date,time,text) to service_role;
