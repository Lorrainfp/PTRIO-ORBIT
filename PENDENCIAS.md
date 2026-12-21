# Pendencias abertas (uma por rodada)
Historico das rodadas: CHANGELOG.md. Versoes antigas deste arquivo: git log.

1. Conferir que a nuvem enviou o painel novo (0046).
   - [2026-12-21 08:19] [tag=inv-1-20261221] ESTADO: INVESTIGADA -- 0046 (85321a4) troca orbit.sh->dashboard.py+tg.py painel; ea8dbfa (07:31:08) rodou depois; painel.html 07:48 29769B = site/index.html 29769B (sha 30102832d16a vs 8e8bb9599430, mesmo=False); poller.log menciona painel.html apos 07:31 = False.
   - [2026-12-21 08:19] [tag=pend-1-20261221] RESOLUCAO_PENDENTE: log do poller nao confirma download apos 07:31 (has_after=False) ou hash diverge (same=False). Verificar Actions log do ea8dbfa (step orbit.sh -> tg.py painel) e/ou reenviar o painel manualmente via Telegram para confirmar.
2. healthchecks.io: criar o check e o segredo HEALTHCHECKS_PING_URL (ver EXTERNO.md).
3. Gatilho externo 1x por hora, atento aos minutos do Actions (ver EXTERNO.md).
4. 30 palpites antigos sem resultado (12/12 18:00, 16/12 18:00, 19/12 21:00): confirmar se houve sorteio; nao preencher a mao.
   - [2026-12-21 08:05] [tag=inv-4-20261221] ESTADO: INVESTIGADA -- em 21/12/2026: causa raiz confirmada. (a) 12/12 18:00 sabado: PTN real gravado em data.db como 19:00, pos.1 7757 grupo 15; previsao LIVE criada no slot nominal 18:00; match draw_slot<->draw_time nao ocorre. (b) 16/12 18:00 quarta: orbit/calendario.py confirma sem PTN; zero observacoes 18:00 e 19:00 no data.db. (c) 19/12 21:00 sabado Corujinha: zero observacoes 21:00 no data.db (PTN 19:00 existe, grupo 24). Total: 3 slots x 10 preds LIVE = 30 palpites sem outcome; H1 gap_v1 G1 k=3 tem 3 pendentes, nao 2.
   - [2026-12-21 08:05] [tag=pend-4-20261221] RESOLUCAO_PENDENTE: decidir void versus realocar 19:00->18:00 no match; implementar rotina de void; regenerar ESTADO.md via orbit/estado.py. Nao editar data/.
5. Calendario: 16/12 foi quarta, sem 18:00; revisar tambem os horarios de sabado em orbit/calendario.py.
   - [2026-12-21 08:05] [tag=inv-5-20261221] ESTADO: INVESTIGADA -- orbit/calendario.py existe() so bloqueia quarta 18:00. Sabado 18:00 nominal nao corresponde (PTN real 19:00). Sabado 21:00 (Corujinha) sem observacao em 19/12: confirmar horario de coleta. Estender regra para sabado e testar.
   - [2026-12-21 08:08] [tag=pend-5-20261221] RESOLUCAO_PENDENTE: estender orbit/calendario.py para sabado (18:00->19:00); confirmar horario real da Corujinha sabado (21:00) e se a coleta cobre; testar; atualizar runtime/SHA256SUMS se mexer em runtime/.
6. Sorteios cobertos por uma fonte so e divergencias em aberto: revisar.
   - [2026-12-21 08:11] [tag=inv-6-20261221] ESTADO: INVESTIGADA -- em 21/12/2026: (a) 47 de 116 sorteios tem 1 fonte: nov JB_PREMIADO (25) e RESULTADO_FACIL (2 dias) historicos; dez 16 PIXNOBICHO 14/16/21 com 25 obs cada (5x dup por posicao) porque RESULTADO_FACIL parou depois das 11h. (b) 170 divergencias OPEN: TODAS em 2026-12-20 (09/11/14/16h), todas em quarantine (170/170); episodio ja tratado no commit 0036 (anula 20/12 falso e libera sorteios reais). (c) schema divergences.status CHECK(status='OPEN') nao permite fechar; resolucao pratica e quarantine+anuladas; v_clean_results exclui obs em divergencia aberta quando nenhum lado e anulado.
   - [2026-12-21 08:11] [tag=pend-6-20261221] RESOLUCAO_PENDENTE: (a) documentar que 20/12 ja foi resolvido via quarantine+anuladas (0036); status='OPEN' e artefato de schema. (b) decisao sobre cobertura 1 fonte: tentar backfill de RESULTADO_FACIL em 16/12 (sumiu em 14/16/21) ou aceitar; nov JB_PREMIADO/RESULTADO_FACIL e historico.
