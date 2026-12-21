# Pendencias abertas (uma por rodada)
Historico das rodadas: CHANGELOG.md. Versoes antigas deste arquivo: git log.

1. Conferir que a nuvem enviou o painel novo (0046).
   - [2026-12-21 08:19] [tag=inv-1-20261221] ESTADO: INVESTIGADA -- 0046 (85321a4) troca orbit.sh->dashboard.py+tg.py painel; ea8dbfa (07:31:08) rodou depois; painel.html 07:48 29769B = site/index.html 29769B (sha 30102832d16a vs 8e8bb9599430, mesmo=False); poller.log menciona painel.html apos 07:31 = False.
   - [2026-12-21 08:19] [tag=pend-1-20261221] RESOLUCAO_PENDENTE: log do poller nao confirma download apos 07:31 (has_after=False) ou hash diverge (same=False). Verificar Actions log do ea8dbfa (step orbit.sh -> tg.py painel) e/ou reenviar o painel manualmente via Telegram para confirmar.
2. healthchecks.io: criar o check e o segredo HEALTHCHECKS_PING_URL (ver EXTERNO.md).
   - [2026-12-21 08:41] [tag=inv-2-20261221] Na execucao PT-RIO Actions #50792786139, a rotina terminou success, mas o passo Ping healthchecks (sucesso) registrou falha. Confirmar URL/segredo e conectividade; sucesso da rotina nao esta chegando ao vigia.
3. Gatilho externo 1x por hora, atento aos minutos do Actions (ver EXTERNO.md).
   - [2026-12-21 11:29] [tag=inv-3-20261221] Historico Actions consultado: ultima rotina PT-RIO schedule em 08:41 (Brasilia); nao havia nova execucao ate 11:29, apesar da agenda de 20 min. Gatilho externo do EXTERNO.md nao confirmado ativo. O cron GitHub nao deve ser tratado como relogio garantido.
4. 30 palpites antigos sem resultado (12/12 18:00, 16/12 18:00, 19/12 21:00): confirmar se houve sorteio; nao preencher a mao.
   - [2026-12-21 08:05] [tag=inv-4-20261221] ESTADO: INVESTIGADA -- em 21/12/2026: causa raiz confirmada. (a) 12/12 18:00 sabado: PTN real gravado em data.db como 19:00, pos.1 7757 grupo 15; previsao LIVE criada no slot nominal 18:00; match draw_slot<->draw_time nao ocorre. (b) 16/12 18:00 quarta: orbit/calendario.py confirma sem PTN; zero observacoes 18:00 e 19:00 no data.db. (c) 19/12 21:00 sabado Corujinha: zero observacoes 21:00 no data.db (PTN 19:00 existe, grupo 24). Total: 3 slots x 10 preds LIVE = 30 palpites sem outcome; H1 gap_v1 G1 k=3 tem 3 pendentes, nao 2.
   - [2026-12-21 08:05] [tag=pend-4-20261221] RESOLUCAO_PENDENTE: decidir void versus realocar 19:00->18:00 no match; implementar rotina de void; regenerar ESTADO.md via orbit/estado.py. Nao editar data/.
   - [2026-12-21 08:41] [tag=nota-4-20261221] implicacao do res-10: 12/12 18:00 e pre-hipotese (created_at 12/12 17:14 < HIPOTESE 13/12 22:04) -> fora da coorte H1. Continua pendente no sentido amplo do item 4 (30 palpites LIVE sem outcome = 3 slots x 10). Mas para a H1 especifica, apenas 16/12 18:00 e 19/12 21:00 sao pendentes reais. Void/realocacao de 12/12 afeta o historico geral, nao o n da H1.
