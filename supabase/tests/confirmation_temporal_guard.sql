-- A consensus-backed future event must remain unconfirmed until its draw time.
begin;
do $$
declare
  ev uuid;
  future_date date := (timezone('America/Sao_Paulo',now()))::date + 1;
  p integer;
  g smallint;
  actual_status text;
begin
  insert into public.orbit_draw_events(universe,draw_date,draw_slot,status,last_reconciled_at)
  values('PTI_REGULAR',future_date,'23:59','CONSENSUS_SECONDARY',clock_timestamp())
  returning id into ev;

  for p in 1..5 loop
    g:=p::smallint;
    insert into public.orbit_draw_prizes
      (event_id,position,version,milhar,animal_group,evidence_source_count,evidence_sources)
    values(ev,p,1,lpad((((g-1)*4)+1)::text,4,'0'),g,2,array['CI_SOURCE_A','CI_SOURCE_B']);
  end loop;

  begin
    perform public.orbit_confirm_event(ev,'Teste de bloqueio de evento futuro');
    raise exception 'A confirmação de evento futuro deveria ter sido bloqueada';
  exception when others then
    if position('Evento futuro não pode ser confirmado' in sqlerrm)=0 then
      raise;
    end if;
  end;

  select status into actual_status from public.orbit_draw_events where id=ev;
  if actual_status<>'CONSENSUS_SECONDARY' then
    raise exception 'Evento futuro mudou de estado: %',actual_status;
  end if;
end;
$$;
rollback;
