# Dossiê de transferência — PT-RIO ORBIT

**Data de referência:** 23/12/2026  
**Finalidade:** permitir que outra IA continue o trabalho sem recomeçar o diagnóstico, sem perder decisões e sem confundir dados observados, tentativas de coleta e previsões.

## 1. Prioridade do titular

A maior dificuldade relatada é o painel integrado: arquitetura visual duplicada, filtros desorganizados, interações inconsistentes e falta de ligação clara entre o que o sistema coleta, o que o motor grava e o que o painel apresenta.

O titular não quer mais uma sequência de ideias, menus, cartões ou módulos antes de corrigir o que já existe. A prioridade é terminar o núcleo:

1. Painel único, integrado ao motor e aos dados reais.
2. Uma só navegação principal, sem menus duplicados.
3. Filtros coerentes, com nomes e dimensões corretos.
4. Visibilidade das tentativas de atualização mesmo quando ainda não há resultado.
5. Coerência entre painel, Termux e eventual interface Telegram.
6. Auditoria, documentação e transferência verificáveis.

Não apresentar protótipos como produto concluído. Não declarar publicação, impressão, teste ou integração sem evidência.

## 2. Estado operacional observado em 23/12/2026

### Última execução confirmada

- Workflow: PT-RIO ORBIT, execução 51319822570.
- Início: 23/12/2026 às 08:22, horário de Brasília.
- Resultado do workflow: sucesso.
- O estado versionado em ESTADO.md foi gerado às 08:22.
- Base limpa: 124 sorteios completos; último resultado completo no banco: 22/12/2026 às 21:00.
- H1 gap_v1 / G1 / k=3: n=32/250, 2 acertos, 7 aguardando, conforme ESTADO.md.

**Atenção:** sucesso do workflow significa que a execução terminou sem falha fatal; não significa que cada fonte respondeu ou que houve resultado novo.

### Tentativas de consulta da manhã

O COLETA_LOG.jsonl contém, para 23/12:

- PIXNOBICHO: página capturada às 08:22:26 BRT.
- OJOGODOBICHO: página capturada às 08:22:32 BRT.
- RESULTADO_FACIL: consulta pulada porque robots.txt estava indisponível. Não contornar a política do site.

A página capturada do PixNoBicho informava atualização às 08:18 e os horários divulgados para aquela quarta-feira: 09:20, 11:20, 14:20, 16:00 e 21:20. Naquela captura, esses horários ainda eram futuros. O banco limpo permanecia sem sorteio completo em 23/12.

A leitura correta é:
- última atualização da página: 08:18;
- última captura arquivada: 08:22;
- último resultado completo gravado: 22/12 às 21:00;
- horários de 23/12: grade divulgada, não resultados confirmados.

O painel deve mostrar essas três coisas separadamente. Não esconder uma tentativa só porque o resultado não existe. Não transformar previsão em resultado. Não preencher resultados manualmente.

## 3. Diagnóstico da arquitetura do painel

### Problema visual comprovado no HTML gerado

A rodada anterior criou sete abas de área de trabalho, mas manteve o menu lateral escuro com atalhos. Assim, o usuário via duas navegações concorrentes. A busca era apenas textual, e a regra de impressão expandia conteúdo oculto sem organizar o documento como relatório.

### Problema semântico dos filtros

No renderer atual:
- PT-RIO é a identificação de origem/sistema quando assim registrada em raw_sources.source_name; não assumir que ela equivale ao campo observations.banca, que pode estar vazio.
- draw_time é o horário operacional normalizado.
- source_name identifica a origem/sistema registrada no raw_sources; os sites coletores (PixNoBicho, OJogoDoBicho, Resultado Fácil) são rastreados separadamente no COLETA_LOG.
- modality é a classificação técnica PT/PTN.
- As apurações são outra dimensão: PPT, PTM, PT, PTV, PTN e COR/Corujinha, com exceções de calendário.

O painel havia apresentado horário como se fosse banca e não possuía uma dimensão de apuração nomeada. Isso explica parte da confusão. A correção deve manter as dimensões separadas e não chamar fonte de banca.

### Trabalho implementado na branch de correção