5. Calendario: 16/12 foi quarta, sem 18:00; revisar tambem os horarios de sabado em orbit/calendario.py.
   - [2026-12-21 08:05] [tag=inv-5-20261221] ESTADO: INVESTIGADA -- orbit/calendario.py existe() so bloqueia quarta 18:00. Sabado 18:00 nominal nao corresponde (PTN real 19:00). Sabado 21:00 (Corujinha) sem observacao em 19/12: confirmar horario de coleta. Estender regra para sabado e testar.
   - [2026-12-21 08:08] [tag=pend-5-20261221] RESOLUCAO_PENDENTE: estender orbit/calendario.py para sabado (18:00->19:00); confirmar horario real da Corujinha sabado (21:00) e se a coleta cobre; testar; atualizar runtime/SHA256SUMS se mexer em runtime/.
   - [2026-12-21 08:49] [tag=res-5-20261221] ESTADO: RESOLVIDA -- orbit/calendario.py agora bloqueia 18:00 em sabado (weekday 5), igual a quarta (2). Sabado o PTN real acontece ~18h20-19h30 e data.db grava 19:00 (12/12 e 19/12 confirmam); 18:00 nominal nunca casava. Teste real (14 casos): 12/12 18:00->1, 12/12 19:00->0, 12/12 21:00->0, 16/12 18:00->1, 16/12 21:00->0, 19/12 18:00->1, 19/12 19:00->0, 19/12 21:00->0, 14/12 18:00->0, 15/12 18:00->0, 18/12 18:00->0, 25/12 18:00->1, 24/12 21:00->1, 26/12 21:00->1. 19:00 continua permitido (core.SLOTS via ptrio_ciclo_cal.py). Nota de risco: se a pagina do PixNoBicho em sabado retornar apenas '18:00' (sem '19:00'), o loop de orbit.sh nao tenta 19:00 e perde PTN de sabado — possivel remap em ptrio_horarios.py ou fallback em orbit.sh.
6. Sorteios cobertos por uma fonte so e divergencias em aberto: revisar.
   - [2026-12-21 08:11] [tag=inv-6-20261221] ESTADO: INVESTIGADA -- em 21/12/2026: (a) 47 de 116 sorteios tem 1 fonte: nov JB_PREMIADO (25) e RESULTADO_FACIL (2 dias) historicos; dez 16 PIXNOBICHO 14/16/21 com 25 obs cada (5x dup por posicao) porque RESULTADO_FACIL parou depois das 11h. (b) 170 divergencias OPEN: TODAS em 2026-12-20 (09/11/14/16h), todas em quarantine (170/170); episodio ja tratado no commit 0036 (anula 20/12 falso e libera sorteios reais). (c) schema divergences.status CHECK(status='OPEN') nao permite fechar; resolucao pratica e quarantine+anuladas; v_clean_results exclui obs em divergencia aberta quando nenhum lado e anulado.
   - [2026-12-21 08:11] [tag=pend-6-20261221] RESOLUCAO_PENDENTE: (a) documentar que 20/12 ja foi resolvido via quarantine+anuladas (0036); status='OPEN' e artefato de schema. (b) decisao sobre cobertura 1 fonte: tentar backfill de RESULTADO_FACIL em 16/12 (sumiu em 14/16/21) ou aceitar; nov JB_PREMIADO/RESULTADO_FACIL e historico.
