-- Correct the forecast contract without rewriting historical predictions.
alter table public.orbit_engine_scores
  add column if not exists probability double precision,
  add column if not exists score_type text not null default 'DESCRIPTIVE_SCORE',
  add column if not exists probability_status text not null default 'NOT_A_PROBABILITY';

alter table public.orbit_forecasts
  add column if not exists selected_group smallint,
  add column if not exists probability_status text not null default 'NOT_AVAILABLE',
  add column if not exists score_semantics text not null default 'LEGACY_UNCLASSIFIED';

alter table public.orbit_forecast_scores
  add column if not exists probability double precision;

alter table public.orbit_engine_runs
  add column if not exists attempt_id uuid not null default gen_random_uuid(),
  add column if not exists execution_status text not null default 'SUCCESS',
  add column if not exists diagnostic jsonb not null default '{}'::jsonb;

alter table public.orbit_forecasts
  add constraint orbit_forecast_selected_group_range
  check (selected_group is null or selected_group between 1 and 25);

alter table public.orbit_engine_scores
  add constraint orbit_engine_probability_range
  check (probability is null or (probability >= 0 and probability <= 1));

alter table public.orbit_forecast_scores
  add constraint orbit_forecast_probability_range
  check (probability is null or (probability >= 0 and probability <= 1));

create index if not exists orbit_engine_runs_universe_target_slot_created
  on public.orbit_engine_runs(universe,target,slot,created_at desc);

create index if not exists orbit_forecasts_target_date_slot
  on public.orbit_forecasts(target_date,target_slot,status);

-- Rebuild read views for both isolated universes and expose the actual single pick
-- plus the probability provenance. Legacy rows keep selected_group NULL.
drop view if exists public.orbit_forecast_score_dashboard;
drop view if exists public.orbit_forecast_dashboard;
drop view if exists public.orbit_engine_score_dashboard;
drop view if exists public.orbit_engine_dashboard;

create view public.orbit_engine_dashboard as
select r.id,r.engine_id,r.engine_version,r.mode,r.universe,r.target,r.slot,
       r.date_from,r.date_to,r.cutoff_at,r.dataset_sha256,r.result_summary,
       r.execution_status,r.diagnostic,r.created_at
from public.orbit_engine_runs r;
grant select on public.orbit_engine_dashboard to anon,authenticated;

create view public.orbit_engine_score_dashboard as
select r.id as engine_run_id,r.engine_id,r.engine_version,r.universe,r.target,r.slot,r.created_at,
       s.animal_group,s.score,s.probability,s.score_type,s.probability_status,s.rank,s.details
from public.orbit_engine_runs r
join public.orbit_engine_scores s on s.engine_run_id=r.id;
grant select on public.orbit_engine_score_dashboard to anon,authenticated;

create view public.orbit_forecast_dashboard as
select f.id,f.engine_id,f.engine_version,er.universe,f.target,f.target_date,f.target_slot,
       f.registered_at,f.cutoff_at,f.dataset_sha256,f.selected_groups,f.selected_group,
       f.probability_status,f.score_semantics,f.baseline_name,f.rationale,f.status,
       f.calendar_status,ol.metrics as evaluation_metrics,ol.scored_at,ev.status as event_status
from public.orbit_forecasts f
join public.orbit_engine_runs er on er.id=f.engine_run_id
left join public.orbit_outcome_links ol on ol.forecast_id=f.id
left join public.orbit_draw_events ev on ev.id=ol.event_id;
grant select on public.orbit_forecast_dashboard to anon,authenticated;

create view public.orbit_forecast_score_dashboard as
select f.id as forecast_id,f.engine_id,f.engine_version,er.universe,f.target,
       f.target_date,f.target_slot,s.animal_group,s.score,s.probability,s.rank
from public.orbit_forecasts f
join public.orbit_engine_runs er on er.id=f.engine_run_id
join public.orbit_forecast_scores s on s.forecast_id=f.id;
grant select on public.orbit_forecast_score_dashboard to anon,authenticated;

-- Legacy historical forecasts may contain two selections. Do not rewrite them.
-- New forecasts are required to persist exactly one selected_group.
create or replace function public.orbit_validate_new_forecast_pick()
returns trigger language plpgsql as $$
begin
  if new.selected_group is not null then
    if new.target='TODOS' then
      if coalesce(cardinality(new.selected_groups),0) <> 2
         or new.selected_groups[1] <> new.selected_group
         or new.selected_groups[2] = new.selected_groups[1] then
        raise exception 'TODOS selected_groups must contain two distinct groups, with selected_group first';
      end if;
    elsif coalesce(cardinality(new.selected_groups),0) <> 1
       or new.selected_groups[1] <> new.selected_group then
      raise exception 'selected_groups must contain exactly selected_group';
    end if;
  end if;
  return new;
end;
$$;
drop trigger if exists orbit_forecast_single_pick_guard on public.orbit_forecasts;
create trigger orbit_forecast_single_pick_guard
before insert or update on public.orbit_forecasts
for each row execute function public.orbit_validate_new_forecast_pick();
