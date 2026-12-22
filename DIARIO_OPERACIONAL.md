# Diario operacional — PT-RIO ORBIT

Este arquivo e a memoria cronologica compartilhada do projeto. Toda IA, pessoa ou automacao que investigar ou alterar o repositorio deve acrescentar uma entrada. Nao substitui CHANGELOG.md (mudancas versionadas) nem PENDENCIAS.md (controle de trabalho aberto).

## Regras do diario
- Horario padrao: America/Sao_Paulo; registrar UTC quando vier de GitHub Actions.
- Identificar agente/IA pelo nome informado. Se nao for conhecido, usar "IA nao identificada"; nunca inventar autoria.
- Separar evidencia observada, hipotese, alteracao e teste.
- Informar arquivos, commit/PR/run, comandos/testes e resultado.
- Nao apagar entradas antigas; corrigir por adendo datado.
- Uma pendencia so pode ser encerrada com causa, correcao e teste reproduzivel. "Verificada" ou "analisada" nao significa resolvida.
- Nao registrar tokens, senhas, IDs privados de chat ou URLs secretas.

## 2026-12-21 — Auditoria inicial de rastreabilidade e Telegram
**Agente:** ChatGPT (GPT-6)  
**Base examinada:** main, commit 6ccf6182e2b299129ecfc1c210b99323f790b191 (merge PR #9; sincronizacao do alvo G1/G5).  
**Evidencia de operacao:** GitHub Actions run 50832866961, commit 0766b0131ab8c88a053bceadd7deb1344a8a2a3d, log consultado pelo usuario no Termux.

### Observacoes confirmadas
- A coleta reportou 4 arquivos salvos, 2 bloqueados e 0 erros; banco indicou 118 sorteios completos e ultimo 11:00. A pagina de horarios reportou 09:00, 11:00, 14:00, 16:00, 18:00 e 21:00.
- O HTML do painel foi gerado no runner, mas a etapa Gerar HTML (painel + critica) esta com continue-on-error: true; comandos internos tambem capturam falhas. O sucesso geral do workflow nao comprova que cada artefato foi gerado/publicado/enviado.
- O ping Healthchecks falhou nessa execucao, mas o step nao derrubou o workflow.
- ESTADO.md consultado registra 118 sorteios completos, ultimo 11:00 e integridade dos dois bancos OK.
- orbit/menu_telegram.py registra 28 comandos via setMyCommands, mas a lista nao inclui sistema.
- orbit/poller_local.py e orbit/tg_comandos.py possuem tratamento para /sistema; PASSAGEM_IA.md documenta /sistema como comando Telegram.
- Portanto, a funcao /sistema existe no codigo consultado, mas o comando nao aparece na lista publicada pelo menu_telegram.py. Nao foi feita chamada autenticada ao Telegram para confirmar o menu em producao.
- A geracao/envio real do PDF /sistema e a atualidade de seu conteudo ainda precisam de validacao ponta a ponta.

### Acoes desta rodada
- Criacao do diario e protocolo de governanca multi-IA.
- Abertura/registro das pendencias de rastreabilidade, menu Telegram e verificacao do PDF do sistema.
- Nenhuma alteracao em data/, runtime/ ou segredos.
- Nenhuma pendencia funcional declarada resolvida nesta auditoria.

### Proximas verificacoes obrigatorias
1. Atualizar o menu Telegram para listar /sistema e comprovar a execucao de setMyCommands.
2. Verificar se /sistema gera o PDF a partir do HEAD atual, se o arquivo e enviado e se inclui os documentos operacionais atualizados.
3. Fazer o workflow falhar ou emitir status explicito quando painel, critica, PDF, graficos ou Telegram falharem.
4. Reconciliar cada item aberto de PENDENCIAS.md, mantendo evidencias e sem fechar por mera inspecao.

## 2026-12-21 — Ajuste do menu Telegram /sistema
**Agente:** ChatGPT (GPT-6)  
**Arquivo:** orbit/menu_telegram.py  
**Base:** codigo consultado na main; commit da alteracao ccbc90399de1a21b325d515fe671f92af5f47b73.

- Confirmado que /sistema existe no poller_local.py e em tg_comandos.py e que orbit/pdf_sistema.py gera o PDF a partir do inventario Git, incluindo documentos operacionais versionados.
- Identificada omissao: COMANDOS de menu_telegram.py nao listava sistema.
- Alteracao: incluido comando sistema com descricao do PDF de passagem de servico.
- Teste: inspecao estatica do ponto de insercao e confirmacao do commit remoto. Nao foi possivel comprovar setMyCommands no Telegram nesta rodada; depende de execucao autenticada do workflow/poller.
- Estado: CORRIGIDO NO CODIGO; PUBLICACAO DO MENU E ENVIO REAL DO PDF AINDA PENDENTES.


## 2026-12-21 — Integração operacional v1
Branch `feat/integracao-sistema-v1`: correções de falha fechada do painel, manifesto de dependências e commit, PDF com os HTMLs oficiais, entrega documental mais curta no Telegram, diagnóstico `/integracao` e contrato de passagem entre IAs. Nenhuma exclusão de arquivo ou alteração dos bancos históricos. Aguardar CI e validação operacional de ponta a ponta.

- Complemento: centralizado o catálogo de comandos e botões dos dois caminhos Telegram; incluído diagnóstico de referências estáticas sem remoção automática de arquivos.


## 2026-12-22 — Retirada da integração de mensageria
**Agente:** ChatGPT (GPT-6)  
**Decisão:** solicitação expressa do titular após falhas recorrentes. A operação deve ficar limitada a Termux, GitHub e apoio do ChatGPT.

- Remover bot, poller, dispatcher, catálogo/menu de comandos, envio de mensagens e workflows de notificação.
- Remover do menu Termux os comandos que encaminhavam ações para mensageria; incluir abertura local do painel oficial.
- Preservar bancos, resultados, previsões, arquivos brutos e histórico documental.
- Manter GitHub Actions para coleta/validação e CI, sem qualquer segredo ou chamada de mensageria.
- CI concluída com sucesso no PR #48, posteriormente integrado à main. A abertura local no Termux ainda precisa ser conferida. A limpeza de segredos antigos foi cancelada: o titular determinou preservar os nomes e valores no armazenamento seguro para eventual reimplementação.


## 2026-12-22 — Palpites posicionais, filtros cronológicos e referência Telegram
**Agente:** ChatGPT (GPT-6)

- Causa confirmada da ausência de G2–G5: a main anterior ainda usava G1/G5 legado; a implementação posicional estava em PR #45, ainda não integrada.
- Portada a implementação X5 para uma branch atual baseada na main pós-PR #48; motor novo `runtime/ptrio_lab_x5.py`, hash registrado em `runtime/SHA256SUMS`.
- Rotina automática passa a fazer backfill walk-forward, pontuação, verificação e forecast LIVE G2–G5 para horários futuros válidos.
- Painel passa a exibir G1, G2, G3, G4, G5 e X5, até três estratégias não aleatórias por alvo/horário, com dados de desempenho histórico quando disponíveis.
- Concorrência entre bichos: filtros de posição do prêmio, horário/apuração, dia da semana e dia do mês; sem dimensão banca e sem corte “até o sorteio”. Intervalo percentual cronológico de início/fim.
- Dias da semana por extenso; dias do mês em grade 01–31; limite de três horários selecionados simultaneamente.
- Telegram permanece suspenso temporariamente. Endpoints, nomes de segredos/variáveis e caminhos locais foram preservados em `docs/REFERENCIA_MENSAGERIA_SUSPENSA.md` e `EXTERNO.md`; valores secretos não foram copiados nem apagados.
- Nenhum arquivo em `data/` foi alterado nesta branch. No commit `a03a0f15`, PR Check, testes forenses e documentos CI passaram. Benchmark em snapshot somente leitura: 125 sorteios, 3.390 previsões, 1,355 s, verify=OK; SHA-256 do banco original antes/depois igual (`f6ffea2fb6e7e7724eecd76c93cd047f5209a73bb8b2ad42ee21c9cff26a12d8`).

- O verificador X5 passou a conferir vínculo linha↔cadeia, snapshot, prefixo temporal, corte e pontuação LIVE; teste de adulteração no payload detectou o erro esperado. Continua pendente reexecutar independentemente o algoritmo de previsão para cada linha histórica e avaliar seleção de estratégia em amostra futura.
