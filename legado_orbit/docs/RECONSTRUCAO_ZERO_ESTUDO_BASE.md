# PT-RIO ORBIT — reconstrução do zero: inventário e estudo inicial

**Data da auditoria:** 23/12/2026  
**Base examinada:** `main` — `7f4ec71035e119a3b0e3ac463f9651a3ae600700`  
**Branch de trabalho:** `reconstrucao-orbit-do-zero-20261223`  
**Estado:** diagnóstico inicial; não homologado; não publicado.

## 1. Decisão de reconstrução

O material e os motores anteriores são evidência para auditoria, não especificação obrigatória do ORBIT futuro. Nenhuma estratégia, palpite, janela, regra de pontuação ou índice antigo será promovido automaticamente.

Em particular, a dupla **07 + 24** já indicada para a apuração Federal de hoje permanece como palpite operacional dessa apuração, sem ser transferida para PT-RIO regular ou Desconhecida. A continuidade desse palpite no acompanhamento atual não significa que a dupla esteja validada estatisticamente nem que deva virar regra fixa do novo motor. Ela será avaliada com origem, alvo, período, regra e resultado próprios, como qualquer outra combinação.

A versão publicada e os dados históricos devem permanecer intactos durante esta reconstrução. A branch experimental `separar-indices-federal-desconhecida` não será mesclada nem usada como base automática.

## 2. Inventário observado no Git

A árvore recursiva de `main` foi consultada integralmente (sem truncamento):

| Item | Quantidade / estado |
|---|---:|
| Arquivos versionados | 871 |
| Arquivos sob `data/` | 772 |
| HTMLs sob `data/` | 764 |
| Capturas HTML em `data/raw_in/` | 540 |
| Arquivos em `data/raw_in/` | 542 |
| Arquivos em `data/store/` | 226 |
| Arquivos em `data/lab/` | 2 |
| Código Python | 63 |
| Workflows YAML | 5 |
| Banco `data/store/data.db` | 651.264 bytes |
| Banco `data/lab/lab.db` | 1.441.792 bytes |
| Backup `data/lab/lab.db.pre_targets.bak` | 438.272 bytes |
| `data/raw_in/` (tamanho versionado) | 74.640.854 bytes |
| `data/store/` (tamanho versionado) | 39.997.813 bytes |

Principais áreas:
- `.github/workflows/`: cinco workflows, incluindo a rotina operacional.
- `data/raw_in/`: páginas HTML capturadas e log de coleta.
- `data/store/`: banco de observações, sidecar Federal legado e cópias brutas por conteúdo.
- `data/lab/`: livro-razão de previsões, resultados de avaliação e backup.
- `runtime/`: coletores, parsers, store, calendário e motor de laboratório.
- `orbit/`: rotina, painel, relatórios, auditoria e interface Termux.
- `nova_orbit/`: implementação paralela de central nova, ainda não homologada nem publicada.
- `docs/`: inventários, auditorias, arquitetura e transferência.

Os bancos SQLite são binários e não podem ser auditados por tamanho/nome apenas. A integridade reportada no `ESTADO.md` em 23/12 é “ok”, mas esta auditoria de arquitetura não substitui uma leitura somente-leitura das tabelas, contagens, chaves, intervalos de data e relações.

## 3. Estado operacional e científico observado

O `ESTADO.md` da base consultada registra:
- dados até 23/12/2026 às 14:00;
- 127 sorteios completos;
- integridade reportada como OK para os dois bancos;
- livro-razão com 4.155 previsões BACKTEST e 510 LIVE;
- hipótese H1: `gap_v1`, alvo G1, três grupos, 2 acertos em 35 avaliações; acaso nominal 12%; p reportado 0,934; 4 avaliações aguardando.

Interpretação correta: **não há evidência nesse recorte de que a estratégia H1 supere o acaso**. O p-valor reportado não prova igualdade nem impossibilidade de vantagem; indica que a amostra observada não sustenta a alegação de desempenho superior. A hipótese permanece em avaliação, sem linguagem de garantia.

O dossiê anterior também alerta que valores transcritos de PDF não equivalem a recálculo independente dos bancos. Métricas antigas devem ser reproduzidas antes de serem usadas como linha de base.

## 4. Achados de arquitetura que exigem tratamento

### 4.1 Identidade dos universos ainda não está suficientemente explícita

O parser principal declara que as tabelas da Loteria Federal são ignoradas. O ciclo legado, por sua vez, grava linhas marcadas como Federal em sidecar separado, extraídas de páginas de terceiros. Isso não transforma automaticamente tais linhas em resultado oficial da Loteria Federal.

