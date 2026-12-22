# Continuidade completa do PT-RIO ORBIT

Atualizado em 22/12/2026. Documento de passagem para o titular e para qualquer IA que continue o trabalho. Não contém tokens, valores de segredos ou credenciais.

## Regra de segurança e governança

- Não mesclar PR, publicar painel, ativar Telegram/poller ou alterar credenciais sem autorização explícita do titular.
- A pasta data/ é fonte original e permanece somente leitura. Auditorias geram relatórios derivados fora de data/.
- Não transformar ausência de registro, divergência, resultado pendente ou fonte indisponível em acerto, erro ou evidência.
- Não inferir probabilidade por atraso isolado. Curva de frequência e ocorrência são análises diferentes.
- Comparações entre grupos são estritamente pareadas: dois grupos por comparação. Uma referência contra vários grupos significa pares independentes, nunca uma comparação simultânea de três ou mais grupos.

## Pull requests e continuidade

| PR | Estado consultado | Conteúdo e decisão de continuidade |
|---|---|---|
| #23 | Aberta, draft, não mesclada | Catálogo central de 25 grupos e emojis. O catálogo foi portado para esta branch; conferir e evitar mescla cega da PR antiga. |
| #27 | Aberta, draft, não mesclada | Proveniência e escopos analíticos. O filtro banca/fonte e a documentação de escopos foram portados parcialmente. O núcleo compartilhado de filtros e proveniência ponta a ponta continua pendente. |
| #28 | Aberta, não draft, não mesclada | Painel executivo, logs e governança. Auditar cada arquivo antes de portar; não assumir que o conteúdo da PR está integrado. |
| #32 | Aberta, draft, não mesclada | Integração Termux/Telegram. Telegram está suspenso por decisão anterior; não reativar nem mesclar esta PR enquanto a suspensão permanecer. |
| #35 | Aberta, não draft, não mesclada | Unificação de consultas e painel no Termux. Comparar com a entrada visual única desta branch; não reintroduzir telas paralelas. |
| #36 | Aberta, não draft, não mesclada | Painel único e contrato público para IA. O recorte seguro de menu único foi portado parcialmente; não mesclar cegamente. |
| #49 | Aberta, draft, não mesclada | G1–G5 posicionais, X5 agregado, palpites e filtros cronológicos. Continua pendente de revisão/homologação. |
| #50 | Fechada, mesclada na branch da PR #49 | Foi incorporada à branch da PR #49, não à main. Não declarar o conteúdo como publicado em produção. |
| #51 | Aberta, não mesclada | Calendário histórico, auditoria do grupo zero, curva/ocorrência, catálogo, filtro de fonte e painel único. Conferir CI no HEAD atual. |

A issue #46 é o backlog canônico P0/P1: https://github.com/Lorrainfp/PTRIO-ORBIT/issues/46

## Implementado ou portado nesta branch/PR #51

1. Contrato semântico G1–G5 posicionais e X5 agregado, com rótulos visíveis 1º prêmio, 2º prêmio, 3º prêmio, 4º prêmio, 5º prêmio e 1º ao 5º.
2. Catálogo único orbit/grupos.py com 25 nomes e emojis; Avestruz = 🐦. painel_inst.py consome o catálogo, com import compatível com execução do dashboard no diretório orbit/.
3. Resultados por banca normalizada e fonte original, com filtros independentes na seção de resultados. Isso ainda não é um filtro global compartilhado por todas as análises.
4. Calendário de cobertura entre a primeira e a última observação local, por data/horário e cinco posições obrigatórias. O arquivo mensal define se houve extração; a ausência de sorteio não é contada como falha de cobertura. COR só entra nos dias/horários em que a referência indica extração.
5. Identificação de posições ausentes, inválidas, duplicadas (inclusive duplicatas idênticas) e extras fora de 1º a 5º.
6. Auditoria do grupo zero: deriva grupo pela milhar, consulta página diária, valida a própria referência contra a milhar, preserva ambiguidade quando a página/horário não pode ser verificado e exporta CSV forense com URL e SHA-256.
7. 0000 é milhar válida e deriva para grupo 25. Só é placeholder candidato se a seção/horário estiver confirmada e a posição não tiver resultado publicado.
8. Cache de páginas mensais/diárias com validade e fallback explícito para cache antigo; progresso percentual e ETA. O dashboard atualiza o calendário antes de montar o painel.
9. Painel visual único no menu e no hub. tela.py e painel2.py permanecem no repositório por compatibilidade, mas não são entradas visuais do menu oficial.
10. Remoção da seção de gráficos individuais redundantes “Evolução acumulada por combinação”; mantém o comparador pareado ativo e a seção de propagação como estudo exploratório.
11. Curva com três estados (↑, →, ↓) e indicador independente de ocorrência (ON/OFF). O ON exige walk-forward, amostra mínima, comparação com referências, bootstrap e FDR; atraso sozinho não liga o indicador.
12. Acertos recentes exibidos separadamente, com alvo e posição corretos; o G5 legado é mostrado como agregado 1º ao 5º, nunca como quinto prêmio.

