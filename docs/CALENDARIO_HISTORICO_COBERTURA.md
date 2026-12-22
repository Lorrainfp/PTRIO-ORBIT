# Calendário histórico e cobertura dos cinco prêmios

## Objetivo

Reconstruir, da primeira à última data presente em data/store/data.db, quais extrações PT-RIO aparecem no arquivo mensal de referência e conferir se o ORBIT contém as cinco posições de cada extração.

O calendário não presume que todos os dias ou horários tenham sorteio. A presença do 1º prêmio na matriz diária da referência externa identifica uma extração publicada. O banco local é conferido posição por posição: 1º, 2º, 3º, 4º e 5º.

## Execução no Termux

Na raiz do repositório:

    python3 orbit/calendario_historico.py --root .
    python3 orbit/dashboard.py . site
    termux-open site/index.html

Para baixar novamente as páginas mensais, ignorando o cache:

    python3 orbit/calendario_historico.py --root . --refresh
    python3 orbit/dashboard.py . site
    termux-open site/index.html

Arquivos gerados:
- site/calendario_historico.json: relatório completo, incluindo a investigação de grupo zero.
- site/calendario_historico.csv: uma linha por data e horário esperado/observado, com posições presentes, ausentes e inválidas.
- reports/calendario_referencia/AAAA-MM.html: cache das páginas mensais externas, fora de data/.

## Estados do calendário

- COMPLETE_5_PRIZES: posições 1..5 presentes e coerentes.
- INCOMPLETE_OR_CONFLICT: sorteio identificado, mas há posição ausente, duplicidade conflitante ou grupo incompatível com a milhar.
- MISSING_DRAW: a referência aponta a extração, mas não há observações válidas no banco.
- UNEXPECTED_OBSERVED: o banco contém horário que não aparece na matriz externa; exige investigação, não exclusão automática.
- NO_DRAW_IN_REFERENCE: a referência não indica extração própria naquele dia. Não conta como sorteio ausente.
- UNVERIFIED_REFERENCE: a página mensal não foi obtida ou não contém o dia; não se presume que houve ou não houve sorteio.

Uma data NO_DRAW_IN_REFERENCE pode corresponder a feriado, suspensão excepcional ou falta de publicação. O relatório não inventa o motivo. Só um comunicado específico da banca pode confirmar que foi feriado.

## Horários e Federal

O arquivo mensal apresenta a grade realmente publicada em cada data, permitindo refletir mudanças históricas sem aplicar a grade atual retroativamente. A Federal é lida como referência de calendário, mas não entra como apuração própria PT-RIO, porque o parser ORBIT a exclui do histórico operacional.

Os horários externos variam alguns minutos entre fontes. O ORBIT compara o slot operacional HH:00, preservando a regra existente de PTN aos sábados em 19:00. Não cria uma segunda extração por divergência de minutos.

## Grupo zero

A auditoria consulta, em modo somente leitura:
- observações armazenadas com grupo fora de 01–25;
- linhas rejeitadas cujo motivo envolve grupo;
- milhar, grupo informado, grupo derivado, fonte, arquivo, posição e motivo.

Classificações:
- placeholder_0000: 0000-0 é placeholder/ausência de resultado, não grupo 25;
- informed_zero_with_valid_milhar: grupo informado 0, mas a milhar permite calcular um grupo válido;
- group_mismatch: grupo informado diverge do grupo derivado;
- invalid_or_unparsed: a linha não permite derivação segura.

O cálculo usa os dois últimos dígitos da milhar: 01–04 = grupo 1, ..., 97–99 e 00 = grupo 25. 0000 é excluído antes dessa regra.

## Integridade e limites

- O módulo abre data/store/data.db com mode=ro; não grava em banco, data/, previsões ou resultados.
- O cache e os relatórios são derivados e ficam fora de data/.
- O arquivo mensal externo é uma referência independente, não um comunicado oficial da banca. Divergência entre referência e banco é sinal para investigar, não autorização para preencher, apagar ou corrigir dados.
- A ausência de uma extração na referência não prova, isoladamente, feriado.
- O histórico externo consultado cobre o Rio desde julho de 2019; o intervalo auditado é limitado ao mínimo/máximo realmente existente no v_clean_results local.
- A auditoria não deve ser considerada concluída se houver meses em warnings ou dias UNVERIFIED_REFERENCE.
