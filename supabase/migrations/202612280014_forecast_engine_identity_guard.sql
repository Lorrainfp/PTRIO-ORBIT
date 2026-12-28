-- Enforce that a forecast cannot claim a universe or engine different from its source run.
create or replace function public.orbit_validate_forecast_engine_identity()
returns trigger
language plpgsql
set search_path=public
as $$
declare
  run_universe text;
  run_engine_id text;
  run_engine_version text;
begin
  select universe,engine_id,engine_version
    into run_universe,run_engine_id,run_engine_version
  from public.orbit_engine_runs
  where id=new.engine_run_id;

  if not found then
    raise exception 'Forecast engine run does not exist' using errcode='23503';
  end if;

  if new.universe is distinct from run_universe
     or new.engine_id is distinct from run_engine_id
     or new.engine_version is distinct from run_engine_version then
    raise exception 'Forecast identity must match its engine run universe, engine and version'
      using errcode='23514';
  end if;

  return new;
end;
$$;

drop trigger if exists orbit_forecast_engine_identity_guard on public.orbit_forecasts;
create trigger orbit_forecast_engine_identity_guard
before insert or update of engine_run_id,universe,engine_id,engine_version
on public.orbit_forecasts
for each row
execute function public.orbit_validate_forecast_engine_identity();
