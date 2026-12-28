-- Make universe part of forecast identity and enforce one preregistration per engine version/target/slot.
alter table public.orbit_forecasts
  add column if not exists universe text;

update public.orbit_forecasts f
set universe=er.universe
from public.orbit_engine_runs er
where er.id=f.engine_run_id and f.universe is null;

alter table public.orbit_forecasts
  alter column universe set not null;

alter table public.orbit_forecasts
  add constraint orbit_forecasts_universe_check
  check(universe in ('PTI_REGULAR','FEDERAL_OFICIAL','DESCONHECIDA'));

drop index if exists public.orbit_forecast_prereg_identity;
create unique index orbit_forecast_prereg_identity
  on public.orbit_forecasts(universe,engine_id,engine_version,target_date,target_slot,target,calendar_status);

create index if not exists orbit_forecasts_universe_date_slot
  on public.orbit_forecasts(universe,target_date,target_slot,target);
