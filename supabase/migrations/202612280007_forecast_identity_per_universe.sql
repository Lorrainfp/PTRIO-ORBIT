-- Forecast identities must include the engine run (and therefore its universe/snapshot).
-- This prevents PT-RIO and Federal forecasts for the same slot from colliding.
drop index if exists public.orbit_forecast_prereg_identity;
create unique index orbit_forecast_prereg_identity
  on public.orbit_forecasts(engine_run_id,target_date,target_slot,target,calendar_status);
