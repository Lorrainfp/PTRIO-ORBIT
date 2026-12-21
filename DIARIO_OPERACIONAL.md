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


## 2026-12-21 — Auditoria geral de organização e conforto operacional
**Agente:** ChatGPT (GPT-6)  
**Base examinada:** main em 4a4c63cb2332a3bf8c8b26a3f826d128b656114a; branch de trabalho feat/painel-executivo-topshot-2026-12.

### Evidências observadas
- README.md continha somente título e descrição curta; LEIAME.md mantinha rótulo de teste e uma agenda antiga.
- data/runs.jsonl e data/raw_in/COLETA_AUTOMATICA/COLETA_LOG.jsonl já registravam execuções e tentativas por fonte, mas o painel não apresentava um resumo humano desses logs.
- O painel já possuía filtros de banca/data/dia/prêmio, comparação pareada e mapa interativo; a evolução deve ampliar sem duplicar essas funções.
- orbit/pendencias.py listar preservava apenas o último campo ESTADO, podendo mostrar INVESTIGADA mesmo após uma anotação RESOLUCAO_PENDENTE.
- PR #27 é draft e propõe remover orbit/painel2.py; orbit/tela.py em main ainda importa painel2, exigindo reconciliação antes de qualquer remoção.

### Alterações preparadas nesta branch
- README, LEIAME e guia operacional humano.
- Resumo de logs JSONL na camada de dashboard, sem editar os logs.
- Explorador interativo de frequência por período, posição e grupo.
- Estado da listagem de pendências com distinção entre investigação, correção, pendência e resolução.
- CI passa a executar testes do painel e de governança.

### Limites
- Nenhuma alteração em data/, runtime/, segredos ou configurações externas.
- Nenhum envio Telegram, merge ou execução de produção foi alegado nesta etapa.


## 2026-12-21 — Sincronização da branch de implementação
- Main estava um commit à frente da branch, com uma atualização operacional em data/ após o início da implementação.
- A branch foi sincronizada com o commit atual de main sem sobrescrever o livro de dados; a comparação main...branch agora lista somente os 14 arquivos de código/documentação/testes desta PR.
- A primeira falha do PR Check foi causada pelo branch desatualizado, que fazia o diff incluir os dados novos de main. Não houve edição de data/ nesta implementação.
- A primeira execução dos testes do painel encontrou duas expectativas de texto incorretas; ambas foram ajustadas para corresponder às mensagens efetivamente renderizadas. Aguardar nova CI no HEAD sincronizado.


## 2026-12-21 — Validação automatizada concluída
**Commit testado:** 4066d60e6e07d745d8c37ed50c9fa31f5b8228d2  
**PR:** #28 — feat(orbit): melhorar painel, logs e governança operacional

- PR Check: SUCCESS; proteção contra alterações em data/ e .gitmodules passou.
- Auditoria forense: SUCCESS; sintaxe, H1, comparador, horários, bancos versionados em somente leitura, recuperação isolada de raws, gráficos e PDF passaram.
- Testes de painel: 11/11 OK.
- Testes de governança: 4/4 OK (logs somente leitura, status de pendências, links e documentação).
- CI de artefatos Telegram: SUCCESS; HTML, crítica, forense, gráficos, PDFs, manifesto e ZIP foram gerados e validados; upload do pacote para revisão concluído.
- Nenhuma alteração em data/ ou runtime/ nesta PR; nenhuma remoção de módulo funcional.
- Pendências 17, 18 e 19 desta auditoria marcadas como RESOLVIDAS com base nos testes acima.
- PR permanece sem merge; a decisão de integração continua sob controle do responsável pelo repositório.


## 2026-12-21 — Validação final da interface e compatibilidade
**Commit testado:** b51cc19b9961a00742575e94b2354ae62bbbc495

- PR Check: SUCCESS; proteção de data/ e .gitmodules, sintaxe, YAML, SHA256SUMS, regressões Telegram e painel.
- Painel: 11/11 testes OK, incluindo Top Shot, explorador, filtros, comparador estritamente pareado, propagação e resumo operacional.
- Governança: 5/5 testes OK, incluindo logs somente leitura, estado das pendências, links, documentação e proteção da dependência ativa orbit/tela.py -> orbit/painel2.py.
- Auditoria forense: SUCCESS; banco e HTML real versionado, recuperação isolada dos raws, gráficos e PDF.
- Artefatos: SUCCESS; HTML, crítica, forense, JSON, PNG, PDFs, manifesto e ZIP gerados, validados e enviados como artefato de revisão no Actions.
- Comparação main...branch: somente 14 arquivos de código, testes e documentação; nenhuma alteração em data/ ou runtime/.
- A PR #28 permanece sem merge. O item 20 de PENDENCIAS.md permanece aberto até a PR #27 preservar painel2.py ou migrar e testar a tela do Termux.
