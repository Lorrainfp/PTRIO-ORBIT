create table if not exists public.orbit_legacy_archive (
 id uuid primary key default gen_random_uuid(),
 dataset_code text not null,
 record_type text not null,
 legacy_key text not null,
 source_file text not null,
 source_sha256 text not null,
 payload jsonb not null,
 imported_at timestamptz not null default now(),
 unique(dataset_code,record_type,legacy_key,source_sha256)
);
alter table public.orbit_legacy_archive enable row level security;
grant select on public.orbit_legacy_archive to authenticated;
grant all on public.orbit_legacy_archive to service_role;
create index if not exists orbit_legacy_archive_lookup on public.orbit_legacy_archive(dataset_code,record_type);
create or replace view public.orbit_historical_coverage as
select universe,
       min(draw_date) as date_from,
       max(draw_date) as date_to,
       count(*) as events_total,
       count(*) filter(where status='OFFICIAL_CONFIRMED') as events_official_confirmed,
       count(*) filter(where status='CONSENSUS_SECONDARY') as events_consensus_secondary,
       count(*) filter(where status='CONFLICT') as events_conflict,
       count(*) filter(where status='PENDING_RECONCILIATION') as events_pending
from public.orbit_draw_events
group by universe;
grant select on public.orbit_historical_coverage to anon,authenticated;

alter table public.orbit_quarantine add column if not exists dedupe_key text;
create unique index if not exists orbit_quarantine_dedupe_key on public.orbit_quarantine(dedupe_key) where dedupe_key is not null;

create index if not exists orbit_source_obs_event_lookup on public.orbit_source_observations(universe,draw_date,draw_slot,position);
create index if not exists orbit_draw_events_status_date on public.orbit_draw_events(universe,status,draw_date,draw_slot);
create index if not exists orbit_draw_prizes_latest on public.orbit_draw_prizes(event_id,position,version desc);
create index if not exists orbit_raw_captures_source_time on public.orbit_raw_captures(source_id,captured_at desc);
drop view if exists public.orbit_service_health;
create view public.orbit_service_health as
select
 (select max(finished_at) from orbit_collector_runs where status in ('SUCCESS','PARTIAL')) as last_collector_success,
 (select max(started_at) from orbit_collector_runs) as last_collector_run,
 (select status from orbit_collector_runs order by started_at desc limit 1) as last_collector_status,
 (select max(created_at) from orbit_engine_runs) as last_engine_run,
 (select max(snapshot_date) from orbit_daily_snapshots) as latest_snapshot_date,
 (select count(*) from orbit_quarantine) as quarantine_count,
 (select count(*) from orbit_draw_events where status='CONFLICT') as conflict_count,
 (select count(*) from orbit_draw_events where status='OFFICIAL_CONFIRMED') as confirmed_events;
grant select on public.orbit_service_health to anon,authenticated;

create or replace function public.orbit_reject_legacy_mutation() returns trigger language plpgsql as $$
begin raise exception 'Arquivo histórico imutável: não edite nem apague evidência importada'; end $$;
do $$
begin
 drop trigger if exists orbit_legacy_archive_immutable on public.orbit_legacy_archive;
 create trigger orbit_legacy_archive_immutable before update or delete on public.orbit_legacy_archive
 for each row execute function public.orbit_reject_legacy_mutation();
 drop trigger if exists orbit_quarantine_immutable on public.orbit_quarantine;
 create trigger orbit_quarantine_immutable before update or delete on public.orbit_quarantine
 for each row execute function public.orbit_reject_legacy_mutation();
end $$;

