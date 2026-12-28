# Correção do estudo: corrida dos 25 animais

## Achado
O gráfico anterior destacava apenas oito linhas, embora o estudo fosse apresentado como corrida entre 25 grupos. O destaque visual não pode ocultar os outros 17.

## Regra de seleção
Para cada alvo (G1, G2, G3, G4, G5 e TODOS), ordenar os 25 grupos pela contagem acumulada ao final da 116ª rodada. Destacar os oito maiores. Empates no limite do oitavo lugar são resolvidos pelo menor número do grupo. A regra é aplicada separadamente a cada alvo; os oito podem variar entre gráficos.

**Todos os 25 grupos aparecem em todos os gráficos, com nome, trajetória, contagem final e posição.** Os oito são realçados; os outros 17 continuam visíveis e listados.

## Contagem
- G1–G5: uma ocorrência por sorteio e posição.
- TODOS: cinco ocorrências por sorteio, uma por posição; não é um sexto prêmio.
- Universo exclusivo PT-RIO regular. Federal e desconhecido são recusados.
- Ordenação por data e horário.
- Sorteio incompleto, conflito, grupo fora de 1–25 e milhar 0000 são recusados.

## Reprodução
O script sistema/scripts/estudo_corrida_25_animais.py lê CSV com draw_date,draw_slot,position,animal_group,universe. Exige 116 eventos completos por padrão e gera seis PNGs, CSV final com 25 grupos, CSV de trajetórias, JSON e relatório Markdown.

Comando:
python sistema/scripts/estudo_corrida_25_animais.py MODELO_DADOS_116_SORTEIOS_580_POSICOES.csv --out saida_corrida_25

## Situação dos dados
O modelo CSV localizado na auditoria está vazio. Portanto, o código corrige regra e apresentação, mas não produz contagens históricas reais sem o CSV original preenchido. Não usar fixtures de teste ou mundos artificiais como dados reais. Até reexecutar as 580 posições verificadas, o estudo permanece PENDENTE DE REPRODUÇÃO e não pode calibrar motores.
