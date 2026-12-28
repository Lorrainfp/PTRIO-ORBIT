-- Engine execution is successful only after all 25 score rows are verified.
alter table public.orbit_engine_runs
  alter column execution_status set default 'STARTED';

alter table public.orbit_engine_runs
  add constraint orbit_engine_runs_execution_status_check
  check (execution_status in ('STARTED','SUCCESS','PARTIAL','FAILED')) not valid;

alter table public.orbit_engine_runs
  validate constraint orbit_engine_runs_execution_status_check;