7. orbit.yml ainda roda painel2.py antes do dashboard.py (redundante; alterar o workflow exige permissao 'workflow').
   - [2026-12-21 08:11] [tag=inv-7-20261221] ESTADO: INVESTIGADA -- orbit.yml linhas 97-98: painel2.py gera site/index.html+site/txt; dashboard.py gera site/index.html (sobrescreve). Confirmado redundante: so site/txt do painel2 sobrevive. Nao corrigivel por commit normal: alterar .github/workflows exige permissao 'workflow' no token GitHub. Impacto: so desperdicio de execucao.
   - [2026-12-21 08:11] [tag=pend-7-20261221] RESOLUCAO_PENDENTE: remover painel2.py de .github/workflows/orbit.yml (ou redirecionar saida); requer permissao 'workflow' no token. Nao urgente.
   - [2026-12-21 08:21] [tag=inv-7b-20261221] ESTADO: INVESTIGADA -- limpeza em 21/12/2026: orbit/painel2.py existe=False; runtime/ptrio_painel.py existe=False. Confirmado que painel2 so era referenciado em .github/workflows/orbit.yml:97 (workflow) e que site/txt nao e consumido por orbit/runtime/. dashboard.py fica como unico gerador de site/index.html.
   - [2026-12-21 08:21] [tag=res-7a-20261221] orbit/painel2.py removido; SHA256SUMS nao muda (arquivo fora de runtime/). Workflow linha 97 ainda referencia; remover exige permissao 'workflow' no GitHub.
   - [2026-12-21 08:24] [tag=corr-7b-20261221] CORRECAO 21/12/2026: orbit/painel2.py RESTAURADO porque tem 2 callers reais: orbit/menu.sh:30 (gera painel p/ Downloads) e orbit/tela.py:12 (import painel2). Nao e obsoleto. Apenas runtime/ptrio_painel.py foi removido (sem caller).
8. Decisao do titular: painel privado ou com link publico.

9. Duplicacao em observations: reingestao repetida da mesma fonte (raw_id novo por run). Evidencia 19/12 19:00: cada posicao aparece 14x (13 PIXNOBICHO + 1 RESULTADO_FACIL); 19/12 09:00 PIXNOBICHO 90 / RESULTADO_FACIL 10 (~20x por posicao). Total observations 2180 para 116 sorteios completos. Causa provavel: UNIQUE(raw_id,banca,draw_date,draw_time,position) permite reinsercao quando raw_id muda.
   - [2026-12-21 08:08] [tag=inv-9-20261221] ESTADO: INVESTIGADA -- duplicacao confirmada; falta definir dedup por (banca,draw_date,draw_time,position,milhar) ou hash de conteudo; decidir tratamento dos dados existentes respeitando append-only.

10. ESTADO.md declara H1 com 2 aguardando, mas query em lab.db mostra 3 preds LIVE gap_v1 G1 k=3 sem outcome (12/12 18:00, 16/12 18:00, 19/12 21:00).
   - [2026-12-21 08:08] [tag=inv-10-20261221] ESTADO: INVESTIGADA -- divergencia confirmada; verificar contagem em orbit/estado.py e regenerar ESTADO.md.

11. runtime/ptrio_painel.py obsoleto (substituido por dashboard.py no orbit.sh em 0046): remover arquivo e linha correspondente em runtime/SHA256SUMS.
   - [2026-12-21 08:21] [tag=inv-11-20261221] ESTADO: INVESTIGADA -- em 21/12/2026: runtime/ptrio_painel.py existe=False; removido junto com linha do SHA256SUMS. Confirmado que nada em orbit/ ou .github/ o chama apos 0046.