O novo sistema precisa distinguir pelo menos:
1. **PT-RIO regular** — resultados da modalidade PT-RIO.
2. **Federal oficial** — resultado confirmado na fonte primária oficial da Loteria Federal, mantendo o bilhete/prêmio original.
3. **Desconhecida** — extração cuja modalidade/origem ainda não foi comprovada.

A fonte de captura (site/arquivo/API) é dimensão separada da modalidade/universo. Um site que publica duas tabelas não torna ambas o mesmo sorteio. Não inferir modalidade pelo nome do coletor, pelo horário ou pelo formato de uma tabela.

A taxonomia final ainda precisa resolver se existe um quarto universo independente que o usuário chama de “Loto Fácil/Resultado Fácil”. Até essa identificação, “Resultado Fácil” deve ser tratado somente como nome de fonte de captura, não como modalidade oficial.

### 4.2 Risco de duplicação de observações

O schema atual de observações usa unicidade por `raw_id, banca, data, horário, posição`. Como uma nova captura do mesmo conteúdo pode receber novo `raw_id` quando o HTML muda, a restrição não impede, por si só, duplicação lógica entre capturas diferentes. O histórico de pendências já registra repetição de observações por reingestão.

A solução futura precisa separar:
- identidade do evento/apuração;
- identidade da observação por posição;
- identidade da captura bruta;
- identidade do conteúdo (hash);
- confirmação independente por fonte.

Não apagar duplicatas do histórico. Criar camada derivada e versionada de reconciliação, com trilha para cada inclusão/exclusão analítica.

### 4.3 Tempo e calendário são parte da chave

O histórico documenta casos de horário nominal que não correspondia ao horário real, slots ausentes em certos dias e captura anterior ao resultado. Portanto:
- armazenar horário publicado, horário normalizado, timestamp da captura e timestamp do evento separadamente;
- não inferir que uma apuração ocorreu porque a página foi capturada;
- distinguir “não houve”, “não foi coletado”, “coleta falhou”, “aguardando”, “parcial” e “conflitante”;
- não pontuar previsões em slots sem outcome confirmado;
- manter calendário versionado por modalidade e apuração.

### 4.4 Motor atual é uma linha de base, não o método final

O núcleo legado contém cinco estratégias simples (`random_v1`, frequência total, frequência recente, atraso/gap e repetição anterior), usa janela recente fixa de 20 observações em uma das estratégias, `DEFAULT_K=3`, histórico mínimo 12 e limite de defasagem de um dia. O alvo `TODOS` tem regra especial para dupla de dois grupos.

Esses componentes são úteis como **benchmarks reproduzíveis**, mas não justificam por si só um motor melhor. Precisamos medir a contribuição incremental de cada regra, evitar seleção retrospectiva de parâmetros e comparar contra controles aleatórios e probabilidades-base corretas para cada universo.

## 5. Modelo de dados futuro — proposta para validação

Cada resultado/observação deverá carregar, no mínimo:

- `universe_id`: PT-RIO, FEDERAL_OFICIAL ou DESCONHECIDA (e novos universos somente após comprovação);
- `modality_id` e `draw_id`: modalidade e apuração identificadas;
- `source_id`, `source_name`, `source_url`, `raw_capture_id`, `raw_sha256`;
- `captured_at_utc`, `published_at` (quando disponível), `event_at`, `event_date`, `event_time`;
- `position`, `original_value`, `normalized_value`, `derived_group`;
- `status`: capturado, parcial, confirmado, divergente, quarentena, não realizado ou desconhecido;
- `parser_name`, `parser_version`, `schema_version`, `validation_version`.

Preservar o valor original, inclusive zeros à esquerda. Milhar, centena, dezena e grupo são campos derivados, nunca substitutos do prêmio original. O grupo 25 não deve ser usado para representar ausência de dado.

A base nova deve ser separada, append-only e com migrações versionadas. Os bancos atuais permanecem como fontes legadas somente-leitura até a homologação formal.

## 6. Novo método de pesquisa

### Fase A — fechar a verdade dos dados
1. Inspecionar SQLite em modo somente-leitura: schema, tabelas, views, triggers, contagens, intervalos, duplicatas, nulos, conflitos e integridade.
2. Inventariar cada captura bruta por fonte, data, tamanho, SHA-256 e timestamp embutido no nome.
3. Mapear cada registro normalizado até a captura original e parser responsável.
4. Construir tabela de cobertura por universo × data × apuração × posição × fonte.
5. Classificar registros sem prova suficiente como desconhecidos/quarentena, nunca completar por inferência.