7. orbit.yml ainda roda painel2.py antes do dashboard.py (redundante; alterar o workflow exige permissao 'workflow').
   - [2026-12-21 08:11] [tag=inv-7-20261221] ESTADO: INVESTIGADA -- orbit.yml linhas 97-98: painel2.py gera site/index.html+site/txt; dashboard.py gera site/index.html (sobrescreve). Confirmado redundante: so site/txt do painel2 sobrevive. Nao corrigivel por commit normal: alterar .github/workflows exige permissao 'workflow' no token GitHub. Impacto: so desperdicio de execucao.
   - [2026-12-21 08:11] [tag=pend-7-20261221] RESOLUCAO_PENDENTE: remover painel2.py de .github/workflows/orbit.yml (ou redirecionar saida); requer permissao 'workflow' no token. Nao urgente.
   - [2026-12-21 08:21] [tag=inv-7b-20261221] ESTADO: INVESTIGADA -- limpeza em 21/12/2026: orbit/painel2.py existe=False; runtime/ptrio_painel.py existe=False. Confirmado que painel2 so era referenciado em .github/workflows/orbit.yml:97 (workflow) e que site/txt nao e consumido por orbit/runtime/. dashboard.py fica como unico gerador de site/index.html.
   - [2026-12-21 08:21] [tag=res-7a-20261221] orbit/painel2.py removido; SHA256SUMS nao muda (arquivo fora de runtime/). Workflow linha 97 ainda referencia; remover exige permissao 'workflow' no GitHub.
   - [2026-12-21 08:24] [tag=corr-7b-20261221] CORRECAO 21/12/2026: orbit/painel2.py RESTAURADO porque tem 2 callers reais: orbit/menu.sh:30 (gera painel p/ Downloads) e orbit/tela.py:12 (import painel2). Nao e obsoleto. Apenas runtime/ptrio_painel.py foi removido (sem caller).
   - [2026-12-21 08:29] [tag=res-7b-20261221] ESTADO: RESOLVIDA -- workflow editado: linha 97 (painel2.py) removida; dashboard.py fica como unico gerador de site/index.html na nuvem. painel2.py permanece no repo para orbit/menu.sh:30 e orbit/tela.py:12. site/txt nao tinha consumidor; perda zero.
8. Decisao do titular: painel privado ou com link publico.

9. Duplicacao em observations: reingestao repetida da mesma fonte (raw_id novo por run). Evidencia 19/12 19:00: cada posicao aparece 14x (13 PIXNOBICHO + 1 RESULTADO_FACIL); 19/12 09:00 PIXNOBICHO 90 / RESULTADO_FACIL 10 (~20x por posicao). Total observations 2180 para 116 sorteios completos. Causa provavel: UNIQUE(raw_id,banca,draw_date,draw_time,position) permite reinsercao quando raw_id muda.
   - [2026-12-21 08:08] [tag=inv-9-20261221] ESTADO: INVESTIGADA -- duplicacao confirmada; falta definir dedup por (banca,draw_date,draw_time,position,milhar) ou hash de conteudo; decidir tratamento dos dados existentes respeitando append-only.

10. ESTADO.md declara H1 com 2 aguardando, mas query em lab.db mostra 3 preds LIVE gap_v1 G1 k=3 sem outcome (12/12 18:00, 16/12 18:00, 19/12 21:00).
   - [2026-12-21 08:08] [tag=inv-10-20261221] ESTADO: INVESTIGADA -- divergencia confirmada; verificar contagem em orbit/estado.py e regenerar ESTADO.md.
   - [2026-12-21 08:41] [tag=res-10-20261221] ESTADO: RESOLVIDA -- NAO E BUG: orbit/estado.py:15 filtra AND p.created_at>t1, onde t1=event_time da primeira HIPOTESE em lab_log (2026-12-13 22:04:39). A coorte H1 e definida por preds criadas depois da formalizacao da hipotese. 12/12 18:00 (created_at 2026-12-12 17:14:46) e pre-hipotese -> fora da H1 (nao conta em n nem em pendentes). 16/12 18:00 e 19/12 21:00 sao pos-hipotese -> 2 pendentes reais. H1 = 23 com outcome + 2 pendentes = n=25. Query simulando estado.py retorna 2. ESTADO.md esta correto.

11. runtime/ptrio_painel.py obsoleto (substituido por dashboard.py no orbit.sh em 0046): remover arquivo e linha correspondente em runtime/SHA256SUMS.
   - [2026-12-21 08:21] [tag=inv-11-20261221] ESTADO: INVESTIGADA -- em 21/12/2026: runtime/ptrio_painel.py existe=False; removido junto com linha do SHA256SUMS. Confirmado que nada em orbit/ ou .github/ o chama apos 0046.
   - [2026-12-21 08:25] [tag=res-11-20261221] ESTADO: RESOLVIDA -- runtime/ptrio_painel.py removido em commit 6f93694 junto com linha do SHA256SUMS (runtime/SHA256SUMS confere OK). Nenhum caller real restante: orbit/asof_audit.py:10 e so comentario; orbit/menu.sh:32 e so nome do arquivo de saida ptrio_painel.html (nao chama o script).


