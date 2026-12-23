# Revisão de arquitetura, conteúdo e interface — PT-RIO ORBIT
**Referência:** 23/12/2026  
**Base examinada:** `main` em `8032f51c596d397e0691f6365b55d08a27b8bd11`  
**Branch de proposta:** `fix/arquitetura-palpites-janela-dupla-20261223`  
**Estado:** proposta em revisão; não mesclada, não publicada.

## 1. Conclusão executiva

O painel tem uma base funcional importante, mas a organização anterior não respeitava a prioridade operacional. O renderer já produzia a tabela de palpites do dia, com resultados confirmados, horários passados sem conferência e horários futuros. Porém, a camada de navegação transformava os blocos em abas e colocava a âncora `hoje` dentro da área Resultados. Isso fazia a informação mais importante deixar de ser persistentemente visível ao navegar.

A revisão proposta corrige esse ponto: o cabeçalho, os indicadores principais e o quadro de palpites de hoje permanecem fora das abas. O histórico de resultados, tentativas de coleta e análises permanece nas áreas correspondentes.

A janela de frequência foi simplificada para **uma única janela de 0% a 100%, com duas alças móveis**. A alça inicial e a final percorrem o mesmo histórico já filtrado. Os filtros de data duplicados foram removidos desse módulo; as datas efetivas continuam visíveis no resumo do intervalo.

Esta proposta não é uma reformulação completa de todos os módulos. É uma correção de hierarquia e interação, acompanhada de regras explícitas para a próxima autoria.

## 2. Arquitetura real identificada

| Arquivo / artefato | Responsabilidade |
|---|---|
| `orbit/dashboard.py` | Orquestra coleta de leitura, cálculos e geração do HTML institucional. |
| `orbit/painel_inst.py` | Renderer oficial: seções, tabelas, filtros e conteúdo do painel. |
| `orbit/painel_ux.py` | Reorganiza o DOM em áreas/abas, busca contextual, regras móveis e impressão. |
| `orbit/painel_tema.py` | CSS compartilhado com documentos/relatórios. |
| `orbit/plots.py` | Gera gráficos PNG para publicação e relatório. |
| `site/index.html` | Saída gerada. Não editar manualmente; reconstruir pelo dashboard. |
| `data/lab/lab.db`, `data/store/data.db` | Fontes consultadas em modo somente leitura pelo painel. |

O HTML final passa por `painel_ux.enhance()`. Portanto, corrigir apenas o HTML ou CSS do renderer sem estudar a transformação de DOM pode produzir uma interface diferente da que o utilizador realmente recebe.

## 3. Hierarquia de informação requerida

### Nível 1 — quadro operacional permanente
Fica visível independentemente da aba selecionada:
- data e hora da geração do painel;
- indicadores de estado essenciais;
- tabela **Palpites de hoje**;
- todos os horários do dia presentes no banco: já ocorridos, aguardando resultado e futuros;
- estratégia, alvo, grupos previstos e estado de conferência.

A tabela não pode ser escondida em uma aba, acordeão ou filtro por padrão. Se não houver registros, exibir ausência de dados explicitamente; não fabricar linhas.

### Nível 2 — áreas de consulta
- **Resultados:** resultados observados, tentativas de atualização, frequência e histórico.
- **Desempenho:** H1, desempenho LIVE/BACKTEST, taxas, amostras, intervalos de confiança e testes.
- **Relações:** coocorrência e comparador estritamente pareado.
- **Previsões:** histórico LIVE/BACKTEST, filtros e calendário detalhado.
- **Operação:** fontes, cobertura, auditoria, pendências e integridade.
- **Documentos:** relatórios e evidências.

A tabela diária é a visão de operação; a tabela de conferência histórica é a visão de avaliação. Não misturar as duas.

### Nível 3 — detalhes recolhíveis
Usar `+` / `−` para explicações, métricas secundárias, tabelas longas e histórico auxiliar. O conteúdo principal do dia não pode ser recolhível.

## 4. Janela deslizante de frequência

Requisito final:
- uma única barra;
- escala percentual de 0% a 100%;
- duas alças independentes na mesma trilha;
- alça esquerda define o início; alça direita define o fim;
- qualquer alça pode ser movida para ambos os sentidos;
- as alças não se cruzam: ao tentar cruzar, o limite oposto acompanha o movimento;
- 0%–100% é o histórico completo depois dos filtros categóricos;
- exibir percentual, quantidade de eventos e datas/horários reais do começo e do fim;
- mudar os filtros categóricos restaura a janela completa;
- sem eventos, controles desabilitados e estado vazio explícito.

A janela atua sobre a lista cronológica deduplicada e sem conflitos. O percentual é convertido em índices dessa lista. A janela é inclusiva. Não criar duas janelas nem dois períodos temporais independentes.

