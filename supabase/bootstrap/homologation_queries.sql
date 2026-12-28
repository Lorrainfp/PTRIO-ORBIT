-- Executar somente depois do backfill histórico.
-- 1) Criar propostas DRAFT a partir dos horários observados (não homologa).
select public.orbit_create_calendar_proposals();

-- 2) Auditar a distribuição empírica antes de validar qualquer regra.
select * from public.orbit_observed_calendar
order by observed_year,weekday,draw_slot,source_code;

-- 3) Revisar a fila de resultados. CONFLICT exige resolução; não confirmar em lote.
select * from public.orbit_review_queue
order by draw_date,draw_slot,status;

-- 4) Conferir a cobertura e a quantidade por estado.
select * from public.orbit_historical_coverage order by universe;

-- 5) Homologar uma regra de calendário somente após conferir evidência e vigência.
-- Substitua UUID e justificativa:
-- select public.orbit_validate_calendar_rule('UUID_DA_REGRA','Fonte e calendário conferidos com documentação independente.');

-- 6) Confirmar um evento individual somente após comparar as fontes originais.
-- select public.orbit_confirm_event('UUID_DO_EVENTO','Resultado conferido e homologado.');

-- 7) Confirmação em lote é opcional e exige auditoria prévia de TODO o intervalo.
-- Não execute sem revisar a fila e os conflitos:
-- select public.orbit_confirm_range('1994-01-01','2026-12-31','Intervalo revisado e homologado pelo responsável.','PTI_REGULAR');