## Pendências P0 — não declarar concluídas

1. Auditoria local real no Termux: conferir data/store/data.db, data/lab/lab.db, observations, rejected_rows, raw_sources, arquivos brutos, hashes e cobertura. O assistente não tem acesso ao banco local do celular.
2. Resolver a proveniência dos eventos divergentes já reportados em auditoria anterior (20 divergências) e os arquivos brutos sem linhas importadas (25 arquivos). Esses números precisam ser recontados no banco atual; não presumir que continuam iguais.
3. Distinguir duplicata de coleta, confirmação independente e correção de fonte. Deduplicar apenas na camada lógica; nunca apagar evidência bruta.
4. Criar auditor independente de replay temporal: congelar população e dados por corte, separar treino/seleção/validação/OOS, impedir vazamento futuro, registrar previsões antes do resultado e avançar cronologicamente.
5. Livro de previsões append-only: vínculo a fonte, horário, alvo, grupos, versão de estratégia e resultado observado; não preencher resultados manualmente.
6. Núcleo compartilhado de escopos e filtros para painel, antequadro, ranking, comparador, coocorrência, calendário e relatórios. Hoje o filtro banca/fonte existe apenas na seção de resultados; não propagar para outros módulos sem contrato.
7. Homologar G1–G5/X5 em todos os consumidores legados. O G5 de banco V1 significa agregado; o G5 posicional novo significa quinto prêmio; usar adaptador para converter legado G5 em X5 sem reescrever dados originais.
8. Exibir, junto a cada taxa, período, tamanho da amostra, universo, denominador e referência de chance. Não misturar denominadores posicionais (n) com agregado (5n).
9. Paginação/exportação integral dos relatórios longos; não limitar silenciosamente a 120 registros.
10. Teste de ponta a ponta com banco real, calendário completo, horários especiais de sábado, feriados e exceções da banca; confirmar que a agenda mensal é a referência de dias sem sorteio.

## Pendências P1 / explicitamente suspensas

- Telegram, entrega automática, poller e callbacks permanecem suspensos. Não reativar por meio das PRs antigas #32 ou #36.
- Propagação/coocorrência permanece exploratória até teste temporal, hipótese nula, amostra, múltiplas comparações e desempenho OOS documentados.
- A validação do indicador de ocorrência em múltiplos recortes continua sujeita a exploração repetida; não tratar o sinal como certeza.
- Confirmar os dois gráficos que o titular pediu retirar se a identificação visual divergir da seção removida nesta PR. A remoção atual é da seção “Evolução acumulada por combinação”.

## Execução local e artefatos

No diretório raiz do repositório:

    python3 orbit/calendario_historico.py --root . --output site
    python3 orbit/dashboard.py . site
    termux-open site/index.html

A geração normal do dashboard chama a auditoria do calendário automaticamente. Os artefatos são:
- site/calendario_historico.json
- site/calendario_historico.csv
- site/calendario_grupo_zero.csv
- Cache externo em reports/calendario_referencia/

Se for necessário forçar atualização das referências, executar:
    python3 orbit/calendario_historico.py --root . --output site --refresh

Não executar a auditoria em modo de escrita no banco original.

## Critério de conclusão

Uma tarefa só muda para concluída depois de: código revisado, testes reproduzíveis, CI verde no HEAD atual, auditoria real quando depende do banco local, documentação atualizada e ausência de alteração em data/. Nenhuma PR é mesclada sem autorização explícita do titular.
