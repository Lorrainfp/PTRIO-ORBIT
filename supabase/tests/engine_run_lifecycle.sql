begin;

insert into public.orbit_engine_runs
(id,engine_id,engine_version,mode,universe,target,slot,date_from,date_to,cutoff_at,dataset_sha256,parameters,result_summary,execution_status,diagnostic)
values
('abababab-abab-4bab-8bab-abababababab','lifecycle_test_engine','lifecycle_test_v1','LIVE','PTI_REGULAR','G1','12:00',
 '2026-01-01','2026-01-01','2026-01-01 13:59:00+00',repeat('a',64),'{}','{}','STARTED','{}');

-- This is the exact state transition used by run-engines after reading back 25 scores.
update public.orbit_engine_runs
set execution_status='SUCCESS',
    diagnostic='{"scores_persisted":25,"verified_by":"engine_run_lifecycle_test"}'::jsonb
where id='abababab-abab-4bab-8bab-abababababab';

do $$
declare
  v_status text;
  v_version text;
  v_diagnostic jsonb;
begin
  select execution_status,engine_version,diagnostic
    into v_status,v_version,v_diagnostic
  from public.orbit_engine_runs
  where id='abababab-abab-4bab-8bab-abababababab';

  if v_status<>'SUCCESS' then
    raise exception 'STARTED -> SUCCESS must be accepted';
  end if;
  if v_diagnostic->>'scores_persisted'<>'25' then
    raise exception 'Lifecycle diagnostic must persist';
  end if;

  begin
    update public.orbit_engine_runs
       set engine_version='tampered'
     where id='abababab-abab-4bab-8bab-abababababab';
    raise exception 'TEST_EXPECTED_METADATA_REJECTION_NOT_RAISED';
  exception when others then
    if sqlerrm='TEST_EXPECTED_METADATA_REJECTION_NOT_RAISED' then raise; end if;
  end;

  begin
    update public.orbit_engine_runs
       set execution_status='FAILED'
     where id='abababab-abab-4bab-8bab-abababababab';
    raise exception 'TEST_EXPECTED_TERMINAL_REJECTION_NOT_RAISED';
  exception when others then
    if sqlerrm='TEST_EXPECTED_TERMINAL_REJECTION_NOT_RAISED' then raise; end if;
  end;

  begin
    delete from public.orbit_engine_runs
     where id='abababab-abab-4bab-8bab-abababababab';
    raise exception 'TEST_EXPECTED_DELETE_REJECTION_NOT_RAISED';
  exception when others then
    if sqlerrm='TEST_EXPECTED_DELETE_REJECTION_NOT_RAISED' then raise; end if;
  end;

  select execution_status,engine_version
    into v_status,v_version
  from public.orbit_engine_runs
  where id='abababab-abab-4bab-8bab-abababababab';

  if v_status<>'SUCCESS' or v_version<>'lifecycle_test_v1' then
    raise exception 'Rejected mutations must leave the engine run unchanged';
  end if;
end;
$$;

-- The error path used by run-engines must also be able to close a STARTED run.
insert into public.orbit_engine_runs
(id,engine_id,engine_version,mode,universe,target,slot,date_from,date_to,cutoff_at,dataset_sha256,parameters,result_summary,execution_status,diagnostic)
values
('cdcdcdcd-cdcd-4dcd-8dcd-cdcdcdcdcdcd','lifecycle_test_engine_failed','lifecycle_test_v1','LIVE','PTI_REGULAR','G1','12:00',
 '2026-01-01','2026-01-01','2026-01-01 13:59:00+00',repeat('b',64),'{}','{}','STARTED','{}');

update public.orbit_engine_runs
set execution_status='FAILED',
    diagnostic='{"error":"simulated failure"}'::jsonb
where id='cdcdcdcd-cdcd-4dcd-8dcd-cdcdcdcdcdcd';

do $$
begin
  if (select execution_status from public.orbit_engine_runs
      where id='cdcdcdcd-cdcd-4dcd-8dcd-cdcdcdcdcdcd')<>'FAILED' then
    raise exception 'STARTED -> FAILED must be accepted';
  end if;
end;
$$;

rollback;
