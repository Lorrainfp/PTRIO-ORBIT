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
- G1–G5 são posições/prêmios individuais; TODOS agrega as cinco posições. Na planilha de previsões, novos registros TODOS usam k=2 (DG/dupla), enquanto G1–G5 usam k=3. Verde/acerto total exige os dois grupos; um grupo correto é parcial. Registros históricos TODOS com k=3 permanecem no livro-razão e, quando exibidos na tabela histórica, aparecem em cinza como LEGADO · REGRA ANTERIOR, nunca como acerto total/parcial da dupla. Métricas ativas, séries e exportações LIVE excluem k=3 para não misturar critérios; o histórico bruto não é apagado.
- A rotina gera BACKTEST antes de pontuar, para que os novos registros k=2 sejam avaliados no mesmo ciclo.
- A Federal não é uma das seis apurações regulares. O calendário regular do Rio é quarta-feira por volta de 20:00 e domingo pela manhã (resultado divulgado a partir de 11:30); nos demais dias não há Federal regular, salvo calendário especial explicitamente divulgado. Os resultados FED extraídos da coluna FED ficam em data/store/federal_dataset.jsonl, separados de observations e do histórico PT-RIO.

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


---

## Atualização de prioridade — 23/12/2026: publicação, Termux e tempo perdido

O titular autorizou explicitamente criar um endereço novo de prévia ou publicação quando o endereço público atual não servir para validar a nova interface. Não tratar o endereço antigo como impedimento técnico. A prioridade é entregar um link funcional, comprovado e fácil de abrir no Android.

### Principal gargalo operacional

O maior desperdício de tempo atual é o ciclo de atualização do painel:
1. alterar código;
2. disparar workflows e aguardar;
3. interpretar falhas de GitHub Actions e Cloudflare;
4. corrigir erros em cascata;
5. gerar novamente o HTML;
6. publicar;
7. descobrir se o link realmente contém a versão nova;
8. repetir o processo quando a atualização não aparece.

O titular está frustrado com a complexidade do GitHub pelo aplicativo móvel. Não transferir para ele a tarefa de navegar em telas de commits, checks e logs. Sempre que possível, fazer a operação técnica diretamente e entregar um único link testado.

### Nova abordagem preferencial: Termux local

Priorizar uma rotina reproduzível no Termux Android, sem VPS, Docker ou nuvem para gerar e validar o painel:
- clonar/atualizar o repositório em `$HOME/PTRIO-ORBIT`;
- preservar os bancos e arquivos históricos; dados originais em somente leitura;
- executar o diagnóstico e a suíte de testes antes da geração;
- gerar o HTML pelo renderer oficial: `python3 orbit/dashboard.py . site`;
- conferir o arquivo gerado, tamanho, timestamp, hash SHA256 e presença dos elementos requeridos;
- iniciar servidor local e fornecer URL local para inspeção no telefone;
- somente depois de aprovado, fazer commit/push e acionar publicação;
- após publicação, verificar o workflow de Pages, commit implantado, resposta HTTP e conteúdo servido no endereço público.

Não editar manualmente `site/index.html`; é artefato gerado. Não fazer alterações nos bancos `data/lab/lab.db` e `data/store/data.db`.

### Regra para links

Entregar separadamente:
- **prévia local:** endereço local do servidor Termux, acessível no próprio telefone;
- **prévia hospedada:** usar URL de preview real fornecida por Cloudflare/GitHub ou outro serviço, nunca inventar;
- **produção:** URL pública cujo deploy e conteúdo tenham sido verificados.

Se o deploy de preview falhar, não declarar a prévia publicada. Se o Pages de produção tiver sucesso, verificar se o commit implantado é o commit esperado. Se o conteúdo servido não puder ser inspecionado, declarar essa limitação claramente.

### Entrega mínima por ciclo

Uma resposta de conclusão deve trazer:
1. o que foi alterado;
2. testes executados e resultado real;
3. SHA do commit;
4. status do deploy e commit implantado;
5. link clicável e verificado;
6. pendências restantes, sem esconder falhas.

### Possibilidade de recomeçar

O titular autorizou recomeçar a interface do zero se isso reduzir erros e retrabalho. Antes de reescrever, auditar o renderer oficial e os contratos existentes. Preservar motor, regras estatísticas, comparações pareadas, dados históricos e rastreabilidade. Não acumular remendos de CSS/DOM sem testar o HTML final. A reconstrução deve ser incremental, começando pela tabela fixa "Palpites de hoje", depois janela de frequência, filtros, navegação e responsividade.

### Instrução de comunicação

O titular quer que a IA assuma a execução técnica, não que lhe peça para interpretar erros do GitHub. Evitar longas instruções para ele clicar em telas. Preferir um único procedimento Termux completo, com backup, verificações, progresso, logs e hash. Nunca afirmar que o link foi atualizado sem confirmar a publicação e o conteúdo servido.
