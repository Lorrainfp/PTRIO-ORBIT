# Pendencias abertas (uma por rodada)
Historico das rodadas: CHANGELOG.md. Versoes antigas deste arquivo: git log.

1. [CANCELADA EM 22/12/2026 — entrega por mensageria retirada] Conferir que a nuvem enviou o painel novo (0046).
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
13. [CANCELADA — Telegram suspenso] Menu Telegram e publicação de /sistema não fazem parte da operação atual; manter apenas a referência histórica. Commit ccbc90399de1a21b325d515fe671f92af5f47b73 incluiu sistema em COMANDOS de orbit/menu_telegram.py. Criterio de encerramento: execucao autenticada de setMyCommands e confirmacao de que /sistema aparece no menu do bot.
14. **PDF consolidado não validado visualmente no Android.** Estado: ABERTA. Validar geração, conteúdo, hash e abertura local do PDF; qualquer entrega por mensageria está cancelada.
15. **Etapas essenciais podem falhar sem falhar o workflow.** Estado: ABERTA. Revisar geração de crítica/painel, gráficos/PDF e ping Healthchecks; referências antigas a comandos Telegram foram removidas do escopo ativo. Critério: status explícito por artefato e falha visível para etapas obrigatórias, com teste de falha controlada.
16. **Auditoria de dados/horarios da run 50832866961.** Estado: ANALISADA, nao resolvida. Log: 4 arquivos salvos, 2 bloqueados, 0 erros; 118 sorteios completos; ultimo resultado 11:00; pagina listou 09:00, 11:00, 14:00, 16:00, 18:00, 21:00. A coleta ocorreu as 12:22 BRT, portanto slots posteriores ainda eram futuros. Criterio: conferir execucoes posteriores e resultados coletados; nao confundir agenda com resultado publicado.

## Registro histórico — reconciliação Termux e mensageria (2026-12-22; supersedido pela decisão abaixo)

17. [CANCELADA EM 22/12/2026] Integrar a linha local `validar-telegram-0050` e comprovar a entrega por mensageria. A arquitetura foi simplificada por decisão do titular; painel local e fluxo GitHub serão homologados separadamente.

   **Decisao de preservacao**
   - Preservar os commits locais de entrega individual, catalogo unico, arvore compartilhada e controle de intervalo entre anexos, incluindo os commits listados na auditoria do titular: `ea33490`, `7419593`, `54e28f0`, `3b715cc`, `124453b`, `9d23c46`, `a66e610`, `bbc1d79`, `7616ea1`, `fa8b6e5`, `c89557e`, `f3d7f32`, `ec814f4`, `efa94d6`, `4098573`, `9a53177`, `16bd00e`, `248de95`, `a8efd5e`, `7de071a`, `f19e3f1`, `1154eb2`, `c08953f`, `f915376`, `818e357`, `06938be`, `dc15347`, `d514193`, `b63f9c6`, `b09891c`, `0efd924`.
   - [SUPERSEDIDO EM 22/12/2026] Os arquivos de catálogo/integração de mensageria foram removidos por decisão expressa do titular; o histórico permanece recuperável pelo Git.
   - Reconciliar os 42 commits exclusivos do celular com os 9 commits exclusivos da `origin/main`; nao usar `reset --hard`, force-push ou pull automatico enquanto houver divergencia/alteracoes locais.
   - Manter as melhorias ja presentes na main, inclusive filtros de calendario e centralizacao de acesso, e portar as mudancas locais compativeis por conjuntos logicos, com testes.

   **Plano de integracao**
   1. Criar snapshot/backup verificavel da branch local, tres arquivos modificados e backups existentes; registrar HEAD, merge-base, contagens ahead/behind e hashes.
   2. Comparar os commits e agrupa-los por funcionalidade; reconciliar com os commits remotos. Resolver conflitos arquivo a arquivo, preservando historico e dados.
   3. Consolidar um unico contrato de comandos: `/orbit` abre a central; `act:cat:painel` executa a acao de painel e nao e encaminhado como comando generico para workflow; demais acoes continuam roteadas conforme o catalogo.
   4. Unificar o painel: `orbit/dashboard.py` gera o HTML institucional; `orbit/painel_inst.py` permanece como motor/renderizador integrado; `site/index.html` e a unica saida oficial. Remover do menu operacional chamadas/atalhos para telas antigas, sem apagar arquivos legados ate auditoria de dependencias.
   5. Manter entrega individual de documentos, sem ZIP, com intervalo entre anexos, mesma lista/catalogo e mesma ordem no Termux e Telegram.
   6. Corrigir atualizacao Termux para bloquear com mensagem clara quando houver alteracoes locais ou branches divergentes; somente fast-forward limpo deve ser automatico.
   7. Rodar testes unitarios, sintaxe, testes de catalogo/roteamento, geracao do painel, verificacao de artefatos e regressao de entrega individual. Publicar em PR e exigir CI verde antes de merge.

   **Validacao obrigatoria do painel e disponibilidade online**
   - Gerar o painel a partir do mesmo HEAD/codigo que sera publicado; exigir `site/index.html` existente, nao vazio, HTML valido e marcador `name="ptrio-panel-engine" content="painel_inst"`.
   - Registrar SHA-256, tamanho, commit de origem e horario da geracao.
   - Confirmar que o arquivo gerado foi efetivamente publicado no destino online configurado; fazer requisicao HTTP(S) ao URL de producao, validar status HTTP, conteudo/identificador de versao e comparar o hash do artefato quando a infraestrutura permitir.
   - Confirmar que o Telegram recebeu o mesmo artefato por resposta de sucesso da API e comparar tamanho/hash do arquivo enviado com o gerado.
   - Testar tambem abertura local no Android por `termux-open` e acesso remoto no navegador. Um workflow Actions com conclusao `success`, por si so, nao comprova que o painel esta online nem que o Telegram recebeu o arquivo.
   - Se o destino online for tunnel temporario (Cloudflare Quick Tunnel), registrar que o endereco pode mudar e validar o tunnel ativo; nao declarar disponibilidade permanente com base em URL antiga.
   - Na consulta desta rodada, a run #107 do Actions terminou com `success` no commit `51a48624`; isso nao comprova publicacao/acesso online do painel. O repositorio informa Pages desabilitado (`has_pages=false`); o destino real de publicacao/tunnel ainda precisa ser identificado e testado.

   **Criterio de encerramento**
   - Reconciliacao integrada e revisada, sem perda de commits/alteracoes locais/dados.
   - CI verde e testes de regressao aprovados.
   - Um unico painel oficial abre no Termux e e entregue pelo Telegram.
   - URL online responde com o HTML da mesma versao gerada; SHA/versao registrados.
   - Log confirma envio Telegram bem-sucedido do mesmo HTML.
   - Teste de falha controlada demonstra que erro de geracao/publicacao/envio fica visivel e nao e reportado como sucesso.

   **Estado histórico:** SUPERSEDIDO. A entrega por mensageria foi retirada. A disponibilidade do painel deve ser validada pela abertura local no Termux e pela publicação online, se configurada.