### Fase B — validar fontes e calendário
1. Federal oficial: obter histórico diretamente da fonte oficial, preservar resposta bruta e confrontar com fonte secundária sem promovê-la a autoridade.
2. Desconhecida: documentar a página e o formato que originaram a extração; não misturar com Federal.
3. PT-RIO: validar horários, posições, fontes, duplicações e cobertura.
4. Produzir relatório de lacunas e conflitos, sem preencher manualmente.

### Fase C — pesquisa estatística reproduzível
Para cada universo, posição/apuração e alvo:
- distribuição e frequências observadas;
- estabilidade e tendência por janelas móveis;
- transições e coocorrências;
- relações estritamente pareadas entre dois grupos por análise;
- comparação entre janela curta, média, longa e histórico completo;
- testes de uniformidade/independência com hipóteses e limitações explícitas;
- intervalos de confiança e correção por múltiplas comparações;
- avaliação de sensibilidade a duplicatas, lacunas e escolhas de janela.

Tendência significa movimento observado no passado, não garantia do próximo resultado. O painel deve mostrar direção, magnitude, tamanho da amostra e estabilidade, sem transformar ranking recente em promessa preditiva.

### Fase D — laboratório de previsões
- Registrar previsão antes do evento.
- Usar somente dados anteriores ao instante-alvo (corte temporal explícito).
- Separar LIVE de BACKTEST e nunca reescrever previsão antiga depois do resultado.
- Fazer walk-forward temporal: treina no passado, avalia no bloco seguinte e avança.
- Manter conjunto de teste final intocado para a decisão.
- Comparar cada estratégia contra acaso, frequência simples e controles de persistência.
- Medir taxa de acerto, calibração, log-loss/Brier quando aplicável, cobertura, estabilidade, custo e tamanho amostral.
- Corrigir múltiplos testes e registrar todas as experiências, inclusive as que falharem.
- Só promover estratégia se a vantagem for replicada em períodos distintos e fora da amostra.

### Fase E — painel
O painel deve ser consequência do modelo de dados e do laboratório. Primeiro, quadro operacional do dia e palpites elegíveis; depois, filtros e relatórios. Todo cartão/linha de palpite deve mostrar universo, alvo/posição, apuração, horário, fonte do histórico, período/corte, estratégia, versão, tamanho da amostra e estado da validação.

Um filtro Federal não pode exibir palpite PT-RIO. Um filtro Desconhecida não pode absorver Federal. Comparações entre grupos permanecem estritamente pareadas. A janela deslizante 0–100% deve recalcular o motor analítico no recorte selecionado, não apenas esconder pontos no gráfico.

## 7. Regra de decisão sobre palpites

Nenhum palpite será apresentado como “melhor” só por estar no topo de frequência, ranking ou tendência. A ordem de apresentação deve ser:
1. universo e apuração selecionados;
2. métodos elegíveis e corte temporal;
3. resultado do backtest fora da amostra;
4. comparação com benchmark;
5. estabilidade entre janelas;
6. estado: experimental, sem evidência, candidato ou validado.

A dupla 07 + 24 não recebe privilégio. Se for testada, terá a mesma regra de avaliação que todas as outras duplas e só será atribuída ao universo para o qual foi calculada.

## 8. Governança e método de trabalho melhorado

Toda rodada de desenvolvimento deve entregar:
1. objetivo e hipótese;
2. arquivos e bancos consultados;
3. commit/branch de base;
4. hashes dos dados de entrada;
5. mudança proposta e motivo;
6. testes antes/depois;
7. resultados e limitações;
8. evidência visual do painel quando houver UI;
9. estado de publicação separado do estado de desenvolvimento.

Regras:
- nunca escrever em `main` diretamente;
- nunca editar ou limpar `data/` como atalho;
- branch pequena por etapa, com um objetivo;
- nenhuma alteração no workflow operacional até testes isolados aprovados;
- não publicar a partir de branch experimental;
- links só são chamados de “atualizados” depois de confirmar commit, workflow, artifact e página publicada;
- atualizar o diário e as pendências a cada etapa para permitir retomada.

## 9. Riscos e limites ainda abertos

