-- Verify SECURITY DEFINER entry points are not executable by client roles.
begin;
do $$
declare
  f regprocedure;
  view_name text;
  protected regprocedure[] := array[
    'public.orbit_reconcile_month(date,date,text)'::regprocedure,
    'public.orbit_reconcile_event(date,time,text)'::regprocedure,
    'public.orbit_confirm_event(uuid,text)'::regprocedure,
    'public.orbit_confirm_range(date,date,text,text)'::regprocedure,
    'public.orbit_score_forecasts_for_event(uuid)'::regprocedure,
    'public.orbit_validate_calendar_rule(uuid,text)'::regprocedure,
    'public.orbit_create_calendar_proposals()'::regprocedure,
    'public.orbit_bootstrap_cron(text,text)'::regprocedure,
    'public.orbit_cleanup_stale_runs()'::regprocedure
  ];
begin
  foreach f in array protected loop
    if has_function_privilege('anon',f,'EXECUTE') then
      raise exception 'anon can execute privileged function %',f;
    end if;
    if has_function_privilege('authenticated',f,'EXECUTE') then
      raise exception 'authenticated can execute privileged function %',f;
    end if;
    if not has_function_privilege('service_role',f,'EXECUTE') then
      raise exception 'service_role cannot execute required function %',f;
    end if;
  end loop;

  if has_function_privilege('anon','public.orbit_score_event_forecasts()'::regprocedure,'EXECUTE')
     or has_function_privilege('authenticated','public.orbit_score_event_forecasts()'::regprocedure,'EXECUTE') then
    raise exception 'Client roles can execute the scoring trigger function';
  end if;

  if exists (
    select 1
    from unnest(array[
      'orbit_sources','orbit_raw_captures','orbit_source_observations',
      'orbit_draw_events','orbit_draw_prizes','orbit_quarantine',
      'orbit_collector_runs','orbit_calendar_rules','orbit_synthetic_references',
      'orbit_engine_runs','orbit_engine_scores','orbit_forecasts',
      'orbit_forecast_scores','orbit_outcome_links','orbit_daily_snapshots',
      'orbit_audit_events','orbit_legacy_archive','orbit_backfill_months',
      'orbit_stage_runs'
    ]) as private_table(name)
    where has_table_privilege('anon','public.'||name,'SELECT')
       or has_table_privilege('authenticated','public.'||name,'SELECT')
  ) then
    raise exception 'Client roles have direct read access to private tables';
  end if;

  if exists (
    select 1
    from unnest(array[
      'orbit_sources','orbit_raw_captures','orbit_source_observations',
      'orbit_draw_events','orbit_draw_prizes','orbit_quarantine',
      'orbit_collector_runs','orbit_calendar_rules','orbit_synthetic_references',
      'orbit_engine_runs','orbit_engine_scores','orbit_forecasts',
      'orbit_forecast_scores','orbit_outcome_links','orbit_daily_snapshots',
      'orbit_audit_events','orbit_legacy_archive','orbit_backfill_months',
      'orbit_stage_runs'
    ]) as private_table(name)
    where not coalesce((
      select relrowsecurity from pg_class
      where oid=('public.'||name)::regclass
    ),false)
  ) then
    raise exception 'RLS is not enabled on every private table';
  end if;

  foreach view_name in array array[
    'public.orbit_dashboard_events',
    'public.orbit_service_health_complete',
    'public.orbit_historical_coverage',
    'public.orbit_observed_calendar',
    'public.orbit_backfill_coverage',
    'public.orbit_engine_dashboard',
    'public.orbit_engine_score_dashboard',
    'public.orbit_forecast_dashboard',
    'public.orbit_forecast_score_dashboard',
    'public.orbit_forecast_performance_by_engine',
    'public.orbit_forecast_performance_system',
    'public.orbit_forecast_performance_by_engine_slot',
    'public.orbit_forecast_performance_system_slot',
    'public.orbit_stage_health'
  ] loop
    if not has_table_privilege('anon',view_name,'SELECT') then
      raise exception 'anon cannot read curated UI view %',view_name;
    end if;
  end loop;


  if not (select relrowsecurity from pg_class where oid='public.orbit_draw_events'::regclass) then
    raise exception 'RLS is not enabled on orbit_draw_events';
  end if;
  if not (select relrowsecurity from pg_class where oid='public.orbit_outcome_links'::regclass) then
    raise exception 'RLS is not enabled on orbit_outcome_links';
  end if;
end;
$$;
rollback;
