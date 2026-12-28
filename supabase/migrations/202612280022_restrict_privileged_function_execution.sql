-- Restrict privileged SECURITY DEFINER routines to the backend service role.
-- Remove inherited direct table/sequence grants from client roles.
-- The browser reads only the explicitly granted, curated dashboard views.
revoke all on table
  public.orbit_sources,
  public.orbit_raw_captures,
  public.orbit_source_observations,
  public.orbit_draw_events,
  public.orbit_draw_prizes,
  public.orbit_quarantine,
  public.orbit_collector_runs,
  public.orbit_calendar_rules,
  public.orbit_synthetic_references,
  public.orbit_engine_runs,
  public.orbit_engine_scores,
  public.orbit_forecasts,
  public.orbit_forecast_scores,
  public.orbit_outcome_links,
  public.orbit_daily_snapshots,
  public.orbit_audit_events,
  public.orbit_legacy_archive,
  public.orbit_backfill_months,
  public.orbit_stage_runs
from anon, authenticated;
revoke all on all sequences in schema public from anon, authenticated;

-- PostgreSQL grants EXECUTE to PUBLIC by default; an explicit service_role grant
-- does not remove that default privilege.
revoke all on function public.orbit_reconcile_month(date,date,text) from public,anon,authenticated;
revoke all on function public.orbit_reconcile_event(date,time,text) from public,anon,authenticated;
revoke all on function public.orbit_confirm_event(uuid,text) from public,anon,authenticated;
revoke all on function public.orbit_confirm_range(date,date,text,text) from public,anon,authenticated;
revoke all on function public.orbit_score_forecasts_for_event(uuid) from public,anon,authenticated;
revoke all on function public.orbit_validate_calendar_rule(uuid,text) from public,anon,authenticated;
revoke all on function public.orbit_create_calendar_proposals() from public,anon,authenticated;
revoke all on function public.orbit_bootstrap_cron(text,text) from public,anon,authenticated;
revoke all on function public.orbit_cleanup_stale_runs() from public,anon,authenticated;
revoke all on function public.orbit_score_event_forecasts() from public,anon,authenticated;

grant execute on function public.orbit_reconcile_month(date,date,text) to service_role;
grant execute on function public.orbit_reconcile_event(date,time,text) to service_role;
grant execute on function public.orbit_confirm_event(uuid,text) to service_role;
grant execute on function public.orbit_confirm_range(date,date,text,text) to service_role;
grant execute on function public.orbit_score_forecasts_for_event(uuid) to service_role;
grant execute on function public.orbit_validate_calendar_rule(uuid,text) to service_role;
grant execute on function public.orbit_create_calendar_proposals() to service_role;
grant execute on function public.orbit_bootstrap_cron(text,text) to service_role;
grant execute on function public.orbit_cleanup_stale_runs() to service_role;

-- Put trusted built-ins ahead of application/extension schemas in privileged routines.
alter function public.orbit_reconcile_month(date,date,text) set search_path=pg_catalog,public;
alter function public.orbit_reconcile_event(date,time,text) set search_path=pg_catalog,public;
alter function public.orbit_confirm_event(uuid,text) set search_path=pg_catalog,public;
alter function public.orbit_confirm_range(date,date,text,text) set search_path=pg_catalog,public;
alter function public.orbit_score_forecasts_for_event(uuid) set search_path=pg_catalog,public;
alter function public.orbit_validate_calendar_rule(uuid,text) set search_path=pg_catalog,public;
alter function public.orbit_create_calendar_proposals() set search_path=pg_catalog,public;
alter function public.orbit_bootstrap_cron(text,text) set search_path=pg_catalog,public,vault,cron,net;
alter function public.orbit_cleanup_stale_runs() set search_path=pg_catalog,public,cron;
alter function public.orbit_score_event_forecasts() set search_path=pg_catalog,public;
