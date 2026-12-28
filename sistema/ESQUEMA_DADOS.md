# Esquema lógico e integridade

Entidades: universe (PTI_REGULAR/FEDERAL_OFICIAL/DESCONHECIDA); source; raw_record (conteúdo original, SHA-256, captura e ingestão); draw_event; prize (G1–G5, milhar e grupo); calendar_rule (vigência, slot, evidência, exceções); synthetic_reference (estudo, versão, método, amostra, universo, alvo, métrica, valor, intervalo); engine_run; forecast (25 scores/ranking/seleção/preregistro); outcome_link; audit_event.

Regras: preservar milhar com quatro dígitos; grupo pela dezena; 00/0000 inválido e em quarentena; uma posição por evento; conflitos não sobrescritos; TODOS é agregado; não misturar universos; calendário não cria resultados; previsão nunca vira confirmação sem vínculo a resultado observado; correção gera nova versão.

CSV recomendado: `data,horario,universo,fonte,g1,g2,g3,g4,g5`. O importador desta versão interpreta G1–G5 como milhares. Dados importados começam não homologados.