create table if not exists public.orbit_backfill_months (
 source_id uuid not null references public.orbit_sources(id),
 month_start date not null,
 status text not null check(status in ('RUNNING','COMPLETED','FAILED','ROBOTS_BLOCKED','NO_ARCHIVE')),
 pages_found integer not null default 0,
 pages_parsed integer not null default 0,
 observations_inserted integer not null default 0,
 error_text text,
 started_at timestamptz not null default now(),
 completed_at timestamptz,
 primary key(source_id,month_start)
);
alter table public.orbit_backfill_months enable row level security;
grant all on public.orbit_backfill_months to service_role;
create or replace function public.orbit_reconcile_month(p_from date,p_to date,p_universe text default 'PTI_REGULAR')
returns integer language plpgsql security definer set search_path=public as $$
declare r record; n integer:=0;
begin
 for r in select distinct draw_date,draw_slot from orbit_source_observations
  where universe=p_universe and draw_date between p_from and p_to
  order by draw_date,draw_slot
 loop
  perform orbit_reconcile_event(r.draw_date,r.draw_slot,p_universe); n:=n+1;
 end loop;
 return n;
end $$;
grant execute on function public.orbit_reconcile_month(date,date,text) to service_role;

-- Single-source archive values remain candidates, not official facts, until a human confirms them.
alter table public.orbit_draw_events drop constraint if exists orbit_draw_events_status_check;
alter table public.orbit_draw_events add constraint orbit_draw_events_status_check
 check(status in ('PENDING_RECONCILIATION','CONSENSUS_SECONDARY','SINGLE_SOURCE_ARCHIVE','CONFLICT','OFFICIAL_CONFIRMED','INCOMPLETE'));

create or replace function public.orbit_reconcile_event(p_date date,p_slot time,p_universe text default 'PTI_REGULAR')
returns jsonb language plpgsql security definer set search_path=public as $$
declare ev_id uuid; pos integer; distinct_n integer; src_n integer; chosen char(4); grp integer;
        conflicts integer:=0; consensus_positions integer:=0; single_positions integer:=0; status_value text;
        srcs text[]; current_milhar char(4); next_version integer;
begin
 insert into orbit_draw_events(universe,draw_date,draw_slot)
 values(p_universe,p_date,p_slot)
 on conflict(universe,draw_date,draw_slot) do update set last_reconciled_at=now()
 returning id into ev_id;
 for pos in 1..5 loop
  select count(distinct milhar),count(distinct source_id),min(milhar),array_agg(distinct s.code order by s.code)
   into distinct_n,src_n,chosen,srcs
   from orbit_source_observations o join orbit_sources s on s.id=o.source_id
   where o.universe=p_universe and o.draw_date=p_date and o.draw_slot=p_slot and o.position=pos;
  if distinct_n>1 then
   conflicts:=conflicts+1;
  elsif distinct_n=1 then
   grp:=case when right(chosen,2)='00' then 25 else ((right(chosen,2)::int-1)/4)+1 end;
   select milhar into current_milhar from orbit_draw_prizes
    where event_id=ev_id and position=pos order by version desc limit 1;
   if current_milhar is distinct from chosen then
    select coalesce(max(version),0)+1 into next_version from orbit_draw_prizes where event_id=ev_id and position=pos;
    insert into orbit_draw_prizes(event_id,position,version,milhar,animal_group,evidence_source_count,evidence_sources)
    values(ev_id,pos,next_version,chosen,grp,src_n,srcs);
   end if;
   if src_n>=2 then consensus_positions:=consensus_positions+1;
   else single_positions:=single_positions+1;
   end if;
  end if;
 end loop;
 if conflicts>0 then status_value:='CONFLICT';
 elsif consensus_positions=5 then status_value:='CONSENSUS_SECONDARY';
 elsif consensus_positions+single_positions=5 then status_value:='SINGLE_SOURCE_ARCHIVE';
 else status_value:='PENDING_RECONCILIATION';
 end if;
 update orbit_draw_events set status=status_value,last_reconciled_at=now() where id=ev_id;
 insert into orbit_audit_events(entity_type,entity_id,action,payload)
 values('draw_event',ev_id::text,'RECONCILE',jsonb_build_object('status',status_value,'consensus_positions',consensus_positions,'single_source_positions',single_positions,'conflicting_positions',conflicts,'date',p_date,'slot',p_slot));
 return jsonb_build_object('event_id',ev_id,'status',status_value,'consensus_positions',consensus_positions,'single_source_positions',single_positions,'conflicting_positions',conflicts);
