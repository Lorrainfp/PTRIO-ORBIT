-- Block early confirmation while preserving the audited manual review path
-- for complete single-source historical archive candidates.
create or replace function public.orbit_confirm_event(p_event_id uuid,p_reason text)
returns void
language plpgsql
security definer
set search_path=pg_catalog,public
as $$
declare
  v_status text;
  v_universe text;
  v_date date;
  v_slot time;
  v_reconciled_at timestamptz;
  v_valid_positions integer;
  v_single_positions integer;
  v_draw_at timestamptz;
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

  v_draw_at := ((v_date + v_slot) at time zone 'America/Sao_Paulo');
  if v_draw_at > clock_timestamp() then
    raise exception 'Evento futuro não pode ser confirmado antes do horário do sorteio';
  end if;

  if v_status not in ('CONSENSUS_SECONDARY','SINGLE_SOURCE_ARCHIVE') then
    raise exception 'Evento não elegível para confirmação: %',v_status;
  end if;

  if v_reconciled_at is null or exists (
    select 1
    from public.orbit_source_observations o
    where o.universe=v_universe
      and o.draw_date=v_date
      and o.draw_slot=v_slot
      and o.observed_at>v_reconciled_at
  ) then
    raise exception 'Há observações posteriores à última reconciliação; reconcilie novamente antes de confirmar';
  end if;

  select
    count(*) filter(where evidence_source_count >=
      case when v_status='CONSENSUS_SECONDARY' then 2 else 1 end),
    count(*) filter(where evidence_source_count=1)
  into v_valid_positions,v_single_positions
  from (
    select distinct on(position) position,evidence_source_count
    from public.orbit_draw_prizes
    where event_id=p_event_id
    order by position,version desc
  ) latest;

  if v_valid_positions<>5 then
    raise exception 'Confirmação exige cinco posições com evidência elegível para o status %',v_status;
  end if;

  if v_status='SINGLE_SOURCE_ARCHIVE' and v_single_positions=0 then
    raise exception 'Evento SINGLE_SOURCE_ARCHIVE precisa conter ao menos uma posição de fonte única';
  end if;

  update public.orbit_draw_events
  set status='OFFICIAL_CONFIRMED',
      confirmed_at=clock_timestamp(),
      confirmation_note=p_reason
  where id=p_event_id;

  insert into public.orbit_audit_events(entity_type,entity_id,action,reason,payload)
  values('draw_event',p_event_id::text,'OFFICIAL_CONFIRM',p_reason,
    jsonb_build_object('previous_status',v_status,'date',v_date,'slot',v_slot,
      'manual_homologation',true,'single_source_positions',v_single_positions));

  perform public.orbit_score_forecasts_for_event(p_event_id);
end;
$$;

revoke all on function public.orbit_confirm_event(uuid,text) from public,anon,authenticated;
grant execute on function public.orbit_confirm_event(uuid,text) to service_role;
