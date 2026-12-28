-- PT-RIO ORBIT central database. Append-only evidence; status changes are audited.
create extension if not exists pgcrypto;
create extension if not exists pg_cron;
create extension if not exists pg_net;
create extension if not exists supabase_vault with schema vault;

create table if not exists public.orbit_sources (
  id uuid primary key default gen_random_uuid(),
  code text not null unique,
  label text not null,
  base_url text not null,
  universe text not null check (universe in ('PTI_REGULAR','FEDERAL_OFICIAL','DESCONHECIDA')),
  enabled boolean not null default true,
  created_at timestamptz not null default now()
);

insert into public.orbit_sources(code,label,base_url,universe,enabled) values
 ('OJOGODOBICHO','O Jogo do Bicho','https://www.ojogodobicho.com','PTI_REGULAR',true),
 ('RESULTADO_FACIL','Resultado Fácil','https://www.resultadofacil.com.br','PTI_REGULAR',true),
 ('PIXNOBICHO','PixNoBicho','https://www.pixnobicho.com','PTI_REGULAR',true),
 ('JB_PREMIADO','JB Premiado (arquivo legado)','legacy://JB_PREMIADO','PTI_REGULAR',false),
 ('EOJOGODOBICHO_ARCHIVE','Arquivo histórico eojogodobicho.com','https://www.eojogodobicho.com','PTI_REGULAR',false),
 ('BLOG_ARQUIVOS_1994_2010','Arquivo Blogger anterior a 2011','https://arquivosdojogodobicho.blogspot.com','PTI_REGULAR',false),
 ('OBICHEIRO_BLOGGER_2011_2024','Arquivo Blogger O Bicheiro 2011–2018','https://obicheiro.blogspot.com','PTI_REGULAR',false)
on conflict(code) do nothing;

create table if not exists public.orbit_raw_captures (
  id uuid primary key default gen_random_uuid(),
  source_id uuid not null references public.orbit_sources(id),
  requested_url text not null,
  captured_at timestamptz not null default now(),
  http_status integer,
  content_type text,
  content_sha256 text not null,
  byte_length integer not null,
  body_text text,
  capture_status text not null check (capture_status in ('FETCHED','ROBOTS_BLOCKED','HTTP_ERROR','PARSE_ERROR','EMPTY')),
  parser_version text,
  error_text text,
  unique(source_id,content_sha256)
);

create table if not exists public.orbit_source_observations (
  id uuid primary key default gen_random_uuid(),
  raw_capture_id uuid not null references public.orbit_raw_captures(id),
  source_id uuid not null references public.orbit_sources(id),
  universe text not null check (universe in ('PTI_REGULAR','FEDERAL_OFICIAL','DESCONHECIDA')),
  draw_date date not null,
  draw_slot time not null,
  position smallint not null check(position between 1 and 5),
  milhar char(4) not null check(milhar ~ '^[0-9]{4}$' and milhar <> '0000'),
  animal_group smallint not null check(animal_group between 1 and 25),
  parser_version text not null,
  observed_at timestamptz not null default now(),
  unique(raw_capture_id,draw_date,draw_slot,position),
  check(animal_group = case when right(milhar,2)='00' then 25 else ((right(milhar,2)::int-1)/4)+1 end)
);

create table if not exists public.orbit_draw_events (
  id uuid primary key default gen_random_uuid(),
  universe text not null check (universe in ('PTI_REGULAR','FEDERAL_OFICIAL','DESCONHECIDA')),
  draw_date date not null,
  draw_slot time not null,
  status text not null default 'PENDING_RECONCILIATION'
    check(status in ('PENDING_RECONCILIATION','CONSENSUS_SECONDARY','CONFLICT','OFFICIAL_CONFIRMED','INCOMPLETE')),
  last_reconciled_at timestamptz,
  confirmed_at timestamptz,
  confirmation_note text,
  unique(universe,draw_date,draw_slot)
);

create table if not exists public.orbit_draw_prizes (
  id uuid primary key default gen_random_uuid(),
  event_id uuid not null references public.orbit_draw_events(id),
  position smallint not null check(position between 1 and 5),
  version integer not null check(version > 0),
  milhar char(4) not null check(milhar ~ '^[0-9]{4}$' and milhar <> '0000'),
  animal_group smallint not null check(animal_group between 1 and 25),
  evidence_source_count integer not null,
  evidence_sources text[] not null,
  created_at timestamptz not null default now(),
  unique(event_id,position,version),
  check(animal_group = case when right(milhar,2)='00' then 25 else ((right(milhar,2)::int-1)/4)+1 end)
);