end $$;

create or replace function public.orbit_confirm_event(p_event_id uuid,p_reason text)
returns void language plpgsql security definer set search_path=public as $$
declare n integer; current_status text;
begin
 if coalesce(trim(p_reason),'')='' then raise exception 'Motivo da confirmação obrigatório'; end if;
 select status into current_status from orbit_draw_events where id=p_event_id;
 if current_status not in ('CONSENSUS_SECONDARY','SINGLE_SOURCE_ARCHIVE') then
  raise exception 'Só eventos reconciliados sem conflito podem ser confirmados; status atual: %',current_status;
 end if;
 select count(*) into n from (
  select position from orbit_draw_prizes p
  where p.event_id=p_event_id and p.version=(select max(p2.version) from orbit_draw_prizes p2 where p2.event_id=p.event_id and p2.position=p.position)
  group by position
 ) x;
 if n<>5 then raise exception 'Evento precisa ter cinco posições reconciliadas'; end if;
 update orbit_draw_events set status='OFFICIAL_CONFIRMED',confirmed_at=now(),confirmation_note=p_reason where id=p_event_id;
 insert into orbit_audit_events(entity_type,entity_id,action,reason)
 values('draw_event',p_event_id::text,'OFFICIAL_CONFIRM',p_reason);
end $$;

create or replace function public.orbit_confirm_range(p_from date,p_to date,p_reason text,p_universe text default 'PTI_REGULAR')
returns integer language plpgsql security definer set search_path=public as $$
declare r record; n integer:=0;
begin
 if coalesce(trim(p_reason),'')='' then raise exception 'Motivo da homologação obrigatório'; end if;
 for r in select id from orbit_draw_events
  where universe=p_universe and draw_date between p_from and p_to
    and status in ('CONSENSUS_SECONDARY','SINGLE_SOURCE_ARCHIVE')
  order by draw_date,draw_slot
 loop
  perform orbit_confirm_event(r.id,p_reason); n:=n+1;
 end loop;
 return n;
end $$;
grant execute on function public.orbit_confirm_event(uuid,text) to service_role;
grant execute on function public.orbit_confirm_range(date,date,text,text) to service_role;

drop view if exists public.orbit_historical_coverage;
create view public.orbit_historical_coverage as
select universe,min(draw_date) date_from,max(draw_date) date_to,count(*) events_total,
 count(*) filter(where status='OFFICIAL_CONFIRMED') events_official_confirmed,
 count(*) filter(where status='CONSENSUS_SECONDARY') events_consensus_secondary,
 count(*) filter(where status='SINGLE_SOURCE_ARCHIVE') events_single_source,
 count(*) filter(where status='CONFLICT') events_conflict,
 count(*) filter(where status='PENDING_RECONCILIATION') events_pending
from public.orbit_draw_events group by universe;
grant select on public.orbit_historical_coverage to anon,authenticated;

drop view if exists public.orbit_service_health;
create view public.orbit_service_health as
select
 (select max(finished_at) from orbit_collector_runs where status in ('SUCCESS','PARTIAL')) as last_collector_success,
 (select max(started_at) from orbit_collector_runs) as last_collector_run,
 (select status from orbit_collector_runs order by started_at desc limit 1) as last_collector_status,
 (select max(created_at) from orbit_engine_runs) as last_engine_run,
 (select max(snapshot_date) from orbit_daily_snapshots) as latest_snapshot_date,
 (select count(*) from orbit_quarantine) as quarantine_count,
 (select count(*) from orbit_draw_events where status='CONFLICT') as conflict_count,
 (select count(*) from orbit_draw_events where status='SINGLE_SOURCE_ARCHIVE') as single_source_events,
 (select count(*) from orbit_draw_events where status='PENDING_RECONCILIATION') as pending_events,
 (select count(*) from orbit_draw_events where status='OFFICIAL_CONFIRMED') as confirmed_events;
