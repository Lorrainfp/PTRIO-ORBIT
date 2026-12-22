# Calendário histórico e cobertura dos cinco prêmios

## Objetivo

Reconstruir, da primeira à última data presente em data/store/data.db, quais extrações PT-RIO aparecem no arquivo mensal de referência e conferir se o ORBIT contém as cinco posições de cada extração.

O calendário não presume que todos os dias ou horários tenham sorteio. A presença do 1º prêmio na matriz diária da referência externa identifica uma extração publicada. O banco local é conferido posição por posição: 1º, 2º, 3º, 4º e 5º.

## Execução no Termux

Na raiz do repositório:

    python3 orbit/calendario_historico.py --root .
    python3 orbit/dashboard.py . site
    termux-open site/index.html

Para baixar novamente as páginas mensais e as páginas diárias consultadas, ignorando o cache:

    python3 orbit/calendario_historico.py --root . --refresh
    python3 orbit/dashboard.py . site
    termux-open site/index.html

Arquivos gerados:
- site/calendario_historico.json: relatório completo, incluindo a investigação de grupo zero.
- site/calendario_historico.csv: uma linha por data e horário esperado/observado, com posições presentes, ausentes, inválidas, duplicadas e extras.
- site/calendario_grupo_zero.csv: evidências detalhadas e cruzamento das linhas com grupo zero.
- reports/calendario_referencia/AAAA-MM.html: cache das páginas mensais externas, fora de data/.
- reports/calendario_referencia/dias/AAAA-MM-DD.html: cache das páginas diárias consultadas para cruzar grupo zero com os cinco prêmios.

## Estados do calendário

- COMPLETE_5_PRIZES: posições 1..5 presentes e coerentes.
- INCOMPLETE_OR_CONFLICT: sorteio identificado, mas há posição ausente, inválida, duplicada, extra ou grupo incompatível com a milhar.
- MISSING_DRAW: a referência aponta a extração, mas não há nenhuma observação local para aquele horário.
- UNEXPECTED_OBSERVED: o banco contém horário que não aparece na matriz externa; exige investigação, não exclusão automática.
- NO_DRAW_IN_REFERENCE: a referência não indica extração própria naquele dia. Não conta como sorteio ausente.
- UNVERIFIED_REFERENCE: a página mensal não foi obtida ou não contém o dia; não se presume que houve ou não houve sorteio.

Uma data NO_DRAW_IN_REFERENCE pode corresponder a feriado, suspensão excepcional ou falta de publicação. O relatório não inventa o motivo. Só um comunicado específico da banca pode confirmar que foi feriado.

## Horários e Federal

O arquivo mensal apresenta a grade realmente publicada em cada data e o 1º prêmio de cada horário. Para investigar grupo zero, a auditoria também consulta a página diária, que contém as posições 1º a 5º; as posições 6º e 7º são ignoradas. A Federal é lida como referência de calendário, mas não entra como apuração própria PT-RIO, porque o parser ORBIT a exclui do histórico operacional.

Os horários externos variam alguns minutos entre fontes. O ORBIT compara o slot operacional HH:00, preservando a regra existente de PTN aos sábados em 19:00. Não cria uma segunda extração por divergência de minutos.

## Grupo zero

A auditoria consulta, em modo somente leitura:
- observações armazenadas com grupo 0 ou fora de 01–25;
- linhas rejeitadas cujo motivo envolve grupo;
- cruzamento de cada ocorrência encontrada com a página diária do mesmo dia, horário e posição (1º a 5º), usando a milhar e o grupo publicados.
- milhar, grupo informado, grupo derivado, fonte, arquivo, posição e motivo.

Classificações:
- confirmed_group_mismatch: a página diária confirma a mesma milhar, mas o grupo publicado diverge do grupo armazenado/informado;
- source_milhar_mismatch: a milhar local diverge da milhar publicada para aquela posição;
- reference_source_inconsistent: a própria página diária informa grupo incompatível com a milhar que publicou; não usar essa página para confirmar a divergência local;
- placeholder_candidate: a página diária foi consultada e não publica resultado naquela posição; é candidato a placeholder, não uma correção automática;
- ambiguous_0000_group_zero: a página diária não pôde ser consultada; não presumir placeholder;
- reference_unverified_slot: a página foi consultada, mas não confirmou a seção/horário; não presumir ausência nem placeholder;
- informed_zero_with_valid_milhar: grupo informado 0, mas a milhar permite calcular um grupo válido;
- invalid_or_unparsed: a linha não permite derivação segura.

O cálculo usa os dois últimos dígitos da milhar: 01–04 = grupo 1, ..., 97–99 e 00 = grupo 25. Portanto, 0000 é uma milhar válida e deriva para o grupo 25 (Vaca). Só a comparação da página diária pode sustentar a classificação de placeholder candidato.

## Integridade e limites

- O módulo abre data/store/data.db com mode=ro; não grava em banco, data/, previsões ou resultados.
- O cache e os relatórios são derivados e ficam fora de data/.
- O arquivo mensal externo é uma referência independente, não um comunicado oficial da banca. Divergência entre referência e banco é sinal para investigar, não autorização para preencher, apagar ou corrigir dados.
- A ausência de uma extração na referência não prova, isoladamente, feriado.
- O histórico externo consultado cobre o Rio desde julho de 2019; o intervalo auditado é limitado ao mínimo/máximo realmente existente em observations local.
- A auditoria não deve ser considerada concluída se houver meses em warnings ou dias UNVERIFIED_REFERENCE.


O comando gera três artefatos derivados em site/: calendario_historico.json, calendario_historico.csv e calendario_grupo_zero.csv. O CSV de grupo zero preserva data, horário, posição, milhar, grupo informado/derivado, classificação, grupo/milhar da referência diária, URL, arquivo de origem e motivo. Os caches mensais e diários ficam em reports/calendario_referencia/ e nunca em data/.

O CSV forense inclui também o SHA-256 da página diária por linha, quando disponível. A página diária só é aceita como referência de grupo se o grupo nela publicado for coerente com a milhar publicada.


## Feriados nacionais e pontos facultativos

O calendário histórico também classifica cada data com metadados legais, sem alterar a grade de apurações:

- Feriados nacionais fixos: 1º de janeiro; 21 de abril; 1º de maio; 7 de setembro; 12 de outubro; 2 de novembro; 15 de novembro; 20 de novembro; 25 de dezembro.
- 20 de novembro é feriado nacional por força da Lei 14.759/2023.
- Paixão de Cristo é tratada separadamente como feriado religioso sujeito à declaração municipal, conforme art. 2º da Lei 9.093/1995. A Portaria MGI de 2026 também a lista no calendário federal daquele ano.
- Pontos facultativos federais são registrados somente para 2026, conforme Portaria MGI 11.460/2025. Não são extrapolados para outros anos nem convertidos em feriados.
- Feriados estaduais e municipais não são inferidos pelo calendário nacional; precisam de fonte legal própria e escopo territorial explícito.

**Regra de segurança:** feriado, ponto facultativo, ausência de extração na referência e horário inexistente são fatos diferentes. Nenhuma classificação de feriado cancela ou cria uma apuração. A existência do sorteio continua sendo determinada pela evidência da grade PT-RIO e pelas fontes históricas.