## 0049 — reconciliacao de estados e horarios (2026-12-21)

### Itens com correcao anterior comprovada — nao manter como falha atual
- Item 5 (calendario): bloqueio do slot nominal 18:00 na quarta e no sabado ja foi implementado. Esta rodada complementa a regra operacional: PTN nominal 18h no sabado e normalizado para 19:00 no extrator de horarios e no parser OJOGODOBICHO.
- Item 7 (workflow/painel2): resolvido na main atual; o workflow executa dashboard.py e painel2.py permanece para os usos locais. Nao reabrir como falha atual.
- Item 10 (H1 2 versus 3 pendentes): resolvido; a previsao de 12/12 18:00 e anterior a formalizacao da H1 e fica fora da coorte. H1 permanece 23 pontuadas + 2 pendentes = n=25.
- Item 11 (runtime/ptrio_painel.py): resolvido; arquivo e checksum foram removidos anteriormente.

### Itens que continuam genuinamente abertos
- Item 1: confirmar entrega do HTML atual ao Telegram; arquivo gerado nao comprova recebimento pelo usuario.
- Item 2: healthchecks ainda nao confirmado; exige ping valido no servico externo.
- Item 3: gatilho externo nao confirmado ativo.
- Item 4: 30 previsoes LIVE antigas sem outcome continuam sem reconciliacao. 12/12 18:00 e slot legado desalinhado com PTN 19:00; 16/12 18:00 nao existiu; 19/12 21:00 nao teve observacao. Nao preencher outcomes manualmente. A politica append-only de void/invalidação ainda precisa ser aplicada e testada.
- Item 6: cobertura de fonte unica continua como risco de qualidade. As 170 divergencias do episodio 20/12 foram isoladas em quarentena/anuladas no tratamento anterior; o contador OPEN do schema nao deve ser interpretado isoladamente como 170 divergencias atuais utilizaveis.
- Item 8: decisao de privacidade do painel continua com o titular.
- Item 9: duplicacao por reingestao esta confirmada; deduplicacao das novas coletas e reconciliacao historica continuam pendentes. Nenhum dado historico foi apagado nesta rodada.

### Regra de estado
VERIFICADA significa que a evidencia foi conferida; ANALISADA significa que a causa e o impacto foram avaliados; RESOLVIDA exige correcao aplicada e teste reproduzivel. Uma simples verificacao nao fecha uma pendencia.

- Complemento 0049: contador de divergencias do painel passa a considerar ativo apenas o par que ainda tenha ao menos uma observacao fora da quarentena. Pares com os dois lados isolados permanecem no historico append-only, mas deixam de gerar alerta atual. Contagem historica da quarentena continua visivel.

## Novas pendencias identificadas — auditoria multi-IA de 21/12/2026

