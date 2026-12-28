# Estrutura lógica

Entidades: universes (PTI_REGULAR, FEDERAL_OFICIAL, DESCONHECIDA), sources, raw_files (SHA-256/origem/captura/ingestão), draw_events, prizes (G1–G5), calendar_slots, study_runs, predictions (25 scores/ranking/seleção/baseline/corte temporal) e outcomes.

Integridade: unicidade por evento/posição; validação de milhar e grupo 01–25; quarentena de conflitos; trilha de alterações; bloqueio de vazamento temporal.