Branch: fix/painel-apuracoes-atualizacao-20261223.

- Nova camada de UX com uma única navegação superior; o menu lateral antigo é removido da página em execução.
- Busca contextual por blocos e áreas.
- Impressão com todas as áreas expandidas, controles de navegação ocultos e quebras de página.
- Classificação derivada de apuração por data e horário, sem reescrever bancos.
- Filtros por apuração/horário em frequência, coocorrência, previsões e calendário.
- Remoção do limite arbitrário de três horários simultâneos na coocorrência.
- Nova seção de tentativas: consulta às fontes, horário da captura, atualização informada pela página, grade divulgada e estado do banco.
- Testes para classificação de apurações e registro de tentativa sem resultado.

A classificação é derivada da grade e do calendário conhecidos. Deve ser validada contra as páginas reais e exceções; casos não reconhecidos precisam aparecer como NÃO IDENTIFICADA, nunca ser adivinhados.

## 4. Contratos que não podem ser quebrados

### Dados e proveniência
- Preservar data/raw_in/, data/store/data.db e data/lab/lab.db.
- Consultas de painel, relatórios e auditorias devem abrir bancos em modo somente leitura.
- Não editar resultados históricos à mão.
- Não apagar divergências, quarentenas ou evidências para fazer um teste passar.
- Distinguir captura da página, parsing, observação limpa, sorteio completo e pontuação.

### Estatística e comparação
- Comparações entre grupos são sempre pareadas: exatamente dois grupos por comparação.
- G1–G5 são as posições do 1º ao 5º prêmio.
- TODOS é o agregado das cinco posições, não um sexto prêmio.
- Separar LIVE de BACKTEST.
- Não usar dados posteriores ao corte de uma previsão histórica.
- Frequência, associação e coocorrência não são previsão nem vantagem demonstrada.

### Filtros
- Banca, apuração, horário, modalidade, fonte e período são dimensões diferentes.
- Filtros devem informar o universo e a amostra efetivamente usados.
- Não criar um filtro global fictício que não seja aplicado a todos os módulos.
- Não limitar arbitrariamente seleções múltiplas.
- A opção vazia deve ter significado explícito (normalmente, todos dentro daquele universo).

### Operação
- O workflow pode atrasar ou não executar no minuto nominal. Mostrar timestamp real de tentativa.
- Bloqueio por robots.txt é um estado explícito, não uma falha a esconder.
- Um resultado ausente deve continuar visível como aguardando/não identificado.
- Não chamar execução bem-sucedida de coleta completa quando uma fonte foi bloqueada.

## 5. Termux, GitHub e Telegram

- Entrada Termux: bash orbit/menu.sh.
- Painel local: python3 orbit/dashboard.py . site.
- Diagnóstico integrado: python3 orbit/integracao.py.
- Baixar a transferência: bash orbit/baixar_passagem_ia.sh.
- O script de transferência baixa o PDF do último workflow bem-sucedido correspondente ao commit atual de main e cria um ZIP do código e dados versionados. Se o artefato não corresponder ao main, ele para e pede uma nova execução; não entrega PDF antigo como se fosse atual.

### Telegram: estado a verificar, não presumir

A passagem operacional atualmente versionada informa que a integração Telegram foi retirada do caminho ativo. Há histórico documental de comandos como /sistema, mas isso não prova que bot, polling, comandos e envio estejam ativos hoje. Não afirmar que o Telegram está atualizado nem reativá-lo sem revisar o estado local, credenciais e autorização do titular.

O objetivo desejado pelo titular é que Termux e eventual Telegram consumam o mesmo serviço/dados, sem lógica divergente. A restauração deve ser feita por adaptador fino sobre o motor comum, sem duplicar regras de coleta, filtros ou apuração. Testar entrega real somente com autorização e sem expor tokens.

## 6. Limitação importante: cópia local do Termux

A IA que redigiu este dossiê não teve acesso direto ao diretório local ~/PTRIO-ORBIT do telefone. Portanto:
- não sobrescrever a pasta local;
- não executar git reset --hard;
- não fazer git pull que possa descartar ou misturar alterações;
- comparar git status, git branch -vv, git log --oneline --decorate -20 e git diff antes de sincronizar;
- preservar qualquer branch local divergente e os arquivos não versionados.