## Decisão operacional — 22/12/2026: mensageria retirada

O titular decidiu suspender a integração Telegram por recorrência de falhas. A partir desta alteração, a operação é exclusivamente pelo Termux, GitHub Actions e apoio do ChatGPT.

- Removidos do caminho ativo: bot, poller local, dispatcher, catálogo/menu de comandos, envio de mensagens/arquivos, registro de comandos e workflows de notificação.
- Removidos comandos de Telegram do menu Termux e inputs correspondentes do workflow.
- Preservados bancos, resultados, previsões, capturas brutas e registros históricos.
- O painel passa a ser aberto localmente pelo Termux; CI e pacote documental permanecem no GitHub.
- Não reativar mensageria sem nova decisão expressa do titular e nova homologação ponta a ponta.


## Atualização de escopo — painel e mensageria (22/12/2026)

### Painel: implementação em andamento
- Restaurar e homologar os alvos posicionais G1, G2, G3, G4 e G5, mantendo X5 como agregado dos cinco prêmios.
- Palpites de hoje: três estratégias não aleatórias por alvo e horário, apenas com previsões LIVE existentes. G2–G5 dependem do replay posicional e do banco `data/lab/x5_replay.db`, atualizado pelo ciclo automático.
- Concorrência entre bichos: exatamente dois grupos por comparação; filtros de posição, horário/apuração, dia da semana e dia do mês.
- Remover “bancas” e “até o sorteio”; o intervalo histórico deve ter início e fim percentuais cronológicos independentes (ex.: 20%–100%).
- Horários são apurações; mostrar apenas horários com observações válidas, no máximo três simultâneos. Dias da semana por extenso; dias do mês em grade 01–31.
- Não alterar `data/` neste PR. Homologar em base de teste e deixar o ciclo automático persistir os dados conforme seu contrato.

### Mensageria: decisão vigente
- Telegram suspenso temporariamente. Não implementar nem ativar bot, comandos, poller, dispatcher, callbacks ou envio de arquivos.
- Não apagar os nomes dos segredos nem os endpoints de referência; manter os valores existentes no armazenamento seguro. Nenhum valor secreto deve ser copiado para arquivos ou chat.
- Referências: `docs/REFERENCIA_MENSAGERIA_SUSPENSA.md` e `EXTERNO.md`.


## Resultado de homologação do PR #49 — 22/12/2026

