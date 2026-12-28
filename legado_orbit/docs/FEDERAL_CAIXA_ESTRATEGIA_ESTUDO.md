# Resultados Federais publicados pelo PT-RIO ORBIT — fonte, calendário e método

## 1. Papel da Federal no jogo do bicho

A Federal é uma modalidade/fonte de resultado utilizada pelo próprio jogo do bicho. O ORBIT integra esses resultados à mesma visão operacional das extrações regulares, mantendo a origem Federal identificada para auditoria. Não cria um aplicativo nem uma tabela de palpites separada.

Cada um dos cinco prêmios é convertido em:
- bilhete completo, quando a fonte o fornece;
- milhar: quatro últimos algarismos, preservando zeros à esquerda;
- dezena: dois últimos algarismos da milhar;
- grupo: 00 corresponde ao grupo 25; de 01 a 99, grupo = floor((dezena - 1) / 4) + 1.

As posições são G1–G5. A origem, o concurso, a série, a data, a posição, o bilhete quando disponível, a URL e o hash da captura permanecem preservados. A fonte secundária permanece PROVISÓRIA até conferência independente.

## 2. Fonte de dados — página de resultados do próprio PT-RIO

A atualização automática consulta exclusivamente a página pública do próprio PT-RIO:

`https://ptrio.inf.br/loteria-federal-jogo-do-bicho/`

O coletor preserva o HTML bruto, URL e SHA-256; extrai apenas as posições 1º a 5º que aparecem nos blocos de resultado. O 6º e 7º são valores derivados (soma/multiplicação), e os prêmios 6º a 10º exibidos em quadros ampliados não entram no universo principal. O identificador interno do evento combina data e hora e não é apresentado como número oficial de concurso.

**O coletor não consulta o portal da CAIXA, não chama endpoint da CAIXA e não usa CSV/feed de terceiros.** A classificação permanece provisória porque a página é uma publicação informativa do PT-RIO, não autenticação independente do sorteio.

## 3. Calendário semanal e calendário mensal

O calendário é calculado a partir das datas efetivas dos concursos encontrados no feed. O campo `dia_semana` fornecido pelo CSV é comparado com o dia calculado a partir da data. Divergência interrompe a importação daquele arquivo, em vez de marcar o dia incorreto. Quando a fonte não fornece o dia da semana, o sistema o deriva da data e identifica essa condição.

O calendário histórico é derivado prioritariamente dos blocos efetivos publicados na página Federal do PT-RIO. A regra observada é:
- Até 02/11/2025: quarta-feira e sábado, 19h.
- De 03/11/2025 a 18/07/2026: quarta-feira e sábado, 20h.
- A partir de 19/07/2026: quarta-feira, 20h; domingo, 11h. Essa mudança é comprovada por blocos publicados na própria página do PT-RIO (19/07, 22/07, 26/07 e 29/07/2026), embora a introdução textual da mesma página ainda mencione a regra antiga de quarta/sábado.
- Exceções são identificadas prioritariamente pelo número do concurso, não apenas pela data. A correção de data preserva `data_fonte` e registra `data_corrigida_por_concurso`; a data civil corrigida alimenta o calendário.
- Exceções atualmente cadastradas: 6074 = 14/06/2026 às 11h; 6077 = 25/06/2026 às 08h30; 6118 = 16/11/2026 às 20h; 6127 = 19/12/2026 às 21h. As exceções informadas pelo operador ficam identificadas como tal até receberem URL/fonte documental.
- Datas fora das regras e sem horário individual ficam como pendentes; não recebem horário presumido.

O painel apresenta:
1. uma matriz de quantidade de concursos por dia da semana e horário;
2. calendários mensais com marcação somente nos dias em que há evento Federal registrado;
3. a data civil de Brasília (`America/Sao_Paulo`), o dia da semana, o horário, a origem e G1–G5 na tabela operacional;
4. os eventos sem horário homologado como pendentes e fora do treinamento temporal.

O calendário não pinta automaticamente todas as quartas, sábados ou domingos. Marca somente datas reais existentes no histórico, para não sugerir sorteios que não ocorreram. O evento de 19/12/2026 permanece visível, mas sem horário homologado: a página PT-RIO capturada mostra 20h, enquanto a referência previamente informada pelo operador é 21h. Até resolver essa divergência, o evento fica fora do treinamento temporal.

## 4. Estratégias e integridade

A Federal alimenta o histórico do jogo do bicho, mas os cálculos walk-forward continuam segmentados por origem. Isso impede que frequências, atrasos, repetições ou resultados de uma extração sejam emprestados a outra com calendário diferente.

- PT-RIO regular: eventos regulares com data, horário e cinco posições consistentes.
- Resultados derivados da Federal: cinco posições por concurso/série, com dia da semana validado e horário do calendário histórico quando disponível.
- Desconhecida: registros sem comprovação suficiente, mantidos em quarentena ou em índice separado.

Eventos incompletos, conflitantes, duplicados ou sem horário homologado não entram no treinamento sensível ao tempo. Os dados originais não são sobrescritos. A importação é idempotente e as atribuições corrigidas recebem nova versão.

## 5. Cobertura histórica conhecida

A coleta atual é limitada aos eventos que a página do PT-RIO efetivamente disponibiliza no momento da captura. Não se declara cobertura completa desde 2023 nem se reaproveita como histórico ativo o CSV de terceiros. Cada execução registra o número de eventos e a data/hora da captura.

A integridade do arquivo e o hash comprovam qual arquivo foi importado, não autenticam por si só o resultado. Por isso, os registros permanecem provisórios até conferência independente.

## 6. Correções de calendário e séries especiais

As correções de data/horário são gravadas como novas observações append-only. O registro original permanece disponível para auditoria; na reconstrução do evento, a versão mais recente prevalece somente quando os cinco prêmios continuam idênticos. Se uma posição divergir entre versões ou séries, o evento é marcado como conflito e fica fora do treino.

Para o concurso 6128 (Federal de Natal), a importação deve resultar em cinco posições G1–G5. Quando o feed apresentar duas séries com o mesmo prêmio por posição, as linhas repetidas são agregadas e a lista de séries de origem é preservada. Se as séries trouxerem milhares diferentes para a mesma posição, a importação falha para evitar escolher um resultado arbitrariamente. A validação automática do workflow confere a contagem de cinco prêmios assim que o concurso aparecer no feed; não são inventados resultados antes da publicação.

Datas e horários são datas civis/horas de Brasília, sem deslocamento de UTC. Horários pendentes podem gerar alerta Telegram quando os Secrets `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID` estiverem configurados no repositório; a mensagem lista os concursos pendentes e as opções de horário para conferência.
