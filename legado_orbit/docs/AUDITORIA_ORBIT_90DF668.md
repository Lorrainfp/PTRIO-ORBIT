# Auditoria técnica do PT-RIO ORBIT — base 90df668

## Escopo e proteção dos dados

Esta revisão parte exatamente do commit `90df668670d9614585e48b6401c8d6f62e87416d`. Não altera `data/lab/lab.db`, `data/store/data.db`, capturas brutas, logs de execução nem resultados históricos. Consultas SQLite permanecem em modo somente leitura. Não foram alteradas fórmulas H1, p-valor bruto/ajustado, Bonferroni, intervalos de Wilson, chance-base ou critérios de BACKTEST.

## Defeitos confirmados e correções

1. **Palpites:** o gerador filtrava apenas a data de hoje e classificava todo horário passado sem outcome como `AGUARDANDO`. Agora o quadro operacional reúne datas futuras, pendências do dia e pendências de datas anteriores, distinguindo `FUTURO`, `AGUARDANDO` e `ATRASADO`; resultados vinculados continuam em estado próprio. O mesmo vocabulário é usado em `dashboard.collect`.
2. **Execuções em 24 horas:** `data/runs.jsonl` grava o timestamp em `ts` (epoch) e a duração em `seg` (segundos). O contador antigo ignorava ambos e procurava outros nomes de campo, podendo mostrar zero apesar de registros. A leitura agora reconhece `ts` e `seg`; tentativas e capturas `resultado=salvo` de `COLETA_LOG.jsonl` são contadas separadamente.
3. **TODOS:** o agregado dos cinco prêmios é exibido como `TODOS`. A métrica histórica interna e os bancos não são renomeados; a referência antiga fica identificada como legado nos textos explicativos.
4. **Empates:** a tabela principal usa posição de competição (1, 1, 3) quando contagens empatam. O ranking por recorte preserva sua posição média estatística para empates, sem alterar contagens ou inclinações.
5. **Horários/apurações:** formatos inequívocos como `9:00`, `09h00` e `09:00:00` são normalizados para exibição/agrupamento, com o valor original preservado. Horários não cobertos pelo mapa continuam `NÃO IDENTIFICADA`. A captura de horários como `09:20` não é truncada para `09:00` nem recebe apuração presumida.
6. **Texto:** foram corrigidos acentos e a frase duplicada na comparação pareada; textos históricos de referência foram ajustados para o nome atual `TODOS` sem alterar números transcritos.
7. **Navegação e interação:** o gerador organiza o painel em `Hoje`, `Análise`, `Estratégias`, `Dados e Auditoria` e `Ajuda`; a conclusão, o próximo horário disponível em previsões LIVE, a qualidade e a contagem de alertas ficam no topo. A gaveta lateral reutiliza os controles existentes, com `Aplicar` e `Restaurar`; os filtros não são clonados nem removidos. No celular, tabelas longas recebem rótulos e apresentação em cartões, e detalhes iniciam recolhidos.

## Evolução adicional — motor de relações, Federal e calendário móvel

A continuação adiciona `orbit/motor_relacoes.py`, um motor independente e testável. A ordem do cálculo é fixa: classificar a origem; aplicar filtros de Federal, apuração, modalidade, fonte, dia da semana, dia do mês e intervalo de datas; ordenar cronologicamente; aplicar uma única janela percentual de dois limites móveis (início/fim entre 0% e 100%); calcular novamente os 24 pares A×B e seus denominadores. O limite final é exclusivo internamente, evitando duplicação entre janelas adjacentes. A interface mostra datas/eventos efetivamente abrangidos.

A Federal recebe a classificação `FEDERAL`, `OUTRAS` ou `NAO_IDENTIFICADA`. Os controles oferecem `Com Federal`, `Sem Federal` e `Somente Federal`. A classificação usa o rótulo explícito da apuração e/ou identificação textual da fonte; dia da semana isolado não transforma um evento em Federal. Eventos Federal e não Federal não são deduplicados nem combinados entre si. **Como os cinco prêmios da Federal são independentes, os eventos Federal não entram no denominador de associações A×B entre posições/prêmios**; quando o recorte é somente Federal, o painel explica que não há pares inter-prêmios comparáveis, em vez de fabricar coocorrência. A Federal continua disponível nos filtros e nas análises posicionais de frequência e calendário. Fontes concordantes só são consolidadas dentro da mesma origem; conflitos permanecem excluídos da associação consolidada. A dimensão original da fonte continua disponível.

A janela de dois limites foi integrada tanto à seção de relações/coocorrência quanto ao comparador A×B. O recorte ocorre depois dos filtros e antes do cálculo; mover qualquer alça recalcula a amostra, os 24 pares, P(B|A), P(B|não A), diferença condicional, Phi/Lift e denominadores. As comparações continuam estritamente entre dois grupos.

O calendário semanal deixou de depender de um seletor nativo pequeno: os sete dias agora são botões de toque, com estado selecionado visível, ação `Todos os dias`, alvos maiores no celular e grade de sete colunas no desktop/duas colunas no celular. O filtro Federal também afeta KPIs, ranking de cortes e lista de eventos do calendário.

Nenhum banco, resultado histórico, captura bruta ou log foi regravado. A camada Federal é derivada para análise e apresentação; não altera o conteúdo original.

## Interpretação estatística

- **H1:** hipótese principal pré-registrada, Gap/G1, três grupos por palpite; `n=250` é a meta de amostra, não um limiar de previsão garantida.
- **p ajustado:** correção de múltiplas comparações (Bonferroni), para reduzir falsos alarmes quando muitos testes são executados.
- **IC 95%:** intervalo de Wilson para a taxa observada; comunica incerteza da estimativa, não uma garantia para os próximos sorteios.
- **LIVE:** previsão registrada antes do horário-alvo. **BACKTEST:** reconstrução histórica walk-forward com dados anteriores ao evento avaliado.

## Testes adicionados

- Regressão para leitura de `ts`/`seg` e separação de execuções, tentativas e capturas.
- Estados futuros, aguardando e atrasados.
- Normalização de horário com preservação do original e sem identificação presumida.
- Posição igual para frequências empatadas.
- Verificação de fallback `Calculando tendência…`, filtros, gráficos e botões.
- Verificação sintática com `node --check` dos scripts gerados para frequência, coocorrência, comparador, propagação, previsões, calendário e navegação.
- `orbit/test_dashboard_pairs.py` passa a ser executado no CI de pull request e no teste da rotina.

## Limites de validação

Os testes automatizados são executados no CI do pull request. A conversão visual em cartões, a gaveta em dispositivo Android real, o fluxo completo de teclado/toque e a renderização final do Pages precisam de inspeção visual após o CI e a publicação. A revisão não declara esses testes visuais como concluídos.

## Publicação

1. Aguardar o job `validar_pr` do pull request ficar verde.
2. Revisar o diff e mesclar o PR para `main`.
3. A rotina de publicação gera `site/index.html` por `python3 orbit/dashboard.py . site`; `painel_inst.render` gera o painel institucional e `painel_ux.enhance` injeta a experiência de navegação.
4. Aguardar o workflow `PT-RIO ORBIT` e o job `publicar` concluírem; só então validar `https://lorrainfp.github.io/PTRIO-ORBIT/` em desktop e celular.

Esta branch não deve ser publicada diretamente como substituta do painel atual antes da homologação.