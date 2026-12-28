-- Engine-run metadata remains immutable; only its execution lifecycle may advance.
-- The runner inserts STARTED and later records SUCCESS/FAILED after verifying persistence.
create or replace function public.orbit_guard_engine_run_lifecycle()
returns trigger
language plpgsql
as $$
begin
  if (to_jsonb(new) - 'execution_status' - 'diagnostic')
     is distinct from
     (to_jsonb(old) - 'execution_status' - 'diagnostic') then
    raise exception 'Execução do motor é imutável, exceto status e diagnóstico';
  end if;

  if old.execution_status <> 'STARTED' then
    raise exception 'A execução só pode sair do estado STARTED uma vez';
  end if;

  if new.execution_status not in ('SUCCESS','PARTIAL','FAILED') then
    raise exception 'Transição de estado de execução inválida: %', new.execution_status;
  end if;

  return new;
end;
$$;

-- Replace the blanket UPDATE/DELETE guard with a narrow lifecycle UPDATE guard.
drop trigger if exists orbit_engine_runs_immutable on public.orbit_engine_runs;
create trigger orbit_engine_runs_lifecycle_guard
before update on public.orbit_engine_runs
for each row execute function public.orbit_guard_engine_run_lifecycle();

-- DELETE remains forbidden, preserving the original append-only evidence rule.
drop trigger if exists orbit_engine_runs_delete_immutable on public.orbit_engine_runs;
create trigger orbit_engine_runs_delete_immutable
before delete on public.orbit_engine_runs
for each row execute function public.orbit_reject_mutation();
