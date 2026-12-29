begin;
insert into public.orbit_engine_runs
(id,engine_id,engine_version,mode,universe,target,slot,date_from,date_to,cutoff_at,dataset_sha256,parameters,result_summary)
values
('11111111-1111-4111-8111-111111111111','frequency_distribution_v1','test_v2','LIVE','PTI_REGULAR','G1','12:00','2026-01-01','2026-01-01','2026-01-01 13:59:00+00',repeat('a',64),'{}','{}'),
('22222222-2222-4222-8222-222222222222','frequency_distribution_v1','test_v2','LIVE','PTI_REGULAR','G2','12:00','2026-01-01','2026-01-01','2026-01-01 13:59:00+00',repeat('b',64),'{}','{}'),
('33333333-3333-4333-8333-333333333333','frequency_distribution_v1','test_v2','LIVE','PTI_REGULAR','TODOS','12:00','2026-01-01','2026-01-01','2026-01-01 13:59:00+00',repeat('c',64),'{}','{}'),
('44444444-4444-4444-8444-444444444444','trajectory_race_v1','test_v2','LIVE','PTI_REGULAR','G1','12:00','2026-01-01','2026-01-01','2026-01-01 15:01:00+00',repeat('d',64),'{}','{}'),
('55555555-5555-4555-8555-555555555555','legacy_multi_pick_v1','legacy_v1','LIVE','PTI_REGULAR','G1','12:00','2026-01-01','2026-01-01','2026-01-01 13:59:00+00',repeat('f',64),'{}','{}');
insert into public.orbit_engine_runs
(id,engine_id,engine_version,mode,universe,target,slot,date_from,date_to,cutoff_at,dataset_sha256,parameters,result_summary)
values('66666666-6666-4666-8666-666666666666','frequency_distribution_v1','test_null_v3','LIVE','PTI_REGULAR','TODOS','12:00','2026-01-01','2026-01-01','2026-01-01 13:59:00+00',repeat('6',64),'{}','{}');
insert into public.orbit_forecasts
(id,engine_run_id,universe,engine_id,engine_version,target,target_date,target_slot,registered_at,cutoff_at,dataset_sha256,selected_groups,selected_group,baseline_name,rationale,calendar_status,probability_status,score_semantics)
values
('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','11111111-1111-4111-8111-111111111111','PTI_REGULAR','frequency_distribution_v1','test_v2','G1','2026-01-01','12:00','2026-01-01 13:58:00+00','2026-01-01 13:59:00+00',repeat('a',64),array[7]::smallint[],7,'test','{}','VALIDATED','NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE'),
('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb','22222222-2222-4222-8222-222222222222','PTI_REGULAR','frequency_distribution_v1','test_v2','G2','2026-01-01','12:00','2026-01-01 13:58:00+00','2026-01-01 13:59:00+00',repeat('b',64),array[25]::smallint[],25,'test','{}','VALIDATED','NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE'),
('cccccccc-cccc-4ccc-8ccc-cccccccccccc','33333333-3333-4333-8333-333333333333','PTI_REGULAR','frequency_distribution_v1','test_v2','TODOS','2026-01-01','12:00','2026-01-01 13:58:00+00','2026-01-01 13:59:00+00',repeat('c',64),array[7,2]::smallint[],7,'test','{}','VALIDATED','NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE'),
('dddddddd-dddd-4ddd-8ddd-dddddddddddd','44444444-4444-4444-8444-444444444444','PTI_REGULAR','trajectory_race_v1','test_v2','G1','2026-01-01','12:00','2026-01-01 15:01:00+00','2026-01-01 15:01:00+00',repeat('d',64),array[7]::smallint[],7,'test','{}','VALIDATED','NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE'),
('ffffffff-ffff-4fff-8fff-ffffffffffff','55555555-5555-4555-8555-555555555555','PTI_REGULAR','legacy_multi_pick_v1','legacy_v1','G1','2026-01-01','12:00','2026-01-01 13:58:00+00','2026-01-01 13:59:00+00',repeat('f',64),array[7,8]::smallint[],null,'legacy','{}','VALIDATED','NOT_AVAILABLE','LEGACY_MULTI_PICK');
insert into public.orbit_forecasts
(id,engine_run_id,universe,engine_id,engine_version,target,target_date,target_slot,registered_at,cutoff_at,dataset_sha256,selected_groups,selected_group,baseline_name,rationale,calendar_status,probability_status,score_semantics)
values('12121212-1212-4212-8212-121212121212','66666666-6666-4666-8666-666666666666','PTI_REGULAR','frequency_distribution_v1','test_null_v3','TODOS','2026-01-01','12:00','2026-01-01 13:58:00+00','2026-01-01 13:59:00+00',repeat('6',64),array[7,8]::smallint[],7,'test','{}','VALIDATED','NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE');
-- The legacy scorer still evaluates archived two-pick forecasts from their 25-row score ledger.
-- Keep this legacy fixture complete while excluding it from the current one-pick performance denominator.
insert into public.orbit_forecast_scores(forecast_id,animal_group,score,rank)
select 'ffffffff-ffff-4fff-8fff-ffffffffffff'::uuid,animal_group,
       (26-rank)::double precision,rank::smallint
