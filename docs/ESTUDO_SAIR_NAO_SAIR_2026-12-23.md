# Estudo de permanência no grupo de mais frequentes

## Escopo

O cálculo é executado separadamente para cada universo filtrado e para cada alvo: G1, G2, G3, G4, G5 e TODOS (agregação das cinco posições).

A ordem é: filtros categóricos -> ordenação cronológica -> janela percentual escolhida -> cálculos. Não se reutilizam amostras entre alvos.

## Duas saídas independentes

- **Seta:** movimento descritivo da posição no ranking ao longo dos recortes cronológicos.
- **Semáforo:** para grupos atualmente dentro do Top N, classifica SAIR ou NÃO SAIR. O Top N é configurável (3, 5, 6 ou 10; padrão 6).

Grupos atualmente fora do Top N não recebem uma classificação de permanência. A interface informa que estão fora do grupo.

## Modelo walk-forward

1. A janela de referência do modelo é calculada a partir da própria amostra selecionada: w = max(5, min(30, floor(n/5))).
2. Cada origem histórica usa apenas os w eventos anteriores para obter posição e direção recente do ranking.
3. O resultado é medido nos w eventos seguintes: o grupo saiu ou permaneceu no Top N.
4. Os casos de treino são comparados por faixa de posição (interior, borda, próximo ou distante) e direção (subindo, caindo ou estável).
5. Para a previsão atual, somente casos cujo resultado futuro já terminou antes do início da janela atual são elegíveis.
6. São exigidos pelo menos 20 casos comparáveis. O semáforo vermelho só é emitido quando todo o intervalo de Wilson de 95% para a taxa de saída está acima de 50%; o verde só quando todo o intervalo está abaixo de 50%. Caso contrário, a saída é SEM BASE ou SEM DECISÃO.

## Validação

A avaliação walk-forward percorre origens históricas em ordem temporal. Em cada origem, o treino só pode conter casos cujo horizonte futuro já tenha terminado antes daquela origem. São contabilizadas apenas decisões cujo intervalo de Wilson ficou inteiramente de um lado de 50%.

A taxa de acerto exibida é descritiva e depende do tamanho e da composição do recorte. Ela não é promessa de desempenho futuro nem prova de vantagem estatística. O horizonte equivale a w eventos do recorte filtrado.

## Limitações explícitas

- O modelo estima permanência dentro do Top N; não prevê entrada para grupos que já estão fora.
- A ordenação de empates usa o número do grupo como desempate determinístico.
- Amostras pequenas, filtros muito restritivos ou poucas transições comparáveis devem resultar em SEM BASE/SEM DECISÃO.
- Dados históricos conflitantes já excluídos pelo mecanismo de deduplicação não são reinseridos nem corrigidos por este módulo.
- O estudo não altera bancos, rotinas de coleta, motor de palpites ou integração Telegram.