12. **Rastreabilidade multi-IA ainda nao automatizada.** Estado: DOCUMENTACAO INICIAL CRIADA. DIARIO_OPERACIONAL.md e PROTOCOLO_IA.md foram adicionados; falta exigir/validar registro em PR/CI e definir autoria verificavel. Criterio de encerramento: PR/CI valida o registro e o fluxo e testado em uma alteracao real.
13. **Menu Telegram nao lista /sistema.** Estado: CORRIGIDA NO CODIGO; VALIDACAO DE PRODUCAO PENDENTE. Commit ccbc90399de1a21b325d515fe671f92af5f47b73 incluiu sistema em COMANDOS de orbit/menu_telegram.py. Criterio de encerramento: execucao autenticada de setMyCommands e confirmacao de que /sistema aparece no menu do bot.
14. **PDF /sistema nao validado ponta a ponta.** Estado: ABERTA. O codigo e documentado em PASSAGEM_IA.md e orbit/pdf_sistema.py existe, mas ainda nao foi comprovado que o PDF gerado usa HEAD atual, inclui DIARIO_OPERACIONAL.md/PROTOCOLO_IA.md/PENDENCIAS.md atualizados e chega ao chat. Criterio: gerar PDF, verificar conteudo/hash/data e confirmar envio real sem expor segredos.
15. **Etapas essenciais podem falhar sem falhar o workflow.** Estado: ABERTA. Em .github/workflows/orbit.yml, geracao de critica/painel, graficos/PDF e comandos Telegram usam continue-on-error e/ou capturam erros. Na run 50832866961 o ping Healthchecks falhou sem derrubar a rotina. Criterio: status explicito por artefato e falha visivel para etapas obrigatorias, com teste de falha controlada.
16. **Auditoria de dados/horarios da run 50832866961.** Estado: ANALISADA, nao resolvida. Log: 4 arquivos salvos, 2 bloqueados, 0 erros; 118 sorteios completos; ultimo resultado 11:00; pagina listou 09:00, 11:00, 14:00, 16:00, 18:00, 21:00. A coleta ocorreu as 12:22 BRT, portanto slots posteriores ainda eram futuros. Criterio: conferir execucoes posteriores e resultados coletados; nao confundir agenda com resultado publicado.



## Auditoria geral de organização e experiência humana — 21/12/2026
17. Resumo humano de logs ausente no painel. Evidência: registros existem em data/runs.jsonl e data/raw_in/COLETA_AUTOMATICA/COLETA_LOG.jsonl, mas não eram exibidos pelo renderer institucional.
   - [2026-12-21] [tag=auditoria-logs-0052] ESTADO: CORRIGIDA -- resumo de execução e última tentativa por fonte adicionado ao painel, com leitura somente e sem alterar JSONL.
   - [2026-12-21] [tag=auditoria-logs-ci-0052] ESTADO: RESOLVIDA -- PR Check, testes do painel, auditoria forense e build/validação dos artefatos passaram no commit 4066d60e6e07d745d8c37ed50c9fa31f5b8228d2.
18. Documentação de entrada insuficiente e guia operacional humano ausente. Evidência: README tinha somente título/descrição e LEIAME continha agenda antiga e rótulo de teste.
   - [2026-12-21] [tag=auditoria-docs-0052] ESTADO: CORRIGIDA -- README, LEIAME e guia operacional criados/revisados nesta branch.
   - [2026-12-21] [tag=auditoria-docs-ci-0052] ESTADO: RESOLVIDA -- teste de links documentais passou; pacote ZIP/PDF/HTML foi gerado e validado no GitHub Actions.
19. Listagem de pendências podia confundir INVESTIGADA com RESOLVIDA. Evidência: cmd_listar reportava o último ESTADO e ignorava RESOLUCAO_PENDENTE.
   - [2026-12-21] [tag=auditoria-pendencias-0052] ESTADO: CORRIGIDA -- listagem agora mostra PENDENTE quando há resolução pendente e só fecha em RESOLVIDA.
   - [2026-12-21] [tag=auditoria-pendencias-ci-0052] ESTADO: RESOLVIDA -- teste automatizado confirmou que INVESTIGADA + RESOLUCAO_PENDENTE aparece como PENDENTE e que somente ESTADO: RESOLVIDA fecha o item.


20. Revisar a PR #27 antes de qualquer merge: ela propõe remover orbit/painel2.py, mas orbit/tela.py importa painel2 e orbit/menu.sh oferece a tela textual no Termux. A remoção quebra um caminho ativo até que a interface seja migrada e testada.
   - [2026-12-21] [tag=auditoria-compatibilidade-painel2-0052] ESTADO: INVESTIGADA -- dependência confirmada no código atual da main e registrada em comentário na PR #27.
   - [2026-12-21] [tag=auditoria-compatibilidade-painel2-pendente] RESOLUCAO_PENDENTE: manter painel2.py ou migrar tela.py para um substituto funcional; adicionar teste de import/execução antes de remover.