- Os arquivos SQLite não foram abertos nesta etapa de inventário remoto; faltam contagens verificadas por tabela e análise efetiva das duplicatas.
- A cobertura histórica versionada parece concentrar-se em capturas recentes; não declarar histórico desde 2014/2016 sem prova arquivo a arquivo.
- O sidecar Federal legado não comprova completude nem origem oficial.
- O conjunto de dados de “Desconhecida” precisa de identificação explícita da extração e do significado dos campos.
- A taxonomia de “Loto Fácil/Resultado Fácil” precisa ser confirmada antes de criar um quarto índice.
- O calendário de cada universo deve ser estabelecido por evidência primária.
- O workflow atual contém rotina automática condicionada à variável `ORBIT_ATIVO`; não foi alterado nesta fase.

## 10. Próximas tarefas em ordem

1. **Auditoria SQLite somente-leitura**: schema, contagens, integridade, datas, duplicação lógica e relações entre bancos.
2. **Inventário forense dos 540 HTMLs**: fontes, datas, horários, SHA-256 e duplicatas binárias.
3. **Mapa de proveniência**: quais registros são PT-RIO, Federal oficial, desconhecidos ou não classificáveis.
4. **Especificação de calendário e identidade de apuração** por universo.
5. **Contrato de dados V2** e testes de migração sem escrita nos legados.
6. **Motor estatístico V2** com benchmarks e walk-forward.
7. **Painel V2** consumindo apenas dados homologados.
8. **Homologação independente** e publicação somente após aprovação.

**Conclusão:** o ORBIT tem ativos importantes — capturas brutas, bancos separados para observações e previsões, parsers, auditorias e painel —, mas ainda há riscos de semântica, duplicação, calendário e mistura de universos. O caminho mais forte não é adicionar mais indicadores ao painel: é estabelecer a identidade de cada resultado, provar a qualidade do histórico e fazer cada estratégia competir em avaliação temporal justa.

## 11. Resultado da auditoria forense executada em 23/12/2026

Foi consultado o artefato real do workflow `PT-RIO - testes da auditoria forense`, run **51426820834**, branch experimental `separar-indices-federal-desconhecida`. O relatório foi baixado e lido; não é estimativa baseada no estado resumido.

| Indicador | Resultado |
|---|---:|
| Observações examinadas | 4.085 |
| Eventos (data/horário/posição) | 660 |
| Observações em quarentena | 350 |
| Observações em quarentena temporal | 25 |
| Eventos divergentes | 20 |
| Conflitos dentro da mesma fonte | 20 |
| Arquivos brutos examinados no store | 224 |
| Arquivos brutos ausentes | 0 |
| Links simbólicos nos brutos | 0 |
| Divergência de SHA-256 | 0 |
| Arquivos brutos sem execução de parser | 0 |
| Arquivos brutos sem linhas parseadas | 41 |
| Brutos sem vínculo com observação | 41 |
| Linhas rejeitadas pelo parser | 30 |
| Milhares não encontrados no HTML | 0 |
| Grupos derivados inconsistentes nas observações válidas | 0 |

Interpretação:
- Os 41 HTMLs sem linhas parseadas foram classificados no relatório de homologação como páginas sem resultado; 30 linhas com placeholder `0000` também foram classificadas como “sem resultado”. Não devem virar grupos ou palpites.
- As 25 observações capturadas antes do horário do evento foram isoladas em quarentena temporal; não podem entrar em treino ou avaliação.
- Os 20 eventos divergentes e 20 conflitos da mesma fonte permanecem em quarentena. O relatório de homologação retorna `PASS` porque esses registros estão isolados e os controles de integridade não encontraram conflitos ativos na base limpa. **PASS não significa que os 20 conflitos foram resolvidos**.
- Os hashes dos brutos examinados conferem. Isso prova integridade dos arquivos disponíveis, não veracidade dos números publicados pela fonte.
- O artefato informa 3.695 observações com timestamp de captura inferido do nome do arquivo e 390 com apenas timestamp de ingestão. A segunda categoria tem evidência temporal mais fraca e precisa ser identificada nos estudos.

## 12. Programa novo integrado — primeira implementação

Foi adicionada nesta branch a primeira camada executável de separação:
- `nova_orbit/universes.py`: registro de universos, atribuições append-only, importação validada do dataset CAIXA e resumo por situação.
- `nova_orbit/cli.py`: a transferência passa a importar o sidecar legado `federal_dataset.jsonl` como `unknown_extraction` (Desconhecida), e só importa `federal_caixa_dataset.jsonl` quando existir e cumprir o contrato de origem CAIXA.
- `nova_orbit/dashboard.py`: quadro de índices independentes com contagens confirmadas, provisórias, em quarentena e pendentes.
- `nova_orbit/test_universes.py`: testes para impedir que registros de terceiros sejam promovidos a Federal oficial, exigir cinco posições únicas por concurso e preservar classificações.
- `pr-check.yml` e `scripts/build_cloudflare.sh`: passam a executar os testes de separação.
- `orbit.yml`: preparada para gerar a nova central em `site/nova/index.html`, separada do painel legado.