grant select on public.orbit_service_health to anon,authenticated;

create or replace view public.orbit_review_queue as
select e.id,e.universe,e.draw_date,e.draw_slot,e.status,e.last_reconciled_at,
       jsonb_agg(jsonb_build_object('position',p.position,'milhar',p.milhar,'group',p.animal_group,
          'evidence_source_count',p.evidence_source_count,'evidence_sources',p.evidence_sources)
          order by p.position) filter(where p.id is not null) as prizes
from public.orbit_draw_events e
left join lateral (
 select distinct on (position) id,position,milhar,animal_group,evidence_source_count,evidence_sources
 from public.orbit_draw_prizes where event_id=e.id order by position,version desc
) p on true
where e.status<>'OFFICIAL_CONFIRMED'
group by e.id;
grant select on public.orbit_review_queue to anon,authenticated;

-- Private bucket for encrypted/controlled database dumps. No public read policy is created.
insert into storage.buckets(id,name,public,file_size_limit)
values('orbit-backups','orbit-backups',false,1073741824)
on conflict(id) do nothing;

alter table public.orbit_forecasts add column if not exists target_date date;
alter table public.orbit_forecasts add column if not exists target_slot time;
create unique index if not exists orbit_forecast_prereg_key
 on public.orbit_forecasts(engine_run_id,target_date,target_slot,target);

create or replace view public.orbit_observed_calendar as
select o.universe,s.code as source_code,
       extract(dow from o.draw_date)::integer as weekday,
       o.draw_slot,min(o.draw_date) as first_observed_date,max(o.draw_date) as last_observed_date,
       count(distinct o.draw_date) as dates_observed,
       count(distinct o.raw_capture_id) as source_captures,
       count(*) as prize_observations
from public.orbit_source_observations o
join public.orbit_sources s on s.id=o.source_id
group by o.universe,s.code,extract(dow from o.draw_date)::integer,o.draw_slot;
grant select on public.orbit_observed_calendar to anon,authenticated;

alter table public.orbit_forecasts add column if not exists engine_id text;
alter table public.orbit_forecasts add column if not exists engine_version text;
drop index if exists public.orbit_forecast_prereg_identity;
create unique index orbit_forecast_prereg_identity
 on public.orbit_forecasts(engine_id,engine_version,target_date,target_slot,target);

create or replace function public.orbit_score_forecasts_for_event(p_event_id uuid)
returns integer language plpgsql security definer set search_path=public as $$
declare ev record; f record; actuals smallint[]; actual_group smallint; actual_rank integer;
        top1 smallint; selected smallint[]; top3 smallint[]; hits integer; top1hits integer; positions_hit integer;
        metrics jsonb; n integer:=0; pos integer; score_count integer;
