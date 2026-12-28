-- Regression: quarantined observations and reconciliation-ineligible sources
-- must never create a five-position consensus. Run after all migrations.
begin;
do $$
declare
  src_a uuid; src_b uuid; src_c uuid;
  raw_a uuid; raw_b uuid; raw_c uuid; raw_archive uuid;
  obs_id uuid; result jsonb; v_event_id uuid; archive_event_id uuid;
  pos integer; milhar char(4); grp integer;
  archive_date date := (timezone('America/Sao_Paulo',now()))::date - 1;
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
  if result->>'status'<>'SINGLE_SOURCE_ARCHIVE' then
    raise exception 'Quarantined/disabled sources must not contribute; one eligible source must remain an archive candidate: %',result;
  end if;
  if coalesce((result->>'positions_consensus')::integer,-1)<>0
     or coalesce((result->>'single_source_positions')::integer,-1)<>5 then
    raise exception 'Only the five observations from eligible source A may remain as single-source evidence: %',result;
  end if;
  if (select count(*) from public.orbit_draw_prizes
      where event_id=v_event_id and evidence_source_count=1)<>5 then
    raise exception 'The five eligible single-source positions must be preserved as unconfirmed archive evidence';
  end if;
  if (select status from public.orbit_draw_events where id=v_event_id)<>'SINGLE_SOURCE_ARCHIVE' then
    raise exception 'Single-source evidence must remain unconfirmed until explicit human review';
  end if;
  if (select count(*) from public.orbit_clean_observations
      where source_id=src_b or source_id=src_c) <> 0 then
    raise exception 'Quarantined or ineligible observations leaked into clean view';
  end if;

  -- A source assigned to the regular universe must not contribute Federal observations.
  insert into public.orbit_source_observations
    (raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version)
  values(raw_a,src_a,'FEDERAL_OFICIAL','2098-01-03','12:00',1,'0004',1,'test');
  if exists(select 1 from public.orbit_clean_observations
      where source_id=src_a and universe='FEDERAL_OFICIAL' and draw_date='2098-01-03') then
    raise exception 'A regular source leaked observations into the Federal universe';
  end if;
  result:=public.orbit_reconcile_event('2098-01-03','12:00','FEDERAL_OFICIAL');
  v_event_id:=(result->>'event_id')::uuid;
  if result->>'status'<>'PENDING_RECONCILIATION'
     or exists(select 1 from public.orbit_draw_prizes where event_id=v_event_id) then
    raise exception 'Cross-universe observations must not create Federal prizes: %',result;
  end if;

  -- A complete one-source archive remains a candidate, not an automatic official result.
  insert into public.orbit_raw_captures(source_id,requested_url,content_sha256,byte_length,capture_status)
  values(src_a,'test://archive',repeat('d',64),1,'FETCHED') returning id into raw_archive;
  for pos in 1..5 loop
    milhar:=lpad((pos*4)::text,4,'0')::char(4);
    grp:=case when right(milhar,2)='00' then 25 else ((right(milhar,2)::int-1)/4)+1 end;
    insert into public.orbit_source_observations
      (raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version)
    values(raw_archive,src_a,'PTI_REGULAR',archive_date,'00:01',pos,milhar,grp,'test');
  end loop;
  result:=public.orbit_reconcile_event(archive_date,'00:01','PTI_REGULAR');
  archive_event_id:=(result->>'event_id')::uuid;
  if result->>'status'<>'SINGLE_SOURCE_ARCHIVE' then
    raise exception 'Five positions from one archive source must remain SINGLE_SOURCE_ARCHIVE: %',result;
  end if;
  if (select status from public.orbit_draw_events where id=archive_event_id)<>'SINGLE_SOURCE_ARCHIVE'
     or (select count(*) from public.orbit_draw_prizes where event_id=archive_event_id and evidence_source_count=1)<>5 then
    raise exception 'Single-source archive evidence must be preserved as an unconfirmed candidate';
  end if;
  -- A human review does not waive the required two-source consensus.
  begin
    perform public.orbit_confirm_event(archive_event_id,'Revisão humana de candidato de fonte única');
    raise exception 'A fonte única não pode ser promovida sem consenso de duas fontes';
  exception when others then
    if position('Evento não elegível para confirmação' in sqlerrm)=0 then
      raise;
    end if;
  end;
  if (select status from public.orbit_draw_events where id=archive_event_id)<>'SINGLE_SOURCE_ARCHIVE' then
    raise exception 'Single-source archive evidence must remain unconfirmed without two-source consensus';
  end if;
end $$;
rollback;
