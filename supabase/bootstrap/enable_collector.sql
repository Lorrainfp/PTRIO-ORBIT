-- Execute ONCE in Supabase SQL Editor after migration + Edge Function deployment.
-- Replace the two placeholders. Do not commit real secrets to GitHub.
select vault.create_secret(
  'https://YOUR_PROJECT_REF.supabase.co/functions/v1/collect-pt-rio',
  'orbit_collector_url',
  'Endpoint privado do coletor PT-RIO ORBIT'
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
      url := (select decrypted_secret from vault.decrypted_secrets where name='orbit_collector_url'),
      headers := jsonb_build_object(
        'Content-Type','application/json',
        'x-orbit-collector-token',
        (select decrypted_secret from vault.decrypted_secrets where name='orbit_collector_token')
      ),
      body := '{}'::jsonb
    );
  $job$
);