- PR Check: aprovado.
- Testes forenses: aprovados, incluindo teste de horários, HTMLs/bancos versionados em somente leitura, recuperação isolada de raws e atualização de gráficos/PDF.
- Documentos CI: aprovado; pacote oficial gerado, validado e publicado como artefato de CI.
- Benchmark X5 em cópia isolada do banco oficial: 125 sorteios completos, 3.390 previsões posicionais, 1,355 s, verificação OK.
- SHA-256 do banco original antes/depois: `f6ffea2fb6e7e7724eecd76c93cd047f5209a73bb8b2ad42ee21c9cff26a12d8`; nenhuma alteração em `data/` no PR.
- PR #49 permanece aberto em draft; nenhuma integração à main foi feita.
- Pendências antes do merge: revisão humana; reexecução independente do algoritmo de previsão para cada linha histórica; validação temporal fora da amostra para a escolha das três estratégias; homologação local no Termux depois do merge.


## Nova auditoria — calendário histórico e grupo zero (22/12/2026)

18. **Reconstrução integral do calendário e cobertura 1º–5º.** Estado: IMPLEMENTAÇÃO EM REVISÃO; auditoria real pendente no Termux. O módulo `orbit/calendario_historico.py` usa o arquivo mensal externo por data, compara cada horário esperado com as cinco posições válidas do banco e separa dias sem extração de sorteios ausentes. Não presume feriado quando a referência apenas não mostra resultado. A Federal é referência de grade e não entra como apuração própria PT-RIO. Relatórios em `site/calendario_historico.json/.csv`; cache em `reports/calendario_referencia/`; nenhum arquivo em `data/` é alterado. Critério: executar no banco real, revisar todos os meses/avisos, dias sem referência, slots ausentes/incompletos/inesperados e confirmar cobertura das cinco posições.

19. **Origem das linhas de grupo zero.** Estado: IMPLEMENTAÇÃO EM REVISÃO; causa raiz local ainda depende do relatório Termux. O grupo de cada milhar é derivado (0000 = grupo 25) e cada linha zero é cruzada com a página diária, horário e posição. A própria referência é validada contra a milhar. Se a página confirmar 0000/25 ou a mesma milhar com outro grupo, registra divergência confirmada; só classifica 0000-0 como placeholder candidato quando a seção/horário existe e a página não publica resultado naquela posição. Página indisponível ou seção não reconhecida mantém o caso ambíguo. A cobertura também detecta duplicatas idênticas e posições extras fora do 1º ao 5º. Não corrigir, apagar ou preencher dados automaticamente.

20. **Indicador duplo de tendência/ocorrência.** Estado: IMPLEMENTADO EM REVISÃO; validação real pendente. O gráfico azul filtrável agora mostra, para cada grupo, seta ↑/→/↓ da curva completa e indicador separado 🔴 ON / ⚪ OFF. O modelo candidato usa 50% taxa cumulativa, 30% média de 50 e 20% janela recente. O walk-forward compara Brier contra chance, cumulativa, média, recente, atraso, momentum, aceleração, volatilidade e persistência, com bootstrap em blocos de cinco e correção FDR de 5% entre os 25 grupos. O atraso e as demais métricas alternativas não entram isoladamente no modelo combinado. Todos os filtros e o intervalo cronológico 0–100% recalculam barras, seta, diagnóstico e indicador sobre o mesmo recorte. O ON só aparece se todas as comparações forem superadas, houver pelo menos 50 previsões fora da amostra, 8 ocorrências e 8 ausências e a estimativa superar a base em mais de 1 p.p. Ainda depende da execução e revisão no banco real do Termux; não declarar ganho preditivo homologado antes disso.


## Inventário de continuidade

A lista consolidada de frentes, PRs antigas, itens portados, itens pendentes e regras de segurança está em `docs/CONTINUIDADE_ORBIT.md`. Antes de reabrir uma implementação antiga, conferir o estado atual das PRs e a decisão de suspensão do Telegram. Backlog canônico: issue #46.


## 2026-12-22 — Auditoria de impacto e engenharia de rastreabilidade

- Relatório: docs/RELATORIO_IMPACTO_QUARENTENA_E_OPERACAO.md; separa impacto em disponibilidade, atualização, integridade, calendário, placeholders, duplicatas e replay.
- Vista explodida: docs/ENGENHARIA_RASTREABILIDADE.md e orbit/mapa_engenharia.py; inventário, conexões e simulação lógica integrados ao painel único.
- Permanecem pendentes: recontar/reconciliar cada registro da quarentena no snapshot oficial; replay oficial no Termux; reprodução dos estudos históricos e OOS; calendário por ano/dia/horário com fontes independentes; testes 0000 por parser/fonte; publicação pública sanitizada e verificação HTTP.
- Nenhum arquivo em data/, raw, banco, resultado ou previsão foi alterado; sem merge/deploy.

- Auditoria somente leitura da quarentena disponível em orbit/auditoria_quarentena.py; executar no Termux sobre o snapshot oficial e anexar JSON/CSV/hash para concluir a reconciliação linha a linha. O script não altera data/.
