-- Disposable CI fixture for the real run-engines Edge Function.
-- Two confirmed PT-RIO events provide enough history for all eight engines.
begin;
do $$
declare
  d date := (timezone('America/Sao_Paulo', now()))::date;
  ev uuid;
  p integer;
  groups_a smallint[] := array[1,5,10,15,20]::smallint[];
  groups_b smallint[] := array[2,6,11,16,21]::smallint[];
  g smallint;
begin
  insert into public.orbit_draw_events(universe,draw_date,draw_slot,status)
  values('PTI_REGULAR',d-2,'00:01','PENDING_RECONCILIATION')
  returning id into ev;
  for p in 1..5 loop
    g:=groups_a[p];
    insert into public.orbit_draw_prizes(event_id,position,version,milhar,animal_group,evidence_source_count,evidence_sources)
    values(ev,p,1,lpad((((g-1)*4)+1)::text,4,'0'),g,2,array['CI_SOURCE_A','CI_SOURCE_B']);
  end loop;
  update public.orbit_draw_events
     set status='OFFICIAL_CONFIRMED',confirmed_at=now()-interval '1 hour',
         confirmation_note='Fixture isolado de CI'
   where id=ev;

  insert into public.orbit_draw_events(universe,draw_date,draw_slot,status)
  values('PTI_REGULAR',d-1,'00:01','PENDING_RECONCILIATION')
  returning id into ev;
  for p in 1..5 loop
    g:=groups_b[p];
    insert into public.orbit_draw_prizes(event_id,position,version,milhar,animal_group,evidence_source_count,evidence_sources)
    values(ev,p,1,lpad((((g-1)*4)+1)::text,4,'0'),g,2,array['CI_SOURCE_A','CI_SOURCE_B']);
  end loop;
  update public.orbit_draw_events
     set status='OFFICIAL_CONFIRMED',confirmed_at=now()-interval '1 hour',
         confirmation_note='Fixture isolado de CI'
   where id=ev;

  insert into public.orbit_calendar_rules
    (universe,source_code,effective_from,weekday,draw_slot,evidence_note,status)
  values
    ('PTI_REGULAR','CI_FIXTURE',d,
     extract(dow from (d+1))::smallint,'00:01',
     'Regra temporária usada exclusivamente pelo teste integrado do runner','VALIDATED');
end;
$$;
commit;