## 5. Inventário e semântica dos filtros existentes

### Frequência posicional
- alvo: G1, G2, G3, G4, G5 ou TODOS;
- apuração/horário;
- modalidade PT/PTN;
- origem/site coletor;
- dia da semana;
- dia do mês;
- janela percentual única.

Os filtros categóricos definem o universo primeiro. Depois, a janela percorre a sequência cronológica resultante. Não misturar origem, modalidade, apuração e banca: são dimensões distintas.

### Coocorrência
- grupo A como referência;
- corte percentual do histórico e posição final da janela;
- apuração/horário;
- modalidade;
- origem/site;
- dia da semana;
- dia do mês;
- datas inicial/final.

Cada linha compara A com um único B. Nunca apresentar três grupos simultaneamente na mesma comparação. Há redundância temporal a resolver: o módulo tem percentual, fim móvel e datas. A próxima revisão deve consolidar esses controles em um só modelo temporal, sem alterar a regra estatística sem teste.

### Previsões e apuração
- modo LIVE/BACKTEST;
- apuração/horário;
- dia do mês;
- dia da semana;
- alvo G1–G5/TODOS;
- estratégia;
- ações marcar todos / limpar seleções.

Todos os filtros iniciam selecionados. Limpar todos pode gerar tabela vazia; oferecer uma forma clara de restaurar. BACKTEST nunca deve parecer previsão registrada ao vivo.

### Calendário
- estratégia/alvo combinado;
- modo;
- apuração;
- dia da semana;
- semana do mês;
- dia do mês.

O calendário avalia previsões pontuadas. Seus resultados são exploratórios e sujeitos a seleção posterior; não converter o ranking de recortes em recomendação.

### Comparador pareado
- universo G1–G5/TODOS;
- grupo A;
- grupo B;
- se A e B forem iguais, o sistema troca B para outro grupo.

A regra de exatamente dois grupos está correta e deve permanecer.

## 6. Semáforos, setas e estados

Não usar cor como decoração. Cada indicador deve ter texto acessível e definição:
- **verde:** resultado confirmado e palpite acertou;
- **vermelho:** resultado confirmado e palpite não acertou;
- **âmbar:** horário já passou, mas ainda não há resultado vinculado;
- **azul:** horário futuro ainda não sorteado / previsão programada;
- **cinza:** sem amostra, indisponível ou estado não classificável.

Setas de tendência pertencem a indicadores de tendência, não ao estado de conferência:
- seta para cima: posição média do grupo melhorou nos recortes cronológicos;
- seta para baixo: posição média piorou;
- quadrado/traço estável: variação dentro do limite definido;
- ponto neutro: amostra insuficiente.

A posição de ranking é invertida em relação ao número ordinal: passar do 10º para o 7º é melhora; passar do 7º para o 10º é piora. Não confundir tendência de ranking com aumento de frequência, taxa de acerto ou probabilidade futura.

## 7. Responsividade — prioridade celular

A interface precisa ser projetada primeiro para uma largura útil de 360–430 CSS px e depois expandida para desktop. Não basta reduzir a escala da versão desktop.

Regras:
- viewport sem rolagem horizontal da página inteira;
- navegação horizontal com alvos de toque confortáveis, sem esconder o conteúdo operacional;
- quadro diário legível; se a tabela exceder a largura, rolagem horizontal **dentro da tabela**, nunca no documento inteiro;
- cards em duas colunas quando couberem e uma coluna em telas estreitas;
- filtros empilhados em uma coluna no celular, com rótulos completos e controles grandes;
- gráficos SVG/PNG limitados à largura do contêiner;
- nomes de grupos e estados podem quebrar linha; números, percentuais e datas devem manter alinhamento tabular;
- evitar min-width global em tabelas sem um contêiner de rolagem;
- não reduzir fontes a ponto de prejudicar leitura; textos de apoio podem ser menores, dados principais não;
- não esconder a tabela diária em navegação ou busca;
- preservar contraste no tema claro e escuro.

Desktop:
- limitar largura de leitura, usar espaço horizontal para filtros e tabelas;
- evitar colunas excessivamente largas e cartões repetitivos;
- não criar duas navegações concorrentes.

## 8. Tipografia, quebra e impressão

- hierarquia consistente: título do sistema, título da área, título do módulo, metadados, corpo e nota;
- números com fonte tabular;
- títulos e cabeçalhos de tabela não devem ficar órfãos no fim de página;
- tabelas devem repetir cabeçalho na impressão;
- cada linha de tabela deve evitar quebra entre páginas;
- blocos longos podem continuar em página seguinte; não forçar um cartão inteiro de várias páginas a caber em uma só;
- navegação, busca e controles interativos não imprimem;
- áreas ocultas por abas devem ser expandidas na impressão;
- conteúdo do iframe de auditoria precisa ser tratado como documento independente ou substituído por link/relatório incorporável; atualmente o CSS de impressão esconde o iframe, podendo retirar informação da cópia impressa;
- revisar quebras em A4 retrato e paisagem; tabelas largas devem usar paisagem ou colunas selecionadas, não fonte ilegível;
- testar impressão real em navegador, não apenas inspecionar CSS.

