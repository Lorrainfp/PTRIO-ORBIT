-- Execute ONCE in Supabase SQL Editor after migration + Edge Function deployment.
-- Replace the two placeholders. Do not commit real secrets to GitHub.
select vault.create_secret(
  'https://YOUR_PROJECT_REF.supabase.co',
  'orbit_collector_url',
  'URL base do projeto Supabase'
);
select vault.create_secret(
  'PASTE_A_LONG_RANDOM_ORBIT_COLLECTOR_TOKEN_HERE',
  'orbit_collector_token',
  'Token privado do cron para invocar o coletor'
);
select cron.schedule(
  'orbit-collector-every-five-minutes',
  '*/5 * * * *',
  $job$
    select net.http_post(
      url := (select decrypted_secret from vault.decrypted_secrets where name='orbit_collector_url') || '/functions/v1/collect-pt-rio',
      headers := jsonb_build_object(
        'Content-Type','application/json',
        'x-orbit-collector-token',
        (select decrypted_secret from vault.decrypted_secrets where name='orbit_collector_token')
      ),
      body := '{}'::jsonb
    );
  $job$
);

-- Execução diária dos oito motores: 00:15 no horário de Brasília (03:15 UTC).
select cron.schedule(
  'orbit-engines-daily',
  '15 3 * * *',
  $job$
    select net.http_post(
      url := (select decrypted_secret from vault.decrypted_secrets where name='orbit_collector_url') || '/functions/v1/run-engines',
      headers := jsonb_build_object(
        'Content-Type','application/json',
        'x-orbit-collector-token',
        (select decrypted_secret from vault.decrypted_secrets where name='orbit_collector_token')
      ),
      body := '{}'::jsonb
    );
  $job$
);

-- Limpar apenas o histórico técnico do pg_cron com mais de 30 dias; os dados científicos/auditáveis não são apagados.
select cron.schedule(
  'orbit-cron-history-cleanup',
  '20 4 * * *',
  $$ delete from cron.job_run_details where end_time < now() - interval '30 days' $$
);