from (
  select g::smallint as animal_group,
         row_number() over(order by case when g=7 then 0 when g=8 then 1 else 2 end,g) as rank
  from generate_series(1,25) g
) ranked;

insert into public.orbit_draw_events(universe,draw_date,draw_slot,status)
values('PTI_REGULAR','2026-01-01','12:00','PENDING_RECONCILIATION');
-- Build the event from two independent source observations and run the real
-- reconciliation path. Confirmation must never accept manually seeded consensus
-- rows that have no corresponding, current source-observation history.
do $$
declare
  source_a uuid;
  source_b uuid;
  raw_a uuid;
  raw_b uuid;
  v_result jsonb;
begin
  select id into source_a from public.orbit_sources where code='OJOGODOBICHO';
  select id into source_b from public.orbit_sources where code='RESULTADO_FACIL';

  insert into public.orbit_raw_captures(source_id,requested_url,http_status,content_type,content_sha256,byte_length,capture_status,parser_version)
  values(source_a,'https://test.invalid/forecast-scoring-a',200,'text/html',repeat('a',64),1,'FETCHED','test')
  returning id into raw_a;
  insert into public.orbit_raw_captures(source_id,requested_url,http_status,content_type,content_sha256,byte_length,capture_status,parser_version)
  values(source_b,'https://test.invalid/forecast-scoring-b',200,'text/html',repeat('b',64),1,'FETCHED','test')
  returning id into raw_b;

  insert into public.orbit_source_observations(raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version,observed_at)
  select raw_a,source_a,'PTI_REGULAR','2026-01-01','12:00',v.position,v.milhar,v.animal_group,'test',clock_timestamp()
  from (values
    (1,'0025'::char(4),7::smallint),
    (2,'0005'::char(4),2::smallint),
    (3,'0009'::char(4),3::smallint),
    (4,'0013'::char(4),4::smallint),
    (5,'0017'::char(4),5::smallint)
  ) v(position,milhar,animal_group);
  insert into public.orbit_source_observations(raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version,observed_at)
  select raw_b,source_b,'PTI_REGULAR','2026-01-01','12:00',v.position,v.milhar,v.animal_group,'test',clock_timestamp()
  from (values
    (1,'0025'::char(4),7::smallint),
    (2,'0005'::char(4),2::smallint),
    (3,'0009'::char(4),3::smallint),
    (4,'0013'::char(4),4::smallint),
    (5,'0017'::char(4),5::smallint)
  ) v(position,milhar,animal_group);

  v_result:=public.orbit_reconcile_event('2026-01-01','12:00','PTI_REGULAR');
  if v_result->>'status'<>'CONSENSUS_SECONDARY' or (v_result->>'positions_consensus')::integer<>5 then
    raise exception 'Fixture must create five reconciled positions from two sources: %',v_result;
  end if;
end $$;
-- Eight forecasts split across two calendar cohorts must not be combined into a false 8/8 set.
insert into public.orbit_engine_runs
(id,engine_id,engine_version,mode,universe,target,slot,date_from,date_to,cutoff_at,dataset_sha256,parameters,result_summary)
select md5('cohort-run-'||i)::uuid,'cohort_engine_'||i,'cohort_v1','LIVE','PTI_REGULAR','G3','12:00',
       '2026-01-01','2026-01-01','2026-01-01 13:59:00+00',repeat('g',64),'{}','{}'
from generate_series(1,8) i;
insert into public.orbit_forecasts
(id,engine_run_id,universe,engine_id,engine_version,target,target_date,target_slot,registered_at,cutoff_at,dataset_sha256,selected_groups,selected_group,baseline_name,rationale,calendar_status,probability_status,score_semantics)
select md5('cohort-forecast-'||i)::uuid,md5('cohort-run-'||i)::uuid,'PTI_REGULAR','cohort_engine_'||i,'cohort_v1','G3',
       '2026-01-01','12:00','2026-01-01 13:58:00+00','2026-01-01 13:59:00+00',repeat('g',64),
       array[case when i%2=1 then 3 else 25 end]::smallint[],
       case when i%2=1 then 3 else 25 end,'cohort_test','{}',
       case when i<=4 then 'VALIDATED' else 'PROVISIONAL' end,
       'NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE'