## 7. Procedimento para a próxima IA

1. Ler este documento, PASSAGEM_IA.md, docs/ARQUITETURA_INTEGRADA.md, ESTADO.md, PENDENCIAS.md, CHANGELOG.md e PROTOCOLO.md.
2. Inspecionar a branch de correção e o diff completo; não confiar apenas neste resumo.
3. Aguardar e examinar todos os checks do PR. Corrigir testes quebrados antes de pedir aprovação.
4. Gerar o painel com os bancos reais em ambiente de CI e verificar a estrutura final, IDs, scripts, filtros e links.
5. Conferir em navegador real: mobile, desktop, pesquisa, navegação, filtros, resultados vazios, estados parciais e impressão.
6. Validar a classificação das seis apurações em dias úteis, quarta, sábado e domingo, incluindo Federal quando aplicável.
7. Confirmar que a seção de tentativas separa horário programado, captura, bloqueio, resultado parcial e resultado completo.
8. Auditar a cópia local Termux antes de sincronizar.
9. Investigar o estado Telegram local/remoto sem assumir que está ativo.
10. Atualizar changelog, pendências e este dossiê com hashes, commit, testes e limites.
11. Não fazer merge sem autorização expressa do titular.

## 8. Critério de conclusão

A rodada só pode ser chamada de concluída quando:
- uma navegação principal estiver visível e não houver menu duplicado;
- os filtros usarem nomes corretos e dimensões separadas;
- cada apuração puder ser consultada por nome/horário;
- tentativas sem resultado aparecerem com timestamp e estado;
- painel, Termux e motor apontarem para a mesma origem de dados;
- testes e CI passarem;
- versão impressa for revisada visualmente;
- PDF e ZIP de transferência tiverem commit e SHA-256 conferidos;
- nenhum banco histórico tiver sido alterado sem autorização.


## 9. Estado da revisão desta rodada

- PR #73: https://github.com/Lorrainfp/PTRIO-ORBIT/pull/73
- Branch: fix/painel-apuracoes-atualizacao-20261223
- Commit examinado nesta atualização: ca6bdfa341d91c9841f7f0925cf0ba3d90bfa54b
- PR aberto para revisão; ainda não mesclado. A página publicada em main não contém estas alterações.
- A validação de código passou no commit ca6bdfa. Após as atualizações documentais, as validações finais do PR no head 3a9eda passaram: PR Check 51349146234; documentos 51349123143; testes forenses 51349146165; PT-RIO ORBIT 51349146221. Rotina de coleta e publicação foram ignoradas por se tratar de PR.
- Atualizar esta seção com os resultados finais dos checks e hash do artefato após a conclusão.


### Resultado da homologação e artefatos

- PR Check: todos os passos concluídos com sucesso, incluindo validações, geração do painel com bancos reais, transferência em bancos isolados, build Cloudflare, prévia HTML e testes posicionais.
- Auditoria forense: todos os testes concluídos com sucesso; bancos e HTMLs versionados auditados em somente leitura.
- CI de documentos: sintaxe, regressões, pacote oficial e upload de artefatos concluídos com sucesso.
- O pacote PDF e o ZIP de evidências são publicados pelo workflow PT-RIO documentos CI associado ao commit da branch. O ID do run e o SHA-256 são registrados junto aos arquivos entregues, não embutidos neste PDF para evitar autorreferência.
- PDF de passagem e ZIP de documentos/evidências foram gerados e verificados. Os hashes SHA-256 exatos são entregues fora deste documento e também são calculados pelo script Termux; o dossiê não embute o próprio hash para evitar autorreferência.
- HTML integrado gerado: 8.381.995 bytes; contém a camada UX v2, os filtros agrupados e a seção de tentativas. O artefato foi inspecionado estaticamente.
- Limite da revisão: a tentativa de renderização Chromium headless excedeu o tempo limite; não há captura visual confirmada. A impressão deve ser conferida em navegador real antes de chamar a interface de visualmente homologada.
- PR permanece aberto e não mesclado. A versão pública de main ainda não recebeu esta atualização.

