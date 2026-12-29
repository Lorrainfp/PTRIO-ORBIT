-- Assert the complete Edge Function -> forecast -> confirmed event -> scoring -> telemetry flow.
begin;
do $$
declare
  d date := (timezone('America/Sao_Paulo', now()))::date + 1;
  n integer;
  bad integer;
begin
  select count(*) into n
  from public.orbit_engine_runs
  where universe='PTI_REGULAR' and engine_version='orbit_engines_v5';
  if n<>96 then
    raise exception 'Expected 96 engine runs (8 engines x 6 targets x 2 scopes), got %',n;
  end if;

  select count(*) into bad
  from public.orbit_engine_runs
  where universe='PTI_REGULAR' and engine_version='orbit_engines_v5'
    and execution_status<>'SUCCESS';
  if bad<>0 then raise exception '% engine runs did not reach SUCCESS',bad; end if;

  select count(*) into bad
  from (
    select r.id,count(s.animal_group) as score_count
    from public.orbit_engine_runs r
    left join public.orbit_engine_scores s on s.engine_run_id=r.id
    where r.universe='PTI_REGULAR' and r.engine_version='orbit_engines_v5'
    group by r.id
    having count(s.animal_group)<>25
  ) incomplete;
  if bad<>0 then raise exception '% engine runs do not have exactly 25 persisted scores',bad; end if;

  select count(*) into n
  from public.orbit_forecasts
  where universe='PTI_REGULAR' and engine_version='orbit_engines_v5'
    and target_date=d and target_slot='00:01' and calendar_status='VALIDATED';
  if n<>48 then raise exception 'Expected 48 preregistered forecasts, got %',n; end if;

  select count(*) into bad
  from public.orbit_forecasts
  where universe='PTI_REGULAR' and engine_version='orbit_engines_v5'
    and target_date=d and target_slot='00:01'
    and (
      selected_group is null
      or (target='TODOS' and (
        cardinality(selected_groups)<>2
        or selected_groups[1] is distinct from selected_group
        or selected_groups[2] is null
        or selected_groups[2] is not distinct from selected_groups[1]
      ))
      or (target<>'TODOS' and (
        cardinality(selected_groups)<>1
        or selected_groups[1] is distinct from selected_group
      ))
    );
  if bad<>0 then raise exception '% forecasts violate the target-specific pick contract',bad; end if;

  select count(*) into bad
  from (
    select f.id,count(s.animal_group) as score_count
    from public.orbit_forecasts f
    left join public.orbit_forecast_scores s on s.forecast_id=f.id
    where f.universe='PTI_REGULAR' and f.engine_version='orbit_engines_v5'
      and f.target_date=d and f.target_slot='00:01'
    group by f.id
    having count(s.animal_group)<>25
  ) incomplete;
  if bad<>0 then raise exception '% forecasts do not have 25 ranked scores',bad; end if;
end;
$$;

do $$
declare
  d date := (timezone('America/Sao_Paulo', now()))::date + 1;
  ev uuid;
  p integer;
  groups_future smallint[] := array[7,12,3,19,25]::smallint[];
  g smallint;
  n integer;
  bad integer;
begin
  insert into public.orbit_draw_events(universe,draw_date,draw_slot,status)
  values('PTI_REGULAR',d,'00:01','PENDING_RECONCILIATION')
  returning id into ev;

  for p in 1..5 loop
    g:=groups_future[p];
    insert into public.orbit_draw_prizes(event_id,position,version,milhar,animal_group,evidence_source_count,evidence_sources)
    values(ev,p,1,lpad((((g-1)*4)+1)::text,4,'0'),g,2,array['CI_SOURCE_A','CI_SOURCE_B']);
  end loop;

  update public.orbit_draw_events
     set status='OFFICIAL_CONFIRMED',confirmed_at=now(),
         confirmation_note='Confirmação de fixture integrado de CI'
   where id=ev;

  select count(*) into n
  from public.orbit_outcome_links
  where event_id=ev and metrics->>'status' in ('HIT','MISS','PARTIAL');
  if n<>48 then raise exception 'Expected 48 persisted HIT/MISS outcome links, got %',n; end if;

  select count(*) into bad
  from public.orbit_forecasts f
  left join public.orbit_outcome_links ol on ol.forecast_id=f.id and ol.event_id=ev
  where f.universe='PTI_REGULAR' and f.engine_version='orbit_engines_v5'
    and f.target_date=d and f.target_slot='00:01'
    and (ol.id is null or ol.metrics->>'status' not in ('HIT','MISS','PARTIAL'));
  if bad<>0 then raise exception '% generated forecasts were not scored',bad; end if;

  select count(*) into bad
  from public.orbit_forecasts f
  join public.orbit_forecast_dashboard v on v.id=f.id
  where f.universe='PTI_REGULAR' and f.engine_version='orbit_engines_v5'
    and f.target_date=d and f.target_slot='00:01'
    and (f.status<>'PREREGISTERED' or v.status<>'SCORED');
  if bad<>0 then raise exception '% forecast rows lost append-only status derivation',bad; end if;

  select count(*) into n
  from public.orbit_stage_runs
  where component='SCORING' and stage='APPLY_CONFIRMED_OUTCOMES'
    and status='SUCCESS' and records_in=48 and records_out=48
    and details->>'event_id'=ev::text;
  if n<>1 then raise exception 'Expected one scoring telemetry record with 48/48 outcomes, got %',n; end if;

  select count(*) into n
  from public.orbit_forecast_performance_by_engine
  where universe='PTI_REGULAR' and engine_version='orbit_engines_v5'
    and evaluable>0;
  if n<>48 then raise exception 'Expected 48 evaluated engine/target combinations, got %',n; end if;
  select coalesce(sum(complete_engine_sets),0) into n
  from public.orbit_forecast_performance_system
  where universe='PTI_REGULAR' and target in ('G1','G2','G3','G4','G5','TODOS');
  if n<>6 then raise exception 'Expected six complete eight-engine target sets, got %',n; end if;

  select coalesce(sum(complete_engine_sets),0) into n
  from public.orbit_forecast_performance_system_slot
  where universe='PTI_REGULAR' and target in ('G1','G2','G3','G4','G5','TODOS')
    and target_slot='00:01';
  if n<>6 then raise exception 'Expected six complete eight-engine slot sets, got %',n; end if;
end;
$$;
commit;
