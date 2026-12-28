-- A ativação dos jobs é feita automaticamente pelo workflow Deploy backend central
-- depois de aplicar migrações, publicar as Edge Functions e configurar ORBIT_COLLECTOR_TOKEN.
-- Este arquivo é somente para auditoria; não contém nem solicita segredos.

select jobname,schedule,active
from cron.job
where jobname like 'orbit-%'
order by jobname;

select j.jobname,d.status,d.start_time,d.end_time,d.return_message
from cron.job_run_details d
join cron.job j on j.jobid=d.jobid
where j.jobname like 'orbit-%'
order by d.start_time desc
limit 50;
