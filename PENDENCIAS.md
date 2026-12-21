# Pendencias abertas (uma por rodada)
Historico das rodadas: CHANGELOG.md. Versoes antigas deste arquivo: git log.

1. Conferir que a nuvem enviou o painel novo (0046).
2. healthchecks.io: criar o check e o segredo HEALTHCHECKS_PING_URL (ver EXTERNO.md).
3. Gatilho externo 1x por hora, atento aos minutos do Actions (ver EXTERNO.md).
4. 30 palpites antigos sem resultado (12/12 18:00, 16/12 18:00, 19/12 21:00): confirmar se houve sorteio; nao preencher a mao.
   - [2026-12-21 08:05] [tag=inv-4-20261221] ESTADO: INVESTIGADA -- em 21/12/2026: causa raiz confirmada. (a) 12/12 18:00 sabado: PTN real gravado em data.db como 19:00, pos.1 7757 grupo 15; previsao LIVE criada no slot nominal 18:00; match draw_slot<->draw_time nao ocorre. (b) 16/12 18:00 quarta: orbit/calendario.py confirma sem PTN; zero observacoes 18:00 e 19:00 no data.db. (c) 19/12 21:00 sabado Corujinha: zero observacoes 21:00 no data.db (PTN 19:00 existe, grupo 24). Total: 3 slots x 10 preds LIVE = 30 palpites sem outcome; H1 gap_v1 G1 k=3 tem 3 pendentes, nao 2.
   - [2026-12-21 08:05] [tag=pend-4-20261221] RESOLUCAO_PENDENTE: decidir void versus realocar 19:00->18:00 no match; implementar rotina de void; regenerar ESTADO.md via orbit/estado.py. Nao editar data/.
5. Calendario: 16/12 foi quarta, sem 18:00; revisar tambem os horarios de sabado em orbit/calendario.py.
   - [2026-12-21 08:05] [tag=inv-5-20261221] ESTADO: INVESTIGADA -- orbit/calendario.py existe() so bloqueia quarta 18:00. Sabado 18:00 nominal nao corresponde (PTN real 19:00). Sabado 21:00 (Corujinha) sem observacao em 19/12: confirmar horario de coleta. Estender regra para sabado e testar.
   - [2026-12-21 08:08] [tag=pend-5-20261221] RESOLUCAO_PENDENTE: estender orbit/calendario.py para sabado (18:00->19:00); confirmar horario real da Corujinha sabado (21:00) e se a coleta cobre; testar; atualizar runtime/SHA256SUMS se mexer em runtime/.
6. Sorteios cobertos por uma fonte so e divergencias em aberto: revisar.
7. orbit.yml ainda roda painel2.py antes do dashboard.py (redundante; alterar o workflow exige permissao 'workflow').
8. Decisao do titular: painel privado ou com link publico.

9. Duplicacao em observations: reingestao repetida da mesma fonte (raw_id novo por run). Evidencia 19/12 19:00: cada posicao aparece 14x (13 PIXNOBICHO + 1 RESULTADO_FACIL); 19/12 09:00 PIXNOBICHO 90 / RESULTADO_FACIL 10 (~20x por posicao). Total observations 2180 para 116 sorteios completos. Causa provavel: UNIQUE(raw_id,banca,draw_date,draw_time,position) permite reinsercao quando raw_id muda.
   - [2026-12-21 08:08] [tag=inv-9-20261221] ESTADO: INVESTIGADA -- duplicacao confirmada; falta definir dedup por (banca,draw_date,draw_time,position,milhar) ou hash de conteudo; decidir tratamento dos dados existentes respeitando append-only.

10. ESTADO.md declara H1 com 2 aguardando, mas query em lab.db mostra 3 preds LIVE gap_v1 G1 k=3 sem outcome (12/12 18:00, 16/12 18:00, 19/12 21:00).
   - [2026-12-21 08:08] [tag=inv-10-20261221] ESTADO: INVESTIGADA -- divergencia confirmada; verificar contagem em orbit/estado.py e regenerar ESTADO.md.
