# Contrato do indicador duplo: direção da curva e ocorrência

## Dois sinais independentes

O gráfico de frequência exibe duas análises separadas por grupo:

1. **Direção da curva:** exatamente três setas — ↑, → e ↓. Descreve a direção da frequência móvel no intervalo histórico selecionado. Não é previsão de ocorrência.
2. **Ocorrência:** 🔴 ON ou ⚪ OFF. ON só aparece se um modelo demonstrar vantagem preditiva fora da amostra e a estimativa atual superar a referência. OFF não significa que o grupo não possa sair; significa que não há aumento de chance comprovado.

A seta pode apontar para cima enquanto o indicador fica OFF, ou ficar neutra enquanto o indicador fica ON. Um sinal nunca substitui o outro.

## Recorte único e filtros

Os dois sinais, as barras azuis, frequência acumulada, frequência recente, atraso, momentum, volatilidade e persistência usam a mesma lista de sorteios completos filtrados.

A ordem é:
1. alvo: um prêmio individual ou o agregado 1º ao 5º;
2. horários selecionados (união dos horários marcados);
3. dias da semana;
4. dias do mês;
5. intervalo cronológico percentual de 0% a 100% sobre a série já filtrada;
6. janela móvel/recente escolhida.

Qualquer alteração recalcula todos os campos. Não há preenchimento com outros horários, datas ou posições quando a amostra fica pequena.

## Seta da curva

- A curva é a sequência histórica de taxas móveis do grupo.
- A seta compara a média da primeira quarta parte com a média da última quarta parte da curva completa.
- Menos de 30 sorteios no recorte resulta em → com “evidência insuficiente”.
- Diferença maior que +0,5 ponto percentual: ↑.
- Diferença menor que −0,5 ponto percentual: ↓.
- Entre os limites: → (“mantendo”).

A seta é descritiva da curva histórica; não afirma que o grupo sairá no próximo sorteio.

## Indicador de ocorrência walk-forward

O modelo candidato é deliberadamente simples e pré-definido:
- 50% da taxa posterior cumulativa;
- 30% da taxa posterior dos últimos até 50 sorteios;
- 20% da taxa posterior da janela recente escolhida (10, 20, 50 ou 107).

Cada previsão histórica é calculada antes de revelar o sorteio seguinte. O teste usa somente o prefixo anterior ao resultado avaliado. O atraso não entra no modelo combinado. Momentum, aceleração, volatilidade e persistência também são avaliados como referências alternativas, não como sinais isolados.

### Referências comparadas

O Brier score do modelo combinado é comparado, fora da amostra, contra:
- chance teórica uniforme;
- frequência cumulativa;
- média dos últimos até 50 sorteios;
- frequência recente;
- baseline condicional ao atraso;
- baseline de momentum (taxa recente extrapolada pela diferença contra a média de 50);
- baseline de aceleração (segunda diferença entre blocos recentes de 10 sorteios);
- baseline ajustado pela volatilidade em blocos não sobrepostos de cinco sorteios;
- baseline de persistência (transição entre ocorrência/ausência anterior e seguinte).

Atraso, momentum, aceleração, volatilidade e persistência são somente referências alternativas; nenhum deles entra isoladamente no modelo combinado.

A comparação usa bootstrap em blocos contíguos de cinco sorteios (800 reamostragens). Os p-values são corrigidos pelo método Benjamini–Hochberg (FDR de 5%) entre os 25 grupos, separadamente para cada referência. O sinal exige que o modelo combinado passe por todas as referências também após essa correção. O sinal só pode ligar quando:
- há pelo menos 50 previsões walk-forward;
- existem pelo menos 8 ocorrências e 8 não ocorrências na amostra avaliada;
- o limite inferior de 95% da melhora do Brier é maior que zero contra todas as referências (inclusive atraso, momentum, aceleração, volatilidade e persistência);
- a probabilidade combinada atual supera em mais de 1 ponto percentual o maior valor entre a taxa cumulativa posterior e a chance teórica.

Caso qualquer condição falhe, o sinal permanece OFF, com o motivo exibido. Atraso sozinho nunca acende a bolinha.

Para posições individuais, a referência teórica é 1/25 = 4%. Para 1º ao 5º, a referência teórica é 1 - (24/25)^5, que supõe independência entre as cinco posições; por isso ela é apenas uma referência. A taxa cumulativa observada também é comparada e exibida.

## Métricas auxiliares

- **Atraso:** sorteios consecutivos sem ocorrência no alvo selecionado.
- **Sequência:** ocorrências ou ausências consecutivas no estado atual.
- **Momentum:** diferença em pontos percentuais entre a taxa recente e a média dos últimos até 50 sorteios.
- **Volatilidade:** desvio-padrão das taxas em blocos não sobrepostos de cinco sorteios.

Essas métricas são diagnósticas; não ligam o indicador por si mesmas.

## Limites de homologação

O código e os testes cobrem a regra, mas a evidência real depende da execução no banco local do Termux. Enquanto o histórico filtrado não cumprir os critérios, o painel deve exibir OFF. Não interpretar ON como certeza, nem OFF como impossibilidade. Não há promessa de ganho ou garantia de resultado.


A correção FDR é feita entre os 25 grupos do alvo e recorte atualmente selecionados. Ela não corrige a seleção repetida de muitos filtros/intervalos pelo usuário; por isso, resultados exploratórios de recortes diferentes não equivalem a uma validação independente pré-registrada.
