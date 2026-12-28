# Arquitetura do PT-RIO ORBIT

## Fluxo integrado
1. **Coleta:** adaptadores obtêm resultados por fonte e universo.
2. **Evidência:** captura bruta, hash, parser e instante são preservados.
3. **Validação:** dados inválidos, incompletos ou conflitantes vão para quarentena/revisão.
4. **Histórico oficial:** somente eventos confirmados alimentam os estudos oficiais.
5. **Snapshot:** cada execução registra universo, alvo, slot, período, corte, parâmetros e hash.
6. **Motores:** oito módulos independentes produzem ranking de 25 grupos e um palpite principal.
7. **Pré-registro:** previsão imutável antes do evento; Top-3 fica como alternativa auxiliar.
8. **Apuração:** resultado confirmado gera vínculo HIT/MISS; pendentes e legados não entram indevidamente nos denominadores.
9. **Painel e auditoria:** mostram estado da operação, desempenho individual/geral, cobertura e falhas.

## Oito motores
1. Frequência e distribuição — `frequency_distribution_v1`.
2. Trajetória e corrida — `trajectory_race_v1`.
3. Equilíbrio e desvios — `equilibrium_deviation_v1`.
4. Dependência condicional — `conditional_dependence_v1`.
5. Entropia e informação — `entropy_rate_v1`.
6. Tendências e janelas — `trend_windows_v1`.
7. Validação preditiva e seleção walk-forward — `predictive_validation_v1`.
8. Controle uniforme pseudoaleatório — `uniform_control_v1`.

A camada sintético→real é transversal, diagnóstica e separada dos oito motores. O controle uniforme é baseline, não estratégia aprendida. O catálogo e a quantidade de motores são testados no CI.

## Contrato de dados e previsões
- PT-RIO, Federal e Desconhecido nunca se misturam.
- Fonte, slot, data, horário e posição são dimensões distintas.
- G1–G5 são posições. TODOS é presença em qualquer uma das cinco posições do mesmo evento, sem criar transições artificiais entre prêmios.
- Cada motor escolhe exatamente um grupo principal por universo/slot/alvo.
- Top-3 é metadado auxiliar e não conta como três previsões.
- Score, distribuição normalizada e probabilidade calibrada são conceitos diferentes. Estado atual: `NORMALIZED_NOT_CALIBRATED`.
- Só eventos com sorteio já ocorrido e confirmação anterior ao corte podem alimentar o motor.
- Previsão não é alterada após o resultado; a apuração é append-only.

## Operação e limites
GitHub Pages hospeda a interface estática. Supabase PostgreSQL, Edge Functions e pg_cron são o backend previsto; estão versionados, mas precisam de provisionamento, secrets e deploy para operar. O coletor atual cobre PT-RIO; Federal permanece indisponível para coleta contínua até existir fonte autorizada e calendário Federal VALIDATED.

**Estado:** implementação em evolução; não homologada em produção. Não há probabilidade calibrada nem vantagem preditiva demonstrada. Consulte o DataBook e o Livro Técnico Institucional para procedimentos, métricas e critérios de homologação.
