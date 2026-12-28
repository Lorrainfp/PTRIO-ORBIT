-- CI-only integration test for Vault and pg_cron bootstrap. Uses dummy credentials on local Supabase.
select public.orbit_bootstrap_cron(
 'https://abcdefghijklmnopqrst.supabase.co',
 '0123456789012345678901234567890123456789012345678901234567890123'
);
select public.orbit_bootstrap_cron(
 'https://abcdefghijklmnopqrst.supabase.co',
 '0123456789012345678901234567890123456789012345678901234567890123'
);
select public.orbit_cleanup_stale_runs();
do $assert$
declare n_jobs integer; n_url integer; n_token integer;
begin
 select count(*) into n_jobs from cron.job where jobname in ('orbit-collector-every-five-minutes','orbit-engines-daily','orbit-cron-history-cleanup');
 select count(*) into n_url from vault.decrypted_secrets where name='orbit_collector_url' and decrypted_secret='https://abcdefghijklmnopqrst.supabase.co';
 select count(*) into n_token from vault.decrypted_secrets where name='orbit_collector_token' and decrypted_secret='0123456789012345678901234567890123456789012345678901234567890123';
 if n_jobs<>3 then raise exception 'Esperados 3 jobs idempotentes; encontrados %',n_jobs; end if;
 if n_url<>1 then raise exception 'Esperado 1 segredo URL no Vault; encontrados %',n_url; end if;
 if n_token<>1 then raise exception 'Esperado 1 token no Vault; encontrados %',n_token; end if;
end $assert$;