create table if not exists public.orbit_quarantine (
  id uuid primary key default gen_random_uuid(),
  raw_capture_id uuid references public.orbit_raw_captures(id),
  source_observation_id uuid references public.orbit_source_observations(id),
  universe text,
  draw_date date,
  draw_slot time,
  position smallint,
  reason_code text not null,
  details jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.orbit_collector_runs (
  id uuid primary key default gen_random_uuid(),
  started_at timestamptz not null default now(),
  finished_at timestamptz,
  status text not null default 'RUNNING' check(status in ('RUNNING','SUCCESS','PARTIAL','FAILED')),
  source_results jsonb not null default '{}'::jsonb,
  captured_count integer not null default 0,
  observation_count integer not null default 0,
  error_count integer not null default 0,
  runtime_ms integer
);

create table if not exists public.orbit_calendar_rules (
  id uuid primary key default gen_random_uuid(),
  universe text not null,
  source_code text not null,
  effective_from date not null,
  effective_to date,
  weekday smallint,
  draw_slot time not null,
  evidence_url text,
  evidence_note text not null,
  status text not null check(status in ('DRAFT','VALIDATED','EXCEPTION')),
  created_at timestamptz not null default now()
);

create table if not exists public.orbit_synthetic_references (
  id uuid primary key default gen_random_uuid(),
  engine_id text not null,
  universe text not null,
  target text not null check(target in ('G1','G2','G3','G4','G5','TODOS')),
  slot time,
  study_id text not null,
  version text not null,
  method text not null,
  sample_size integer not null,
  metric text not null,
  metric_value double precision not null,
  ci_low double precision,
  ci_high double precision,
  parameters jsonb not null default '{}'::jsonb,
  source_document text not null,
  created_at timestamptz not null default now()
);
create unique index if not exists orbit_synthetic_reference_key on public.orbit_synthetic_references(engine_id,universe,target,coalesce(slot::text,''),study_id,version,metric);

create table if not exists public.orbit_engine_runs (
  id uuid primary key default gen_random_uuid(),
  engine_id text not null,
  engine_version text not null,
  mode text not null check(mode in ('LIVE','BACKTEST','REFERENCE')),
  universe text not null,
  target text not null,
  slot time,
  date_from date,
  date_to date,
  cutoff_at timestamptz not null,
  dataset_sha256 text not null,
  parameters jsonb not null,
  result_summary jsonb not null,
  created_at timestamptz not null default now()
);

create table if not exists public.orbit_engine_scores (
  id uuid primary key default gen_random_uuid(),
  engine_run_id uuid not null references public.orbit_engine_runs(id),
  animal_group smallint not null check(animal_group between 1 and 25),
  score double precision not null,
  rank smallint not null check(rank between 1 and 25),
  details jsonb not null default '{}'::jsonb,
  unique(engine_run_id,animal_group),
  unique(engine_run_id,rank)
);

create table if not exists public.orbit_forecasts (
  id uuid primary key default gen_random_uuid(),
  engine_run_id uuid not null references public.orbit_engine_runs(id),
  event_id uuid references public.orbit_draw_events(id),
  target text not null,
  registered_at timestamptz not null default now(),
  cutoff_at timestamptz not null,
  dataset_sha256 text not null,
  selected_groups smallint[] not null,
  baseline_name text not null,
  rationale jsonb not null,
  status text not null default 'PREREGISTERED' check(status in ('PREREGISTERED','SCORED','VOID')),
  unique(engine_run_id,event_id,target)
);

create table if not exists public.orbit_forecast_scores (
  forecast_id uuid not null references public.orbit_forecasts(id),
  animal_group smallint not null check(animal_group between 1 and 25),
  score double precision not null,
  rank smallint not null check(rank between 1 and 25),
  primary key(forecast_id,animal_group),
  unique(forecast_id,rank)
);

create table if not exists public.orbit_outcome_links (
  id uuid primary key default gen_random_uuid(),
  forecast_id uuid not null references public.orbit_forecasts(id),
  event_id uuid not null references public.orbit_draw_events(id),
  scored_at timestamptz not null default now(),
  metrics jsonb not null,
  unique(forecast_id,event_id)
);

create table if not exists public.orbit_daily_snapshots (
  id uuid primary key default gen_random_uuid(),
  snapshot_date date not null,
  universe text not null,
  dataset_sha256 text not null,
  metrics jsonb not null,
  engine_run_ids uuid[] not null default '{}',
  created_at timestamptz not null default now(),
  unique(snapshot_date,universe,dataset_sha256)
);

create table if not exists public.orbit_audit_events (
  id bigint generated always as identity primary key,
  entity_type text not null,
  entity_id text not null,
  action text not null,
  actor text not null default 'system',
  reason text,
  payload jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create or replace function public.orbit_reconcile_event(p_date date,p_slot time,p_universe text default 'PTI_REGULAR')
returns jsonb language plpgsql security definer set search_path=public as $$
declare ev_id uuid; pos integer; distinct_n integer; src_n integer; chosen char(4); grp integer;
        conflicts integer:=0; completed integer:=0; status_value text:='CONSENSUS_SECONDARY';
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
    if distinct_n>1 then conflicts:=conflicts+1;
    elsif distinct_n=1 and src_n>=2 then
      grp:=case when right(chosen,2)='00' then 25 else ((right(chosen,2)::int-1)/4)+1 end;
      select milhar into current_milhar from orbit_draw_prizes
       where event_id=ev_id and position=pos order by version desc limit 1;
      if current_milhar is distinct from chosen then
        select coalesce(max(version),0)+1 into next_version from orbit_draw_prizes where event_id=ev_id and position=pos;
        insert into orbit_draw_prizes(event_id,position,version,milhar,animal_group,evidence_source_count,evidence_sources)
        values(ev_id,pos,next_version,chosen,grp,src_n,srcs);
      end if;
      completed:=completed+1;
    else
      status_value:='INCOMPLETE';
    end if;
  end loop;
  if conflicts>0 then status_value:='CONFLICT';
  elsif completed<5 then status_value:='PENDING_RECONCILIATION';
  end if;
  update orbit_draw_events set status=status_value,last_reconciled_at=now() where id=ev_id;
  insert into orbit_audit_events(entity_type,entity_id,action,payload)
  values('draw_event',ev_id::text,'RECONCILE',jsonb_build_object('status',status_value,'positions_consensus',completed,'conflicting_positions',conflicts,'date',p_date,'slot',p_slot));
  return jsonb_build_object('event_id',ev_id,'status',status_value,'positions_consensus',completed,'conflicting_positions',conflicts);
end $$;

create or replace function public.orbit_confirm_event(p_event_id uuid,p_reason text)
returns void language plpgsql security definer set search_path=public as $$
declare n integer;
begin
  if coalesce(trim(p_reason),'')='' then raise exception 'Motivo da confirmação obrigatório'; end if;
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

create or replace view public.orbit_dashboard_events as
select e.id,e.universe,e.draw_date,e.draw_slot,e.status,e.last_reconciled_at,e.confirmed_at,
       jsonb_agg(jsonb_build_object('position',p.position,'milhar',p.milhar,'group',p.animal_group)
                 order by p.position) filter(where p.id is not null) as prizes
from orbit_draw_events e
left join lateral (
 select distinct on (position) id,position,milhar,animal_group
 from orbit_draw_prizes where event_id=e.id order by position,version desc
) p on true
group by e.id;

create or replace view public.orbit_service_health as
select
 (select max(finished_at) from orbit_collector_runs where status in ('SUCCESS','PARTIAL')) as last_collector_success,
 (select max(started_at) from orbit_collector_runs) as last_collector_run,
 (select status from orbit_collector_runs order by started_at desc limit 1) as last_collector_status,
 (select count(*) from orbit_quarantine) as quarantine_count,
 (select count(*) from orbit_draw_events where status='CONFLICT') as conflict_count,
 (select count(*) from orbit_draw_events where status='OFFICIAL_CONFIRMED') as confirmed_events;

-- Private evidence and write tables: service_role only. Public client reads only curated views.
alter table orbit_sources enable row level security;
alter table orbit_raw_captures enable row level security;
alter table orbit_source_observations enable row level security;
alter table orbit_draw_events enable row level security;
alter table orbit_draw_prizes enable row level security;
alter table orbit_quarantine enable row level security;
alter table orbit_collector_runs enable row level security;
alter table orbit_calendar_rules enable row level security;
alter table orbit_synthetic_references enable row level security;
alter table orbit_engine_runs enable row level security;
alter table orbit_engine_scores enable row level security;
alter table orbit_forecasts enable row level security;
alter table orbit_forecast_scores enable row level security;
alter table orbit_outcome_links enable row level security;
alter table orbit_daily_snapshots enable row level security;
alter table orbit_audit_events enable row level security;

grant select on public.orbit_dashboard_events,public.orbit_service_health to anon,authenticated;
grant select on public.orbit_sources,public.orbit_calendar_rules,public.orbit_synthetic_references,public.orbit_engine_runs,public.orbit_engine_scores,public.orbit_forecasts,public.orbit_forecast_scores,public.orbit_daily_snapshots to authenticated;
grant all on all tables in schema public to service_role;
grant execute on function public.orbit_reconcile_event(date,time,text) to service_role;
grant execute on function public.orbit_confirm_event(uuid,text) to service_role;

-- Immutable evidence and predictions. New versions/rows replace edits.
create or replace function public.orbit_reject_mutation() returns trigger language plpgsql as $$
begin raise exception 'Registro imutável: insira nova versão e mantenha a trilha de auditoria'; end $$;
do $$
declare t text;
begin
 foreach t in array array['orbit_raw_captures','orbit_source_observations','orbit_draw_prizes','orbit_synthetic_references','orbit_engine_runs','orbit_engine_scores','orbit_forecasts','orbit_forecast_scores','orbit_outcome_links','orbit_daily_snapshots','orbit_audit_events'] loop
  execute format('drop trigger if exists %I on public.%I',t||'_immutable',t);
  execute format('create trigger %I before update or delete on public.%I for each row execute function public.orbit_reject_mutation()',t||'_immutable',t);
 end loop;
end $$;
