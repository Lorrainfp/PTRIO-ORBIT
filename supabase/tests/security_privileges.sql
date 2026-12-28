-- Verify SECURITY DEFINER entry points are not executable by client roles.
begin;
do $$
declare
  f regprocedure;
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

  if has_table_privilege('anon','public.orbit_draw_events','SELECT')
     or has_table_privilege('anon','public.orbit_source_observations','SELECT')
     or has_table_privilege('anon','public.orbit_outcome_links','SELECT')
     or has_table_privilege('authenticated','public.orbit_draw_events','SELECT')
     or has_table_privilege('authenticated','public.orbit_source_observations','SELECT')
     or has_table_privilege('authenticated','public.orbit_outcome_links','SELECT') then
    raise exception 'Client roles have direct read access to private evidence or scoring tables';
  end if;

  if not has_table_privilege('anon','public.orbit_dashboard_events','SELECT') then
    raise exception 'anon cannot read the curated dashboard view';
  end if;

  if not (select relrowsecurity from pg_class where oid='public.orbit_draw_events'::regclass) then
    raise exception 'RLS is not enabled on orbit_draw_events';
  end if;
  if not (select relrowsecurity from pg_class where oid='public.orbit_outcome_links'::regclass) then
    raise exception 'RLS is not enabled on orbit_outcome_links';
  end if;
end;
$$;
rollback;