begin
 select id,universe,draw_date,draw_slot,status into ev from orbit_draw_events where id=p_event_id;
 if not found or ev.status<>'OFFICIAL_CONFIRMED' then raise exception 'Evento precisa estar OFFICIAL_CONFIRMED'; end if;
 select array_agg(p.animal_group order by p.position) into actuals
 from orbit_draw_prizes p
 where p.event_id=p_event_id and p.version=(select max(p2.version) from orbit_draw_prizes p2 where p2.event_id=p.event_id and p2.position=p.position);
 if coalesce(array_length(actuals,1),0)<>5 then raise exception 'Evento confirmado precisa conter G1-G5'; end if;
 for f in
  select fc.id,fc.target,fc.engine_run_id,fc.calendar_status
  from orbit_forecasts fc join orbit_engine_runs er on er.id=fc.engine_run_id
  where er.universe=ev.universe and fc.target_date=ev.draw_date and fc.target_slot=ev.draw_slot
 loop
  if exists(select 1 from orbit_outcome_links where forecast_id=f.id and event_id=p_event_id) then continue; end if;
  select count(*) into score_count from orbit_forecast_scores where forecast_id=f.id;
  if score_count<>25 then raise exception 'Previsão % possui % escores; esperado 25',f.id,score_count; end if;
  select animal_group into top1 from orbit_forecast_scores where forecast_id=f.id order by rank limit 1;
  select array_agg(animal_group order by rank) into selected from orbit_forecast_scores where forecast_id=f.id and rank<=2;
  if coalesce(array_length(selected,1),0)<>2 then raise exception 'Previsão % precisa conter exatamente dois grupos selecionados',f.id; end if;
  select array_agg(animal_group order by rank) into top3 from orbit_forecast_scores where forecast_id=f.id and rank<=3;
  if f.target='TODOS' then
   select count(*) into hits from unnest(coalesce(selected,'{}'::smallint[])) s where s=any(actuals);
   select count(*) into positions_hit from unnest(actuals) a where a=any(coalesce(selected,'{}'::smallint[]));
   select count(*) into top1hits from unnest(actuals) a where a=top1;
   metrics=jsonb_build_object('target','TODOS','calendar_status',f.calendar_status,'actual_groups',actuals,
     'selection_size',2,'selected_groups',selected,'selected_group_hits',hits,
     'full_hit',(hits=2),'partial_hit',(hits=1),'no_hit',(hits=0),
     'positions_covered',positions_hit,'top1_positions_hit',top1hits,
     'top3_alternative_groups',top3);
  else
   pos=substring(f.target from 2)::integer;
   actual_group=actuals[pos];
   select rank into actual_rank from orbit_forecast_scores where forecast_id=f.id and animal_group=actual_group;
   metrics=jsonb_build_object('target',f.target,'calendar_status',f.calendar_status,'actual_group',actual_group,
     'actual_rank',actual_rank,'selection_size',2,'selected_groups',selected,
     'selected_hit',(actual_group=any(coalesce(selected,'{}'::smallint[]))),
     'top1_hit',(actual_rank=1),'top2_hit',(actual_rank<=2),'top3_alternative_hit',(actual_rank<=3),
     'reciprocal_rank',case when actual_rank>0 then 1.0/actual_rank else 0 end,
     'top3_alternative_groups',top3);
  end if;
  insert into orbit_outcome_links(forecast_id,event_id,metrics) values(f.id,p_event_id,metrics)
  on conflict(forecast_id,event_id) do nothing;
  insert into orbit_audit_events(entity_type,entity_id,action,payload)
  values('forecast',f.id::text,'SCORED',jsonb_build_object('event_id',p_event_id,'metrics',metrics));
  n=n+1;
 end loop;
 return n;
end $$;
grant execute on function public.orbit_score_forecasts_for_event(uuid) to service_role;

create or replace function public.orbit_confirm_event(p_event_id uuid,p_reason text)
returns void language plpgsql security definer set search_path=public as $$
declare n integer; current_status text;
begin
 if coalesce(trim(p_reason),'')='' then raise exception 'Motivo da confirmação obrigatório'; end if;
 select status into current_status from orbit_draw_events where id=p_event_id;
 if current_status not in ('CONSENSUS_SECONDARY','SINGLE_SOURCE_ARCHIVE') then
  raise exception 'Só eventos reconciliados sem conflito podem ser confirmados; status atual: %',current_status;
 end if;
 select count(*) into n from (
  select position from orbit_draw_prizes p
  where p.event_id=p_event_id and p.version=(select max(p2.version) from orbit_draw_prizes p2 where p2.event_id=p.event_id and p2.position=p.position)
  group by position
 ) x;
 if n<>5 then raise exception 'Evento precisa ter cinco posições reconciliadas'; end if;
 update orbit_draw_events set status='OFFICIAL_CONFIRMED',confirmed_at=now(),confirmation_note=p_reason where id=p_event_id;
 insert into orbit_audit_events(entity_type,entity_id,action,reason)
 values('draw_event',p_event_id::text,'OFFICIAL_CONFIRM',p_reason);
 perform orbit_score_forecasts_for_event(p_event_id);
