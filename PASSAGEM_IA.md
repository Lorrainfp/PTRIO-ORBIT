# Passagem de serviço — PT-RIO ORBIT

**Leia antes de propor ou executar mudanças.** Complementa o contrato técnico em docs/ARQUITETURA_INTEGRADA.md e o dossiê detalhado em docs/DOSSIE_TRANSFERENCIA_IA.md.

## Prioridade do titular

A prioridade não é criar mais funcionalidades. É corrigir o que já está atrasado: painel integrado, navegação, filtros, estados de atualização e coerência entre dados, Termux e interfaces. O titular relata que a maior dificuldade é o painel: layout, interações e filtros estão desorganizados.

Não despejar novas ideias nem abrir frentes laterais enquanto os problemas centrais não estiverem resolvidos. Implementar, testar e concluir uma etapa por vez. Ser direto, crítico e honesto sobre o que foi verificado. Não afirmar que abriu, imprimiu, publicou, sincronizou ou testou algo sem evidência.

## Arquitetura e fontes oficiais

1. Dados: data/raw_in/, data/store/data.db e data/lab/lab.db. Preservar originais; consultas de apresentação em modo somente leitura.
2. Motor: runtime/ — coleta, parsers, normalização, calendário, hipóteses e laboratório. Alterações em runtime exigem atualizar runtime/SHA256SUMS e executar testes específicos.
3. Painel: orbit/dashboard.py coordena a geração; orbit/painel_inst.py é o renderer web oficial; orbit/painel_ux.py organiza a experiência. site/index.html é a página única.
4. Termux: bash orbit/menu.sh. Painel local: python3 orbit/dashboard.py . site. Diagnóstico: python3 orbit/integracao.py.
5. GitHub Actions: .github/workflows/orbit.yml executa coleta, processamento e publicação. Workflow success não significa que todas as fontes responderam ou que todos os resultados do dia foram recebidos.
6. Documentos: orbit/artefatos_documentos.py gera e valida artefatos; orbit/pdf_sistema.py gera o PDF de passagem; orbit/baixar_passagem_ia.sh baixa PDF e ZIP do código/dados versionados.

## Dimensões de dados: não misturar

- PT-RIO é a identificação de origem/sistema quando assim registrada em raw_sources.source_name; não assumir que equivale ao campo observations.banca, que pode estar vazio.
- PPT, PTM, PT, PTV, PTN e COR/Corujinha são apurações nomeadas.
- O horário operacional é uma dimensão separada; os parsers podem normalizar minutos para HH:00.
- modality PT/PTN é classificação técnica separada.
- source_name identifica a origem/sistema registrada em raw_sources; os sites coletores são rastreados separadamente em COLETA_LOG.jsonl.
- G1–G5 são posições/prêmios individuais; TODOS agrega as cinco posições.
- A Federal pode aparecer em exceções de calendário e não deve ser confundida com uma das seis apurações regulares.

A ausência de resultado não apaga a tentativa. Exibir captura da fonte, timestamp, horário divulgado, bloqueios, resultado parcial e resultado completo como estados distintos.

## Regras imutáveis

- Nunca editar data/ manualmente nem corrigir resultado histórico para fazer teste passar.
- Não executar rotinas que escrevem nos bancos simultaneamente no celular e no GitHub.
- Não substituir silenciosamente o renderer oficial por um legado.
- Não declarar painel atualizado sem conferir commit, manifesto, hash e conteúdo.
- Comparações entre grupos são estritamente pareadas: exatamente dois grupos.
- Não confundir frequência observada, probabilidade teórica, associação e previsão.
- Não inventar filtro global: cada módulo deve identificar o universo e os filtros que realmente usa.
- Não contornar robots.txt nem ocultar fontes bloqueadas.
- Não expor tokens, senhas, IDs privados ou URLs secretas.
- Nenhum merge sem aprovação expressa do titular.

## Telegram — estado atual

A documentação da branch main informa que a integração Telegram foi retirada do caminho ativo. O histórico contém referências a /sistema, mas isso não prova que o bot, polling, comandos ou entrega de PDF estejam ativos. Não afirmar que Telegram está atualizado sem testar o estado real. O titular quer coerência entre Termux e Telegram; qualquer restauração deve reutilizar o mesmo motor e ser validada ponta a ponta, sem duplicar regras nem expor credenciais.

## Termux local: cuidado

A cópia local do telefone não foi inspecionada nesta rodada. Antes de sincronizar, verificar git status, branches, commits locais e arquivos não versionados. Não usar git reset --hard e não sobrescrever branch local divergente. Fazer backup antes de qualquer sincronização.

## Rodada de correção em andamento

Branch: fix/painel-apuracoes-atualizacao-20261223.

A branch contém:
- navegação única e remoção do menu lateral duplicado na página em execução;
- busca contextual e CSS de impressão com todas as áreas expandidas;
- classificação derivada de apuração por dia/horário;
- filtros por apuração em frequência, coocorrência, previsões e calendário;
- remoção do limite arbitrário de três horários no comparador de coocorrência;
- painel de tentativas de atualização a partir de COLETA_LOG.jsonl e da página capturada;
- testes de regressão;
- dossiê de transferência e script Termux de download do PDF e do arquivo de código/dados.

**Ainda não considerar concluída:** CI do PR #73 passou (PR Check, documentos, testes forenses e validação ORBIT). O HTML gerado foi inspecionado estaticamente; a tentativa Chromium headless expirou, então a revisão visual/impressão real permanece pendente. A branch não deve ser mesclada sem autorização.

## Antes de encerrar uma rodada

Rodar sintaxe, testes, geração/validação do painel e documentos; conferir diff, branch, commit, checks e hashes; atualizar CHANGELOG, PENDENCIAS, DIARIO_OPERACIONAL e este documento. Distinguir claramente o que foi testado do que não foi.


## PR de correção em revisão
- PR #73: https://github.com/Lorrainfp/PTRIO-ORBIT/pull/73.
- Branch: fix/painel-apuracoes-atualizacao-20261223.
- Não mesclado; a página pública ainda é a versão de main anterior às correções.
- Não sincronizar a cópia local Termux sem primeiro comparar branches e alterações.
