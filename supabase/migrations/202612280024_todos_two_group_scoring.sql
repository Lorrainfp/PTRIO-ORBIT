-- Enforce the two-pick TODOS contract and score partial/full outcomes.
create or replace function public.orbit_validate_new_forecast_pick()
returns trigger language plpgsql as $$
begin
  if new.selected_group is not null then
    if new.target='TODOS' then
      if coalesce(cardinality(new.selected_groups),0) <> 2
         or new.selected_groups[1] is null
         or new.selected_groups[2] is null
         or new.selected_groups[1] is distinct from new.selected_group
         or new.selected_groups[2] is not distinct from new.selected_groups[1] then
        raise exception 'TODOS selected_groups must contain two distinct groups, with selected_group first';
      end if;
    elsif coalesce(cardinality(new.selected_groups),0) <> 1
       or new.selected_groups[1] is distinct from new.selected_group then
      raise exception 'selected_groups must contain exactly selected_group';
    end if;
  end if;
  return new;
end;
$$;

create or replace function public.orbit_score_event_forecasts()
returns trigger language plpgsql security definer set search_path=public as $$
declare
  f record;
  observed smallint[];
  observed_group smallint;
  selected_groups smallint[];
  hit_count integer;
  is_hit boolean;
  event_cutoff timestamptz;
  scoring_status text;
  scoring_metrics jsonb;
  scored_count integer:=0;
  affected_count integer:=0;
  attempted_count integer:=0;
  stage_started_at timestamptz:=clock_timestamp();
begin
  if new.status<>'OFFICIAL_CONFIRMED' then return new; end if;
  if tg_op='UPDATE' and old.status='OFFICIAL_CONFIRMED' then return new; end if;
  select array_agg(p.animal_group order by p.position) into observed
  from (select distinct on(position) position,animal_group from public.orbit_draw_prizes where event_id=new.id order by position,version desc) p;
  if coalesce(cardinality(observed),0)<>5 then
    insert into public.orbit_stage_runs(component,stage,universe,status,started_at,finished_at,duration_ms,records_in,records_out,records_rejected,error_code,error_message,details)
    values('SCORING','APPLY_CONFIRMED_OUTCOMES',new.universe,'FAILED',stage_started_at,clock_timestamp(),greatest(0,(extract(epoch from(clock_timestamp()-stage_started_at))*1000)::integer),coalesce(cardinality(observed),0),0,1,'INCOMPLETE_CONFIRMED_EVENT','Evento confirmado sem cinco posições distintas',jsonb_build_object('event_id',new.id,'observed_positions',coalesce(cardinality(observed),0)));
    insert into public.orbit_audit_events(entity_type,entity_id,action,reason,payload) values('draw_event',new.id::text,'FORECAST_SCORING_BLOCKED','Evento confirmado sem cinco posições distintas',jsonb_build_object('observed_positions',coalesce(cardinality(observed),0)));
    return new;
  end if;
  event_cutoff:=((new.draw_date+new.draw_slot) at time zone 'America/Sao_Paulo');
  for f in
    select fc.id,fc.target,fc.selected_group,fc.selected_groups,fc.cutoff_at
    from public.orbit_forecasts fc join public.orbit_engine_runs er on er.id=fc.engine_run_id
    where er.universe=new.universe and fc.target_date=new.draw_date and fc.target_slot=new.draw_slot
      and fc.selected_group is not null and fc.status='PREREGISTERED'
      and fc.cutoff_at<event_cutoff and fc.registered_at<event_cutoff
  loop
    observed_group:=null;
    if f.target='TODOS' then
      selected_groups:=f.selected_groups;
      select count(*) into hit_count from unnest(selected_groups) as picked(group_id) where picked.group_id=any(observed);
      is_hit:=hit_count=2;
      scoring_status:=case when hit_count=2 then 'HIT' when hit_count=1 then 'PARTIAL' else 'MISS' end;
    else
      selected_groups:=array[f.selected_group]::smallint[];
      observed_group:=observed[substring(f.target from 2)::integer];
      hit_count:=case when f.selected_group=observed_group then 1 else 0 end;
      is_hit:=hit_count=1;
      scoring_status:=case when is_hit then 'HIT' else 'MISS' end;
    end if;
    scoring_metrics:=jsonb_build_object('status',scoring_status,'hit',is_hit,'hit_count',hit_count,'selected_group',f.selected_group,'selected_groups',selected_groups,'observed_group',observed_group,'observed_groups',observed,'target',f.target,'universe',new.universe,'scoring_unit',case when f.target='TODOS' then 'EVENT_TWO_GROUPS_BOTH_REQUIRED' else 'POSITIONAL_GROUP' end,'event_id',new.id,'event_confirmed_at',new.confirmed_at,'forecast_cutoff_at',f.cutoff_at,'scored_at',now());
    attempted_count:=attempted_count+1;
    insert into public.orbit_outcome_links(forecast_id,event_id,metrics) values(f.id,new.id,scoring_metrics) on conflict(forecast_id,event_id) do nothing;
    get diagnostics affected_count=row_count;
    scored_count:=scored_count+affected_count;
  end loop;
  select count(*) into scored_count from public.orbit_outcome_links where event_id=new.id and metrics->>'status' in ('HIT','MISS','PARTIAL');
  insert into public.orbit_stage_runs(component,stage,universe,status,started_at,finished_at,duration_ms,records_in,records_out,details)
  values('SCORING','APPLY_CONFIRMED_OUTCOMES',new.universe,case when scored_count>0 then 'SUCCESS' else 'SKIPPED' end,stage_started_at,clock_timestamp(),greatest(0,(extract(epoch from(clock_timestamp()-stage_started_at))*1000)::integer),attempted_count,scored_count,jsonb_build_object('event_id',new.id,'draw_date',new.draw_date,'draw_slot',new.draw_slot,'attempted',attempted_count,'new_outcome_links',scored_count));
  insert into public.orbit_audit_events(entity_type,entity_id,action,payload) values('draw_event',new.id::text,'FORECASTS_SCORED',jsonb_build_object('universe',new.universe,'draw_date',new.draw_date,'draw_slot',new.draw_slot,'attempted',attempted_count,'new_outcome_links',scored_count));
  return new;
end;
$$;

-- Existing trigger remains attached to the replaced function.