from generate_series(1,8) i;
-- Reconcile immediately before confirmation: this is required because confirmation rejects
-- any source observation newer than the event's last reconciliation timestamp.
select public.orbit_reconcile_event('2026-01-01','12:00','PTI_REGULAR');
select public.orbit_confirm_event(
 (select id from public.orbit_draw_events where universe='PTI_REGULAR' and draw_date='2026-01-01' and draw_slot='12:00'),
 'Teste automatizado: cinco posições com consenso de duas fontes'
);
do $$
begin
 if (select metrics->>'status' from public.orbit_outcome_links where forecast_id='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa') <> 'HIT' then raise exception 'G1 forecast should score HIT'; end if;
 if (select metrics->>'status' from public.orbit_outcome_links where forecast_id='bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb') <> 'MISS' then raise exception 'G2 forecast should score MISS'; end if;
 if (select metrics->>'status' from public.orbit_outcome_links where forecast_id='cccccccc-cccc-4ccc-8ccc-cccccccccccc') <> 'HIT' then raise exception 'TODOS forecast should score full HIT only when both groups appear'; end if;
 if (select metrics->>'hit_count' from public.orbit_outcome_links where forecast_id='cccccccc-cccc-4ccc-8ccc-cccccccccccc') <> '2' then raise exception 'TODOS full hit must record two matching groups'; end if;
 if (select metrics->>'status' from public.orbit_outcome_links where forecast_id='12121212-1212-4212-8212-121212121212') <> 'PARTIAL' then raise exception 'TODOS must score exactly one matching group as PARTIAL'; end if;
 if (select metrics->>'hit_count' from public.orbit_outcome_links where forecast_id='12121212-1212-4212-8212-121212121212') <> '1' then raise exception 'TODOS partial hit must record exactly one matching group'; end if;
 if (select partials from public.orbit_forecast_performance_system where universe='PTI_REGULAR' and target='TODOS') <> 1 then raise exception 'System performance must expose one partial TODOS outcome'; end if;
 if (select evaluable from public.orbit_forecast_performance_system where universe='PTI_REGULAR' and target='TODOS') <> 2 then raise exception 'System performance denominator must include full and partial TODOS outcomes'; end if;
 if abs((select hit_rate from public.orbit_forecast_performance_system where universe='PTI_REGULAR' and target='TODOS')-0.5)>0.000001 then raise exception 'Full-hit rate must count partial outcomes as evaluated non-full hits'; end if;
 if (select sum(partials) from public.orbit_forecast_performance_by_engine where universe='PTI_REGULAR' and engine_id='frequency_distribution_v1' and target='TODOS') <> 1 then raise exception 'Per-engine performance must expose partial TODOS outcomes'; end if;
 if (select partials from public.orbit_forecast_performance_system_slot where universe='PTI_REGULAR' and target='TODOS' and target_slot='12:00') <> 1 then raise exception 'Slot performance must expose partial TODOS outcomes'; end if;
 if abs((select hit_rate from public.orbit_forecast_performance_system_slot where universe='PTI_REGULAR' and target='TODOS' and target_slot='12:00')-0.5)>0.000001 then raise exception 'Slot hit_rate denominator must include PARTIAL as evaluated non-full hit'; end if;
 if (select sum(partials) from public.orbit_forecast_performance_by_engine_slot where universe='PTI_REGULAR' and engine_id='frequency_distribution_v1' and target='TODOS' and target_slot='12:00') <> 1 then raise exception 'Per-engine slot performance must expose partial TODOS outcomes'; end if;
 if (select evaluated_events from public.orbit_forecast_performance_system_slot where universe='PTI_REGULAR' and target='TODOS' and target_slot='12:00') <> 1 then raise exception 'Slot performance must expose evaluated events'; end if;
 if (select evaluated_engine_sets from public.orbit_forecast_performance_system_slot where universe='PTI_REGULAR' and target='TODOS' and target_slot='12:00') <> 2 then raise exception 'Slot performance must count engine-version sets'; end if;
 if (select engine_sets_with_any_hit from public.orbit_forecast_performance_system_slot where universe='PTI_REGULAR' and target='TODOS' and target_slot='12:00') <> 0 then raise exception 'A one-engine fixture must not count as a complete eight-engine set with a hit'; end if;
 if (select count(*) from public.orbit_forecast_dashboard where id in ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb','cccccccc-cccc-4ccc-8ccc-cccccccccccc') and status='SCORED') <> 3 then raise exception 'All eligible forecasts must be presented as SCORED through append-only outcome links'; end if;
 if (select count(*) from public.orbit_forecasts where id in ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb','cccccccc-cccc-4ccc-8ccc-cccccccccccc') and status='PREREGISTERED') <> 3 then raise exception 'Forecast source rows must remain immutable'; end if;
 if exists(select 1 from public.orbit_outcome_links where forecast_id='dddddddd-dddd-4ddd-8ddd-dddddddddddd') then raise exception 'A forecast registered after the scheduled event cutoff must not be scored'; end if;
 if (select status from public.orbit_forecasts where id='dddddddd-dddd-4ddd-8ddd-dddddddddddd') <> 'PREREGISTERED' then raise exception 'A late forecast must remain pending, not be scored'; end if;
 if (select count(*) from public.orbit_stage_runs where component='SCORING' and stage='APPLY_CONFIRMED_OUTCOMES' and status='SUCCESS' and records_in=12 and records_out=12 and details->>'event_id'=(select id::text from public.orbit_draw_events where universe='PTI_REGULAR' and draw_date='2026-01-01' and draw_slot='12:00')) <> 1 then raise exception 'Scoring telemetry must record all eleven eligible forecasts'; end if;
 if (select count(*) from public.orbit_outcome_links ol join public.orbit_forecasts fc on fc.id=ol.forecast_id where ol.event_id=(select id from public.orbit_draw_events where universe='PTI_REGULAR' and draw_date='2026-01-01' and draw_slot='12:00') and fc.status='PREREGISTERED' and fc.selected_group is not null and ol.metrics->>'status' in ('HIT','MISS','PARTIAL')) <> 12 then raise exception 'All eleven eligible forecasts must have persisted outcomes'; end if;
 if (select pending from public.orbit_forecast_performance_system where universe='PTI_REGULAR' and target='G1') <> 1 then raise exception 'System-level pending count must exclude forecasts with outcome links'; end if;
 if (select complete_engine_sets from public.orbit_forecast_performance_system where universe='PTI_REGULAR' and target='G3') <> 0 then raise exception 'Calendar cohorts must not combine into a false complete eight-engine set'; end if;
 if (select evaluated_engine_sets from public.orbit_forecast_performance_system where universe='PTI_REGULAR' and target='G3') <> 2 then raise exception 'System performance must preserve the two separate calendar cohorts'; end if;
 if (select complete_engine_sets from public.orbit_forecast_performance_system_slot where universe='PTI_REGULAR' and target='G3' and target_slot='12:00') <> 0 then raise exception 'Slot performance must not combine calendar cohorts'; end if;
 if (select pending from public.orbit_forecast_performance_system_slot where universe='PTI_REGULAR' and target='G1' and target_slot='12:00') <> 1 then raise exception 'Slot-level pending count must exclude forecasts with outcome links'; end if;
 if exists(select 1 from public.orbit_forecast_performance_by_engine where engine_id='legacy_multi_pick_v1') then raise exception 'Legacy multi-pick forecasts must not enter official performance denominators'; end if;
end $$;

do $$
begin
 begin
  insert into public.orbit_forecasts
  (id,engine_run_id,universe,engine_id,engine_version,target,target_date,target_slot,registered_at,cutoff_at,dataset_sha256,selected_groups,selected_group,baseline_name,rationale,calendar_status,probability_status,score_semantics)
  values
  ('eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee','11111111-1111-4111-8111-111111111111','FEDERAL_OFICIAL','frequency_distribution_v1','test_v2','G3','2026-01-01','12:00','2026-01-01 13:58:00+00','2026-01-01 13:59:00+00',repeat('e',64),array[7]::smallint[],7,'test','{}','VALIDATED','NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE');
  raise exception 'A forecast with a universe different from its engine run must be rejected';
 exception when check_violation then
  null;
 end;
end $$;

-- New forecasts use one group for positional targets; TODOS requires two distinct groups.
do $$
declare rejected boolean:=false;
begin
 begin
  insert into public.orbit_forecasts
  (id,engine_run_id,universe,engine_id,engine_version,target,target_date,target_slot,registered_at,cutoff_at,dataset_sha256,selected_groups,selected_group,baseline_name,rationale,calendar_status,probability_status,score_semantics)
  values
  ('99999999-9999-4999-8999-999999999999','11111111-1111-4111-8111-111111111111','PTI_REGULAR','frequency_distribution_v1','test_v2','G4','2026-01-02','12:00','2026-01-02 13:58:00+00','2026-01-02 13:59:00+00',repeat('9',64),array[7,8]::smallint[],7,'test','{}','VALIDATED','NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE');
 exception when others then
  rejected := sqlerrm='selected_groups must contain exactly selected_group in 1..25';
 end;
 if not rejected then raise exception 'Positional forecast must reject multiple principal selections'; end if;
end $$;

-- The audit panel's health contract must expose all indicators it requests.
do $$
declare v record;
begin
 select last_engine_run,latest_snapshot_date,pending_events,single_source_events
 into v
 from public.orbit_service_health_complete;
 if v.pending_events is null or v.single_source_events is null then
  raise exception 'Operational health counters must be non-null';
 end if;
end $$;

-- Repeated confirmation must not create duplicate outcome links or scoring telemetry.
do $$
declare
 v_links_before integer;
 v_stage_before integer;
 v_links_after integer;
 v_stage_after integer;
begin
 select count(*) into v_links_before from public.orbit_outcome_links;
 select count(*) into v_stage_before from public.orbit_stage_runs where component='SCORING' and stage='APPLY_CONFIRMED_OUTCOMES';
 update public.orbit_draw_events set status='OFFICIAL_CONFIRMED'
 where universe='PTI_REGULAR' and draw_date='2026-01-01' and draw_slot='12:00';
 select count(*) into v_links_after from public.orbit_outcome_links;
 select count(*) into v_stage_after from public.orbit_stage_runs where component='SCORING' and stage='APPLY_CONFIRMED_OUTCOMES';
 if v_links_after<>v_links_before then raise exception 'Repeated confirmation duplicated outcome links'; end if;
 if v_stage_after<>v_stage_before then raise exception 'Repeated confirmation duplicated scoring telemetry'; end if;
end $$;

-- Five stored positions are not sufficient when one position lacks independent-source consensus.
do $$
declare
 v_event uuid;
 v_rejected boolean:=false;
begin
 insert into public.orbit_draw_events(universe,draw_date,draw_slot,status)
 values('PTI_REGULAR','2026-01-02','12:00','CONSENSUS_SECONDARY')
 returning id into v_event;
 insert into public.orbit_draw_prizes(event_id,position,version,milhar,animal_group,evidence_source_count,evidence_sources)
 values
 (v_event,1,1,'0025',7,2,array['A','B']),
 (v_event,2,1,'0005',2,2,array['A','B']),
 (v_event,3,1,'0009',3,1,array['A']),
 (v_event,4,1,'0013',4,2,array['A','B']),
 (v_event,5,1,'0017',5,2,array['A','B']);
 begin
  perform public.orbit_confirm_event(v_event,'Teste de rejeição por consenso insuficiente');
 exception when others then
  v_rejected:=true;
 end;
 if not v_rejected then raise exception 'Event with a single-source position must not be confirmed'; end if;
 update public.orbit_draw_events set status='CONFLICT' where id=v_event;
 v_rejected:=false;
 begin
  perform public.orbit_confirm_event(v_event,'Teste de rejeição de conflito');
 exception when others then
  v_rejected:=true;
 end;
 if not v_rejected then raise exception 'Conflicted event must not be confirmed'; end if;
end $$;

-- Revisions from one source must not create a false conflict; newer evidence must invalidate stale consensus.
do $$
declare
  source_a uuid;
  source_b uuid;
  raw_a_old uuid;
  raw_a_new uuid;
  raw_b_new uuid;
  raw_b_conflict uuid;
  v_event uuid;
  v_result jsonb;
  v_rejected boolean:=false;
begin
  select id into source_a from public.orbit_sources where code='OJOGODOBICHO';
  select id into source_b from public.orbit_sources where code='RESULTADO_FACIL';

  insert into public.orbit_raw_captures(source_id,requested_url,http_status,content_type,content_sha256,byte_length,capture_status,parser_version)
  values(source_a,'https://test.invalid/old',200,'text/html',repeat('1',64),1,'FETCHED','test')
  returning id into raw_a_old;
  insert into public.orbit_raw_captures(source_id,requested_url,http_status,content_type,content_sha256,byte_length,capture_status,parser_version)
  values(source_a,'https://test.invalid/new-a',200,'text/html',repeat('2',64),1,'FETCHED','test')
  returning id into raw_a_new;
  insert into public.orbit_raw_captures(source_id,requested_url,http_status,content_type,content_sha256,byte_length,capture_status,parser_version)
  values(source_b,'https://test.invalid/new-b',200,'text/html',repeat('3',64),1,'FETCHED','test')
  returning id into raw_b_new;

  insert into public.orbit_source_observations(raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version,observed_at)
  values(raw_a_old,source_a,'PTI_REGULAR','2026-01-03','12:00',1,'0024',6,'test',now()-interval '10 minutes');

  insert into public.orbit_source_observations(raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version,observed_at)
  select raw_a_new,source_a,'PTI_REGULAR','2026-01-03','12:00',v.position,v.milhar,v.animal_group,'test',now()-interval '5 minutes'
  from (values
    (1,'0025'::char(4),7::smallint),
    (2,'0005'::char(4),2::smallint),
    (3,'0009'::char(4),3::smallint),
    (4,'0013'::char(4),4::smallint),
    (5,'0017'::char(4),5::smallint)
  ) v(position,milhar,animal_group);

  insert into public.orbit_source_observations(raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version,observed_at)
  select raw_b_new,source_b,'PTI_REGULAR','2026-01-03','12:00',v.position,v.milhar,v.animal_group,'test',now()-interval '5 minutes'
  from (values
    (1,'0025'::char(4),7::smallint),
    (2,'0005'::char(4),2::smallint),
    (3,'0009'::char(4),3::smallint),
    (4,'0013'::char(4),4::smallint),
    (5,'0017'::char(4),5::smallint)
  ) v(position,milhar,animal_group);

  v_result:=public.orbit_reconcile_event('2026-01-03','12:00','PTI_REGULAR');
  if v_result->>'status'<>'CONSENSUS_SECONDARY' or (v_result->>'positions_consensus')::integer<>5 then
    raise exception 'Latest-per-source reconciliation should produce five consensual positions: %',v_result;
  end if;
  v_event:=(v_result->>'event_id')::uuid;
  if (select milhar from public.orbit_draw_prizes where event_id=v_event and position=1 order by version desc limit 1)<>'0025' then
    raise exception 'The latest source observation must supersede the earlier value without deleting it';
  end if;

  insert into public.orbit_raw_captures(source_id,requested_url,http_status,content_type,content_sha256,byte_length,capture_status,parser_version)
  values(source_b,'https://test.invalid/conflict',200,'text/html',repeat('4',64),1,'FETCHED','test')
  returning id into raw_b_conflict;
  insert into public.orbit_source_observations(raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version,observed_at)
  values(raw_b_conflict,source_b,'PTI_REGULAR','2026-01-03','12:00',2,'0006',2,'test',now()+interval '1 second');

  begin
    perform public.orbit_confirm_event(v_event,'Não pode confirmar com observação posterior à reconciliação');
  exception when others then
    v_rejected:=true;
  end;
  if not v_rejected then raise exception 'Stale consensus must not be confirmed after a new observation'; end if;

  v_result:=public.orbit_reconcile_event('2026-01-03','12:00','PTI_REGULAR');
  if v_result->>'status'<>'CONFLICT' then
    raise exception 'Conflicting latest observations from distinct sources must remain quarantined: %',v_result;
  end if;
  v_rejected:=false;
  begin
    perform public.orbit_confirm_event(v_event,'Não pode confirmar evento em conflito');
  exception when others then
    v_rejected:=true;
  end;
  if not v_rejected then raise exception 'A conflicted event must not be confirmed'; end if;
end $$;

-- Automated reconciliation must never rewrite a previously confirmed event.
do $$
declare
  source_a uuid;
  raw_id uuid;
  v_event uuid;
  v_before char(4);
  v_after char(4);
  v_result jsonb;
begin
  select id into source_a from public.orbit_sources where code='OJOGODOBICHO';
  select id into v_event from public.orbit_draw_events
  where universe='PTI_REGULAR' and draw_date='2026-01-01' and draw_slot='12:00';
  select milhar into v_before from public.orbit_draw_prizes
  where event_id=v_event and position=1 order by version desc limit 1;
  insert into public.orbit_raw_captures(source_id,requested_url,http_status,content_type,content_sha256,byte_length,capture_status,parser_version)
  values(source_a,'https://test.invalid/late-after-confirmation',200,'text/html',repeat('5',64),1,'FETCHED','test')
  returning id into raw_id;
  insert into public.orbit_source_observations(raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version,observed_at)
  values(raw_id,source_a,'PTI_REGULAR','2026-01-01','12:00',1,'0024',6,'test',now()+interval '2 seconds');
  v_result:=public.orbit_reconcile_event('2026-01-01','12:00','PTI_REGULAR');
  if v_result->>'status'<>'OFFICIAL_CONFIRMED' or v_result->>'blocked_after_confirmation'<>'true' then
    raise exception 'Automated reconciliation must report that official event was preserved: %',v_result;
  end if;
  select milhar into v_after from public.orbit_draw_prizes
  where event_id=v_event and position=1 order by version desc limit 1;
  if v_after is distinct from v_before then
    raise exception 'Automated reconciliation changed a confirmed prize';
  end if;
  if (select status from public.orbit_draw_events where id=v_event)<>'OFFICIAL_CONFIRMED' then
    raise exception 'Automated reconciliation changed official event status';
  end if;
end $$;

-- Revisions from one source must not create a false conflict; newer evidence invalidates stale consensus.
do $$
declare source_a uuid; source_b uuid; raw_a_old uuid; raw_a_new uuid; raw_b_new uuid; raw_b_conflict uuid;
        v_event uuid; v_result jsonb; v_rejected boolean:=false;
begin
  select id into source_a from public.orbit_sources where code='OJOGODOBICHO';
  select id into source_b from public.orbit_sources where code='RESULTADO_FACIL';
  insert into public.orbit_raw_captures(source_id,requested_url,http_status,content_type,content_sha256,byte_length,capture_status,parser_version)
  values(source_a,'https://test.invalid/old',200,'text/html',repeat('6',64),1,'FETCHED','test') returning id into raw_a_old;
  insert into public.orbit_raw_captures(source_id,requested_url,http_status,content_type,content_sha256,byte_length,capture_status,parser_version)
  values(source_a,'https://test.invalid/new-a',200,'text/html',repeat('7',64),1,'FETCHED','test') returning id into raw_a_new;
  insert into public.orbit_raw_captures(source_id,requested_url,http_status,content_type,content_sha256,byte_length,capture_status,parser_version)
  values(source_b,'https://test.invalid/new-b',200,'text/html',repeat('8',64),1,'FETCHED','test') returning id into raw_b_new;
  insert into public.orbit_source_observations(raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version,observed_at)
  values(raw_a_old,source_a,'PTI_REGULAR','2026-01-04','12:00',1,'0024',6,'test',now()-interval '10 minutes');
  insert into public.orbit_source_observations(raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version,observed_at)
  select raw_a_new,source_a,'PTI_REGULAR','2026-01-04','12:00',v.position,v.milhar,v.animal_group,'test',now()-interval '5 minutes'
  from (values (1,'0025'::char(4),7::smallint),(2,'0005'::char(4),2::smallint),(3,'0009'::char(4),3::smallint),(4,'0013'::char(4),4::smallint),(5,'0017'::char(4),5::smallint)) v(position,milhar,animal_group);
  insert into public.orbit_source_observations(raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version,observed_at)
  select raw_b_new,source_b,'PTI_REGULAR','2026-01-04','12:00',v.position,v.milhar,v.animal_group,'test',now()-interval '5 minutes'
  from (values (1,'0025'::char(4),7::smallint),(2,'0005'::char(4),2::smallint),(3,'0009'::char(4),3::smallint),(4,'0013'::char(4),4::smallint),(5,'0017'::char(4),5::smallint)) v(position,milhar,animal_group);
  v_result:=public.orbit_reconcile_event('2026-01-04','12:00','PTI_REGULAR');
  if v_result->>'status'<>'CONSENSUS_SECONDARY' or (v_result->>'positions_consensus')::integer<>5 then
    raise exception 'Latest-per-source reconciliation should produce five consensual positions: %',v_result;
  end if;
  v_event:=(v_result->>'event_id')::uuid;
  if (select milhar from public.orbit_draw_prizes where event_id=v_event and position=1 order by version desc limit 1)<>'0025' then
    raise exception 'The latest source observation must supersede the earlier value without deleting it';
  end if;
  insert into public.orbit_raw_captures(source_id,requested_url,http_status,content_type,content_sha256,byte_length,capture_status,parser_version)
  values(source_b,'https://test.invalid/conflict',200,'text/html',repeat('9',64),1,'FETCHED','test') returning id into raw_b_conflict;
  insert into public.orbit_source_observations(raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version,observed_at)
  values(raw_b_conflict,source_b,'PTI_REGULAR','2026-01-04','12:00',2,'0006',2,'test',now()+interval '1 second');
  begin perform public.orbit_confirm_event(v_event,'Não pode confirmar com observação posterior à reconciliação');
  exception when others then v_rejected:=true; end;
  if not v_rejected then raise exception 'Stale consensus must not be confirmed after a new observation'; end if;
  v_result:=public.orbit_reconcile_event('2026-01-04','12:00','PTI_REGULAR');
  if v_result->>'status'<>'CONFLICT' then raise exception 'Conflicting latest observations must remain quarantined: %',v_result; end if;
  v_rejected:=false;
  begin perform public.orbit_confirm_event(v_event,'Não pode confirmar evento em conflito');
  exception when others then v_rejected:=true; end;
  if not v_rejected then raise exception 'A conflicted event must not be confirmed'; end if;
end $$;

-- Automated reconciliation must never rewrite a previously confirmed event.
do $$
declare source_a uuid; raw_id uuid; v_event uuid; v_before char(4); v_after char(4); v_result jsonb;
begin
  select id into source_a from public.orbit_sources where code='OJOGODOBICHO';
  select id into v_event from public.orbit_draw_events where universe='PTI_REGULAR' and draw_date='2026-01-01' and draw_slot='12:00';
  select milhar into v_before from public.orbit_draw_prizes where event_id=v_event and position=1 order by version desc limit 1;
  insert into public.orbit_raw_captures(source_id,requested_url,http_status,content_type,content_sha256,byte_length,capture_status,parser_version)
  values(source_a,'https://test.invalid/late-after-confirmation',200,'text/html',repeat('0',64),1,'FETCHED','test') returning id into raw_id;
  insert into public.orbit_source_observations(raw_capture_id,source_id,universe,draw_date,draw_slot,position,milhar,animal_group,parser_version,observed_at)
  values(raw_id,source_a,'PTI_REGULAR','2026-01-01','12:00',1,'0024',6,'test',now()+interval '2 seconds');
  v_result:=public.orbit_reconcile_event('2026-01-01','12:00','PTI_REGULAR');
  if v_result->>'status'<>'OFFICIAL_CONFIRMED' or v_result->>'blocked_after_confirmation'<>'true' then
    raise exception 'Automated reconciliation must preserve official event: %',v_result;
  end if;
  select milhar into v_after from public.orbit_draw_prizes where event_id=v_event and position=1 order by version desc limit 1;
  if v_after is distinct from v_before then raise exception 'Automated reconciliation changed a confirmed prize'; end if;
  if (select status from public.orbit_draw_events where id=v_event)<>'OFFICIAL_CONFIRMED' then
    raise exception 'Automated reconciliation changed official event status';
  end if;
end $$;

-- NULL in either TODOS array position must be rejected with the exact contract error.
insert into public.orbit_engine_runs
(id,engine_id,engine_version,mode,universe,target,slot,date_from,date_to,cutoff_at,dataset_sha256,parameters,result_summary)
values
('77777777-7777-4777-8777-777777777777','null_second_group_test_v1','test_v1','LIVE','PTI_REGULAR','TODOS','12:00','2026-01-02','2026-01-02','2026-01-02 13:59:00+00',repeat('7',64),'{}','{}'),
('88888888-8888-4888-8888-888888888888','null_first_group_test_v1','test_v1','LIVE','PTI_REGULAR','TODOS','12:00','2026-01-03','2026-01-03','2026-01-03 13:59:00+00',repeat('8',64),'{}','{}');

do $null_test$
declare rejected boolean:=false;
begin
 begin
  insert into public.orbit_forecasts
  (id,engine_run_id,universe,engine_id,engine_version,target,target_date,target_slot,registered_at,cutoff_at,dataset_sha256,selected_groups,selected_group,baseline_name,rationale,calendar_status,probability_status,score_semantics)
  values
  ('77777777-7777-4777-8777-777777777778','77777777-7777-4777-8777-777777777777','PTI_REGULAR','null_second_group_test_v1','test_v1','TODOS','2026-01-02','12:00','2026-01-02 13:58:00+00','2026-01-02 13:59:00+00',repeat('7',64),array[7,NULL]::smallint[],7,'test','{}','VALIDATED','NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE');
 exception when others then
  rejected := sqlerrm='TODOS selected_groups must contain two distinct groups in 1..25, with selected_group first';
 end;
 if not rejected then raise exception 'TODOS must reject a null second selected group'; end if;
end $null_test$;

do $null_test$
declare rejected boolean:=false;
begin
 begin
  insert into public.orbit_forecasts
  (id,engine_run_id,universe,engine_id,engine_version,target,target_date,target_slot,registered_at,cutoff_at,dataset_sha256,selected_groups,selected_group,baseline_name,rationale,calendar_status,probability_status,score_semantics)
  values
  ('88888888-8888-4888-8888-888888888889','88888888-8888-4888-8888-888888888888','PTI_REGULAR','null_first_group_test_v1','test_v1','TODOS','2026-01-03','12:00','2026-01-03 13:58:00+00','2026-01-03 13:59:00+00',repeat('8',64),array[NULL,7]::smallint[],7,'test','{}','VALIDATED','NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE');
 exception when others then
  rejected := sqlerrm='TODOS selected_groups must contain two distinct groups in 1..25, with selected_group first';
 end;
 if not rejected then raise exception 'TODOS must reject a null first selected group'; end if;
end $null_test$;

-- Positional G1-G5 forecasts must reject a NULL pick as well.
insert into public.orbit_engine_runs
(id,engine_id,engine_version,mode,universe,target,slot,date_from,date_to,cutoff_at,dataset_sha256,parameters,result_summary)
values
('99999999-9999-4999-8999-999999999998','null_positional_group_test_v1','test_v1','LIVE','PTI_REGULAR','G4','12:00','2026-01-04','2026-01-04','2026-01-04 13:59:00+00',repeat('9',64),'{}','{}');

do $null_test$
declare rejected boolean:=false;
begin
 begin
  insert into public.orbit_forecasts
  (id,engine_run_id,universe,engine_id,engine_version,target,target_date,target_slot,registered_at,cutoff_at,dataset_sha256,selected_groups,selected_group,baseline_name,rationale,calendar_status,probability_status,score_semantics)
  values
  ('99999999-9999-4999-8999-999999999997','99999999-9999-4999-8999-999999999998','PTI_REGULAR','null_positional_group_test_v1','test_v1','G4','2026-01-04','12:00','2026-01-04 13:58:00+00','2026-01-04 13:59:00+00',repeat('9',64),array[NULL]::smallint[],7,'test','{}','VALIDATED','NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE');
 exception when others then
  rejected := sqlerrm='selected_groups must contain exactly selected_group in 1..25';
 end;
 if not rejected then raise exception 'G1-G5 must reject a null selected group'; end if;
end $null_test$;


-- The second TODOS group must reject values outside the supported 1..25 range.
insert into public.orbit_engine_runs
(id,engine_id,engine_version,mode,universe,target,slot,date_from,date_to,cutoff_at,dataset_sha256,parameters,result_summary)
values
('abababab-abab-4bab-8bab-abababababab','todos_second_group_26_test_v1','test_v1','LIVE','PTI_REGULAR','TODOS','12:00','2026-01-05','2026-01-05','2026-01-05 13:59:00+00',repeat('a',64),'{}','{}'),
('bcbcbcbc-bcbc-4cbc-8cbc-bcbcbcbcbcbc','todos_second_group_0_test_v1','test_v1','LIVE','PTI_REGULAR','TODOS','12:00','2026-01-06','2026-01-06','2026-01-06 13:59:00+00',repeat('b',64),'{}','{}');

do $range_test$
declare rejected boolean:=false;
begin
 begin
  insert into public.orbit_forecasts
  (id,engine_run_id,universe,engine_id,engine_version,target,target_date,target_slot,registered_at,cutoff_at,dataset_sha256,selected_groups,selected_group,baseline_name,rationale,calendar_status,probability_status,score_semantics)
  values
  ('abababab-abab-4bab-8bab-abababababac','abababab-abab-4bab-8bab-abababababab','PTI_REGULAR','todos_second_group_26_test_v1','test_v1','TODOS','2026-01-05','12:00','2026-01-05 13:58:00+00','2026-01-05 13:59:00+00',repeat('a',64),array[7,26]::smallint[],7,'test','{}','VALIDATED','NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE');
 exception when others then
  rejected := sqlerrm='TODOS selected_groups must contain two distinct groups in 1..25, with selected_group first';
 end;
 if not rejected then raise exception 'TODOS must reject a second group above 25'; end if;
end $range_test$;

do $range_test$
declare rejected boolean:=false;
begin
 begin
  insert into public.orbit_forecasts
  (id,engine_run_id,universe,engine_id,engine_version,target,target_date,target_slot,registered_at,cutoff_at,dataset_sha256,selected_groups,selected_group,baseline_name,rationale,calendar_status,probability_status,score_semantics)
  values
  ('bcbcbcbc-bcbc-4cbc-8cbc-bcbcbcbcbcb0','bcbcbcbc-bcbc-4cbc-8cbc-bcbcbcbcbcbc','PTI_REGULAR','todos_second_group_0_test_v1','test_v1','TODOS','2026-01-06','12:00','2026-01-06 13:58:00+00','2026-01-06 13:59:00+00',repeat('b',64),array[7,0]::smallint[],7,'test','{}','VALIDATED','NORMALIZED_NOT_CALIBRATED','PROBABILITY_ESTIMATE');
 exception when others then
  rejected := sqlerrm='TODOS selected_groups must contain two distinct groups in 1..25, with selected_group first';
 end;
 if not rejected then raise exception 'TODOS must reject a second group below 1'; end if;
end $range_test$;

rollback;