Estados iniciais esperados:
- PT-RIO regular: registros marcados como `banca=PT-RIO`, ainda provisórios até a homologação de proveniência/calendário.
- Desconhecida: sidecar legado originado de coluna FED de terceiros, em quarentena; nunca é contado como Federal oficial.
- Federal oficial: sem registros homologados no acervo atual. O arquivo `federal_caixa_dataset.jsonl` ainda não existe na base `main`; por isso, o índice começa vazio. A API interna CAIXA não foi acessível nesta auditoria via ferramenta de leitura e não será declarada funcional sem teste real e confronto com o portal oficial.

O código foi adicionado em branch de reconstrução, não em `main`. A geração pública em `/nova/` só ocorre após PR aprovado, merge e workflow de Pages bem-sucedido.

## 13. Limitações que continuam abertas

1. Resolver os 20 conflitos com fonte independente ou manter quarentena; não há evidência suficiente para escolher um dos valores.
2. Auditar individualmente as 350 observações em quarentena e provar que nenhuma delas entra em estatísticas do novo motor.
3. Backfill Federal oficial pela CAIXA, com resposta bruta e conferência concurso a concurso; não substituir por agregadores de terceiros.
4. Confirmar a identidade e calendário do índice Desconhecida com o usuário e com a página de origem.
5. Importar a planilha atual e os prints/snapshots do motor, ainda ausentes no processo de transferência.
6. Executar testes de integração e validar o HTML gerado pela nova central antes do merge/publicação.
7. Só depois habilitar palpites novos por universo. A dupla 07 + 24 continua registrada como palpite manual da Federal do dia, sem atribuição retroativa ao motor e sem validade automática para outros universos.


## 14. Homologação da Nova Central com o acervo real

Após integrar a implementação, o PR #87 foi aprovado pelos workflows e mesclado em `main` no commit `ef1392bd52dce7681ab5929bff2be4026ab93bc6`.

Execução de integração real: PR Check **51429489630**, conclusão `success`. A etapa transferiu os dois bancos em modo de leitura, registrou os brutos, gerou HTML e validou a build do pacote. Artefato de prévia: `nova-central-html-preview`, ID `17703662280`, SHA-256 `ad10e3c2bda81ce638ec8689d5fb17dea0ac39d135e5791d04e4fc4924bf168d`.

Contagem efetivamente gerada:
- PT-RIO regular: 3.730 observações provisórias.
- Federal oficial CAIXA: 0 observações importadas; não há dataset oficial CAIXA homologado no acervo transferido.
- Desconhecida: 5 observações em quarentena, originadas do sidecar legado de fonte terceirizada.
- Não classificada: 0 registros dentro dos domínios de resultado elegíveis. Metadados internos e registros do laboratório não são contados como resultados.

Auditoria forense recalculada na transferência:
- 4.085 observações, 660 eventos.
- 350 observações em quarentena, das quais 25 temporais.
- 20 eventos divergentes e 20 conflitos na mesma fonte, ainda sem resolução de conteúdo.
- 224 arquivos brutos presentes; 0 ausentes, 0 links simbólicos, 0 divergências de SHA-256.
- 41 brutos sem linhas parseadas, classificados como páginas sem resultado; 30 linhas rejeitadas por placeholder.
- 3.405 repetições de observações preservadas na origem; a camada de estudo trabalha por evento/posição e não deve ponderar repetição de captura como novo sorteio.

A Nova Central exibe as quatro categorias separadas, identifica as contagens como observações e informa que as previsões antigas pertencem ao universo PT-RIO regular. Não transfere previsões antigas para Federal ou Desconhecida.

A dupla **07 + 24** permanece apenas como palpite manual associado à Federal de 23/12/2026, sem atribuição ao motor e sem validade automática para outros universos. O resultado dessa apuração deverá ser conferido na fonte CAIXA antes de qualquer avaliação.

**Estado de publicação:** a integração em `main` foi concluída. A rota pública `/nova/` depende da execução bem-sucedida do workflow de Pages após o merge; não considerar publicada até conferir o deploy e abrir a URL real.
