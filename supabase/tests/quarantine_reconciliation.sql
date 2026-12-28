-- Regression: quarantined observations and reconciliation-ineligible sources
-- must never create a five-position consensus. Run after migrations 0001-0020.
begin;
do $$
declare
  src_a uuid; src_b uuid; src_c uuid;
  raw_a uuid; raw_b uuid; raw_c uuid;
  obs_id uuid; result jsonb; v_event_id uuid;
  pos integer; milhar char(4); grp integer;
begin
  insert into public.orbit_sources(code,label,base_url,universe,enabled,reconciliation_eligible)
  values
    ('TEST_QUARANTINE_A','Test A','test://a','PTI_REGULAR',true,true),
    ('TEST_QUARANTINE_B','Test B','test://b','PTI_REGULAR',true,true),
    ('TEST_DISABLED_C','Test C','test://c','PTI_REGULAR',false,false)
  on conflict(code) do update set enabled=excluded.enabled,
    reconciliation_eligible=excluded.reconciliation_eligible;
  select id into src_a from public.orbit_sources where code='TEST_QUARANTINE_A';
  select id into src_b from public.orbit_sources where code='TEST_QUARANTINE_B';
  select id into src_c from public.orbit_sources where code='TEST_DISABLED_C';

  insert into public.orbit_raw_captures(source_id,requested_url,content_sha256,byte_length,capture_status)
  values(src_a,'test://a',repeat('a',64),1,'FETCHED') returning id into raw_a;
  insert into public.orbit_raw_captures(source_id,requested_url,content_sha256,byte_length,capture_status)
  values(src_b,'test://b',repeat('b',64),1,'FETCHED') returning id into raw_b;
  insert into public.orbit_raw_captures(source_id,requested_url,content_sha256,byte_length,capture_status)
  values(src_c,'test://c',repeat('c',64),1,'FETCHED') returning id into raw_c;

  for pos in 1..5 loop
    milhar:=lpad((pos*4)::text,4,'0')::char(4);
    grp:=case when right(milhar,2)='00' then 25 else ((right(milhar,2)::int-1)/4)+1 end;
    insert into public.orbit_source_observations
      (raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version)
    values(raw_a,src_a,'PTI_REGULAR','2098-01-01','12:00',pos,milhar,grp,'test');

    insert into public.orbit_source_observations
      (raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version)
    values(raw_b,src_b,'PTI_REGULAR','2098-01-01','12:00',pos,milhar,grp,'test')
    returning id into obs_id;
    insert into public.orbit_quarantine
      (raw_capture_id,source_observation_id,universe,draw_date,draw_slot,position,reason_code,details)
    values(raw_b,obs_id,'PTI_REGULAR','2098-01-01','12:00',pos,'TEST_QUARANTINED','{}');

    insert into public.orbit_source_observations
      (raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version)
    values(raw_c,src_c,'PTI_REGULAR','2098-01-01','12:00',pos,milhar,grp,'test');
  end loop;

  if (select count(*) from public.orbit_clean_observations
      where draw_date='2098-01-01' and draw_slot='12:00') <> 5 then
    raise exception 'Expected exactly five clean observations from eligible source A';
  end if;

  result:=public.orbit_reconcile_event('2098-01-01','12:00','PTI_REGULAR');
  v_event_id:=(result->>'event_id')::uuid;
  if result->>'status'<>'PENDING_RECONCILIATION' then
    raise exception 'Quarantine/disabled sources must not create consensus: %',result;
  end if;
  if exists(select 1 from public.orbit_draw_prizes where event_id=v_event_id) then
    raise exception 'No prize may be consolidated from only one eligible source';
  end if;
  if (select count(*) from public.orbit_clean_observations
      where source_id=src_b or source_id=src_c) <> 0 then
    raise exception 'Quarantined or ineligible observations leaked into clean view';
  end if;
end $$;
rollback;