end $$;
grant execute on function public.orbit_confirm_event(uuid,text) to service_role;

create or replace function public.orbit_validate_calendar_rule(p_rule_id uuid,p_reason text)
returns void language plpgsql security definer set search_path=public as $$
declare r record;
begin
 if coalesce(trim(p_reason),'')='' then raise exception 'Justificativa da homologação do calendário obrigatória'; end if;
 select * into r from orbit_calendar_rules where id=p_rule_id;
 if not found then raise exception 'Regra de calendário não encontrada'; end if;
 if r.status='EXCEPTION' then raise exception 'Regra marcada como exceção não pode ser validada como regra regular'; end if;
 if r.evidence_note is null or trim(r.evidence_note)='' then raise exception 'A regra precisa de evidência documentada'; end if;
 update orbit_calendar_rules set status='VALIDATED',evidence_note=evidence_note||' | HOMOLOGADO: '||p_reason where id=p_rule_id;
 insert into orbit_audit_events(entity_type,entity_id,action,reason,payload)
 values('calendar_rule',p_rule_id::text,'VALIDATE',p_reason,jsonb_build_object('source_code',r.source_code,'weekday',r.weekday,'draw_slot',r.draw_slot,'effective_from',r.effective_from,'effective_to',r.effective_to));
end $$;
grant execute on function public.orbit_validate_calendar_rule(uuid,text) to service_role;

drop view if exists public.orbit_observed_calendar;
create view public.orbit_observed_calendar as
select o.universe,s.code as source_code,
       extract(year from o.draw_date)::integer as observed_year,
       extract(dow from o.draw_date)::integer as weekday,
       o.draw_slot,min(o.draw_date) as first_observed_date,max(o.draw_date) as last_observed_date,
       count(distinct o.draw_date) as dates_observed,
       count(distinct o.raw_capture_id) as source_captures,
       count(*) as prize_observations
from public.orbit_source_observations o
join public.orbit_sources s on s.id=o.source_id
group by o.universe,s.code,extract(year from o.draw_date)::integer,extract(dow from o.draw_date)::integer,o.draw_slot;
grant select on public.orbit_observed_calendar to anon,authenticated;

create or replace function public.orbit_create_calendar_proposals()
returns integer language plpgsql security definer set search_path=public as $$
declare n integer:=0;
begin
 insert into orbit_calendar_rules(universe,source_code,effective_from,effective_to,weekday,draw_slot,evidence_url,evidence_note,status)
 select v.universe,v.source_code,v.first_observed_date,v.last_observed_date,v.weekday,v.draw_slot,s.base_url,
        'PROPOSTA AUTOMÁTICA; ano='||v.observed_year||'; datas_observadas='||v.dates_observed||'; capturas='||v.source_captures||'; posições='||v.prize_observations||'; revisar exceções antes de homologar',
        'DRAFT'
 from orbit_observed_calendar v join orbit_sources s on s.code=v.source_code
 where not exists(
  select 1 from orbit_calendar_rules r
  where r.universe=v.universe and r.source_code=v.source_code and r.weekday=v.weekday
    and r.draw_slot=v.draw_slot and r.effective_from=v.first_observed_date and r.effective_to=v.last_observed_date
 );
 get diagnostics n=row_count;
 return n;
end $$;
grant execute on function public.orbit_create_calendar_proposals() to service_role;

create or replace view public.orbit_backfill_coverage as
select s.code as source_code,min(b.month_start) as first_month,max(b.month_start) as last_month,
       count(*) as months_attempted,
       count(*) filter(where b.status='COMPLETED') as months_completed,
       count(*) filter(where b.status='NO_ARCHIVE') as months_without_archive,
       count(*) filter(where b.status='FAILED') as months_failed,
       count(*) filter(where b.status='ROBOTS_BLOCKED') as months_robots_blocked,
       sum(b.pages_found) as pages_or_posts_found,
       sum(b.observations_inserted) as observations_imported
