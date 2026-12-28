# Especificação dos oito motores

Todos recebem universo, slot, alvo, janela, versão/hash do histórico, corte temporal, parâmetros e referência sintética aplicável.

1. **Frequência e distribuição:** contagem/proporção por grupo, posição, slot e janela; baseline 1/25 e incerteza.
2. **Trajetória e corrida:** curva acumulada de todos os 25, ranking por evento, cruzamentos, inclinação e aceleração.
3. **Equilíbrio e desvios:** resíduos observado−esperado, intervalos, estabilidade e controle de múltiplas comparações.
4. **Dependência:** H(X_t|X_{t-1}), informação mútua condicional, permutações compatíveis com desenho temporal.
5. **Entropia:** separar H marginal, H condicional e taxa de entropia; correção de viés e IC.
6. **Tendências:** janelas, pontos de mudança e projeção separada da descrição histórica.
7. **Sintético→real:** Δ=T_real−T_sintético; variação relativa=100×Δ/T_sintético quando denominador não zero; compatibilidade e domínio de validade. Referência específica por motor/posição/slot.
8. **Validação preditiva:** walk-forward, preregistro, log-loss, top-k, cobertura, calibração e comparação com uniforme/baselines.

Cada execução registra engine_id/version, universo, slot, alvo, janela, data_cutoff, dataset hash, parâmetros, referência sintética/version, scores dos 25, ranking, escolha, justificativa, baseline, incerteza e estado LIVE/BACKTEST.