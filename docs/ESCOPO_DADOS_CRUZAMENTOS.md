# Governança dos dados e cruzamentos — PT-RIO ORBIT

## Objetivo

O painel, o antequadro local, o livro de previsões e os relatórios devem ser tratados como interfaces de um único sistema analítico. Nenhum cruzamento pode ser interpretado sem declarar sua população, origem, período, regra de inclusão e limitações.

## Dimensões que não podem ser confundidas

- **Banca**: campo normalizado gravado em `observations.banca`. Os parsers PT-RIO atuais normalizam esse campo para `PT-RIO`.
- **Fonte**: origem do arquivo bruto, preservada em `raw_sources.source_name` e ligada à observação por `observations.raw_id`.
- **Sorteio**: chave operacional `draw_date + draw_time`; posição/prêmio é 1..5.
- **Observação**: uma posição publicada por uma fonte. Não é automaticamente um resultado confirmado.
- **Resultado limpo**: observação fora da quarentena, disponível em `v_clean_results`.
- **Previsão**: registro imutável do livro-razão, com método, alvo, k, horário-alvo, histórico de entrada, cutoff e hash de entrada.
- **Cruzamento**: cálculo que combina duas ou mais dimensões e precisa registrar a população exata usada.

## Regras de alimentação

1. Preservar o arquivo bruto e seu SHA-256 antes de interpretar o conteúdo.
2. Registrar o nome da fonte original; não substituir a fonte pelo nome normalizado da banca.
3. Validar data, horário, posição, milhar e grupo derivado. Linha rejeitada permanece rejeitada com motivo.
4. Não escolher uma fonte vencedora silenciosamente quando houver divergência. As observações conflitantes permanecem em quarentena.
5. Para métricas que exigem o sorteio completo, exigir exatamente uma observação limpa e não ambígua para cada posição 1..5.
6. Resultado parcial, pendente, divergente ou ausente não pode ser convertido em erro de previsão.
7. O alvo estatístico deve ser explícito: G1 = grupo do primeiro prêmio; G5 legado = presença em qualquer um dos cinco prêmios. O rótulo agregado deve ser apresentado como **1º ao 5º**, sem reescrever o histórico nesta etapa.
8. Não comparar previsões com resultados sem respeitar o horário de corte e a ordem temporal. O backtest usa somente o histórico anterior ao sorteio-alvo.
9. Toda nova hipótese ou cruzamento deve declarar previamente população, período, variável de resposta, método, tamanho amostral, referência aleatória e correção por testes múltiplos, quando aplicável.
10. Não atribuir desempenho a uma banca ou fonte se o livro de previsões não guardar uma ligação auditável entre previsão, fonte/banca e resultado usado na pontuação.

## Escopo atual dos componentes

| Componente | População efetivamente usada | Filtros aplicáveis |
|---|---|---|
| Resultados por banca/fonte | Observações limpas, agrupadas por banca, fonte, data, hora e posição | Banca, fonte, data, dia da semana, dia do mês; prêmio altera a coluna exibida |
| Ranking de frequência posicional | Sorteios completos e não ambíguos mais recentes | Janela fixa no código; não herda filtros de banca/fonte |
| Comparador pareado | Sorteios completos e não ambíguos de todo o histórico disponível | Alvo 1º prêmio/1º ao 5º e exatamente dois grupos; não herda filtros de banca/fonte |
| Propagação | BACKTEST, k=3, quatro métodos presentes no mesmo sorteio | Alvo 1º prêmio/1º ao 5º e janela móvel; não é filtrável por banca/fonte porque o livro de previsões não registra essa dimensão |
| H1 | LIVE, gap_v1, G1, k=3, após o evento de pré-registro | Não herda filtros visuais; hipótese fixa |
| Desempenho LIVE | Previsões LIVE com outcome registrado | Agrupamento por método/alvo/k; pendentes não entram como erro |
| Antequadro integrado ao painel institucional | Livro de previsões e resultados lidos diretamente | Filtros interativos próprios; os filtros de resultados por banca/fonte não se propagam para o antequadro |

## Regras para novos cruzamentos

Antes de implementar um cruzamento por fonte, banca, dia, horário, posição, método ou grupo, verificar se a chave existe em ambos os lados da relação. Se não existir, primeiro ampliar o esquema de proveniência de forma versionada e auditável; não inferir a relação pelo nome, horário aproximado ou proximidade de registros.

A inclusão de uma nova dimensão exige:
- versão de esquema e migração não destrutiva;
- preservação das linhas históricas e hashes anteriores;
- testes com dados sintéticos em que o resultado esperado é conhecido;
- teste de ausência, duplicidade, conflito e dado parcial;
- validação fora da amostra quando houver hipótese de desempenho;
- documentação do denominador e dos registros excluídos.

## Limitação explícita desta entrega

Esta etapa separa visualmente banca normalizada e fonte original na seção de resultados e centraliza o catálogo de grupos. Ela **não** transforma os filtros dessa seção em filtros globais e **não** cria desempenho por fonte/banca. Esses passos exigem uma camada de consulta compartilhada entre as duas interfaces e uma relação de proveniência entre previsões e resultados. Até isso existir e ser testado, essas análises devem permanecer identificadas como não filtradas por fonte/banca.