from public.orbit_backfill_months b join public.orbit_sources s on s.id=b.source_id
group by s.code;
grant select on public.orbit_backfill_coverage to anon,authenticated;

create or replace function public.orbit_bootstrap_cron(p_project_url text,p_collector_token text)
returns jsonb language plpgsql security definer set search_path=public,vault,cron,net as $$
declare url_secret_id uuid; token_secret_id uuid;
begin
 if p_project_url !~ '^https://[a-z0-9-]+[.]supabase[.]co$' then raise exception 'SUPABASE_URL inválida'; end if;
 if length(coalesce(p_collector_token,''))<32 then raise exception 'ORBIT_COLLECTOR_TOKEN deve ter ao menos 32 caracteres'; end if;
 select id into url_secret_id from vault.secrets where name='orbit_collector_url' order by created_at desc limit 1;
 if url_secret_id is null then
  perform vault.create_secret(p_project_url,'orbit_collector_url','URL do projeto PT-RIO ORBIT');
 else
  perform vault.update_secret(url_secret_id,p_project_url,'orbit_collector_url','URL do projeto PT-RIO ORBIT');
 end if;
 select id into token_secret_id from vault.secrets where name='orbit_collector_token' order by created_at desc limit 1;
 if token_secret_id is null then
  perform vault.create_secret(p_collector_token,'orbit_collector_token','Token privado do coletor PT-RIO ORBIT');
 else
  perform vault.update_secret(token_secret_id,p_collector_token,'orbit_collector_token','Token privado do coletor PT-RIO ORBIT');
 end if;
 perform cron.schedule('orbit-collector-every-five-minutes','*/5 * * * *',
  $job$ select net.http_post(
    url := (select decrypted_secret from vault.decrypted_secrets where name='orbit_collector_url' order by created_at desc limit 1) || '/functions/v1/collect-pt-rio',
    headers := jsonb_build_object('Content-Type','application/json','x-orbit-collector-token',
      (select decrypted_secret from vault.decrypted_secrets where name='orbit_collector_token' order by created_at desc limit 1)),
    body := '{}'::jsonb
  ); $job$);
 perform cron.schedule('orbit-engines-daily','15 3 * * *',
  $job$ select net.http_post(
    url := (select decrypted_secret from vault.decrypted_secrets where name='orbit_collector_url' order by created_at desc limit 1) || '/functions/v1/run-engines',
    headers := jsonb_build_object('Content-Type','application/json','x-orbit-collector-token',
      (select decrypted_secret from vault.decrypted_secrets where name='orbit_collector_token' order by created_at desc limit 1)),
    body := '{}'::jsonb
  ); $job$);
 perform cron.schedule('orbit-cron-history-cleanup','20 4 * * *',
  $cleanup$ select public.orbit_cleanup_stale_runs(); $cleanup$);
 return jsonb_build_object('status','SCHEDULED','collector','*/5 * * * *','engines','15 3 * * * UTC','cleanup','20 4 * * * UTC');
end $$;
revoke all on function public.orbit_bootstrap_cron(text,text) from public,anon,authenticated;
grant execute on function public.orbit_bootstrap_cron(text,text) to service_role;

create or replace function public.orbit_cleanup_stale_runs()
returns integer language plpgsql security definer set search_path=public,cron as $$
declare n integer;
begin
 update orbit_collector_runs
 set status='FAILED',finished_at=now(),error_count=greatest(error_count,1),source_results=source_results||jsonb_build_object('monitor','timeout','message','Execução sem encerramento; marcada como timeout pelo monitor.')
 where status='RUNNING' and started_at<now()-interval '15 minutes';
 get diagnostics n=row_count;
 delete from cron.job_run_details where end_time<now()-interval '30 days';
 return n;
end $$;
grant execute on function public.orbit_cleanup_stale_runs() to service_role;