## 9. Achados técnicos importantes

1. A navegação v2 agrupava os blocos por IDs e escondia áreas em abas. O bloco `hoje` ficava em Resultados, contrariando a prioridade operacional.
2. O renderer já tinha tabela diária, mas ela estava misturada com resultados, tentativas e frequência histórica.
3. Frequência tinha dois sliders indexados por quantidade de eventos mais dois campos de data. Isso não correspondia ao conceito de uma janela percentual com duas alças.
4. Coocorrência usa outro modelo temporal (percentual, fim, datas). Deve ser padronizado em uma rodada posterior, depois de testar semântica e denominadores.
5. Filtros têm universos diferentes. Um filtro global de página seria enganoso e poderia induzir leitura errada.
6. Busca textual oculta blocos inteiros e não substitui filtros analíticos. Manter busca como atalho, não como principal navegação.
7. CSS mobile estava distribuído entre renderer e UX. A ordem de injeção faz diferença; a camada UX pode sobrescrever o tema base.
8. Impressão expande painéis ocultos, mas o iframe forense é escondido. Isso requer revisão específica.
9. A página é gerada por pipeline; editar `site/index.html` não é uma correção durável.
10. O gráfico H1 é gerado no build a partir dos registros confirmados disponíveis. A página publicada é uma fotografia da última execução bem-sucedida, não um gráfico que consulta o banco continuamente no navegador.

## 10. Alterações desta proposta

- frequência: janela única com dois controles percentuais 0–100;
- removeu campos De/Até redundantes apenas do módulo de frequência;
- resumo da janela mostra contagem e datas/horários efetivos;
- quadro de palpites do dia separado da seção de resultados;
- quadro diário recebe classe própria e é extraído da navegação por abas, permanecendo visível;
- cabeçalho e KPIs principais permanecem fora das abas;
- CSS mobile reforçado para tabelas, filtros, botões, cards e gráficos;
- testes de regressão adicionados para os requisitos da janela e do quadro diário.

Não alterou bancos, históricos, motor de previsão, consultas de resultados ou dados brutos.

## 11. Validação necessária antes de publicar

O PR deve passar:
1. `python3 -m unittest orbit.test_painel_ux -v`;
2. PR Check integral;
3. geração do painel com os bancos reais;
4. conferência do HTML gerado: quadro diário fora das abas, janela 0–100 e ausência de campos temporais duplicados em frequência;
5. inspeção em viewport 390×844 e 412×915;
6. inspeção desktop 1366×768 e 1920×1080;
7. impressão A4 retrato e paisagem;
8. teste de interação: arrastar cada alça para ambos os sentidos, cruzamento, filtro sem resultados, limpar/restaurar filtros;
9. comparar a contagem de palpites LIVE do quadro diário com a consulta ao banco;
10. conferir que nenhuma alteração alcançou `data/`.

Até que a renderização real em navegador seja inspecionada, não declarar a revisão visual homologada. PR aberto não é publicação. Não mesclar sem autorização expressa do titular.

## 12. Pontos em aberto para a próxima autoria

- definir se a tabela diária deve ter uma linha por palpite/estratégia ou agrupar estratégias por horário e alvo;
- definir se o quadro diário permanece no topo durante rolagem (sticky) ou apenas fora das abas; a proposta atual mantém-no sempre na página, sem fixá-lo sobre o conteúdo;
- consolidar o modelo temporal da coocorrência sem filtros redundantes;
- rever os filtros do calendário com a mesma hierarquia visual, sem impor filtros que não se aplicam a cada universo;
- desenhar uma legenda visual permanente dos estados verde/vermelho/âmbar/azul/cinza;
- rever a busca para não esconder inadvertidamente o quadro diário;
- corrigir impressão do iframe forense e validar que os documentos não perdem seções;
- revisar módulos adicionados por `pacote_0048`, `painel_estudo` e `estudo_desvios` na ordem final das abas;
- confirmar que a versão do painel publicada corresponde ao commit e ao manifesto do build.

## 13. Fontes técnicas

- `orbit/dashboard.py`
- `orbit/painel_inst.py`
- `orbit/painel_ux.py`
- `orbit/painel_tema.py`
- `orbit/plots.py`
- `.github/workflows/orbit.yml`
- `.github/workflows/pr-check.yml`
- `orbit/test_painel_ux.py`
- `orbit/test_painel_previsoes.py`
- `DOSSIE_PAINEL.md`
- `PASSAGEM_IA.md`
