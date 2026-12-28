# PT-RIO ORBIT — Relatório de auditoria técnica e situação encontrada
**Data da inspeção:** 28/12/2026  
**Referência inspecionada:** branch main no momento da leitura  
**Escopo:** leitura estática de documentação, painel web e Edge Function run-engines.  
**Limite:** esta inspeção não executou testes, migrações, deploy, coleta ou homologação de produção.

## 1. Parecer executivo
**Resultado: NÃO HOMOLOGADO INTEGRALMENTE.**

Há infraestrutura e documentação preparatórias relevantes, mas a execução atual de motores não cumpre o contrato de oito palpites independentes por horário. A implementação mistura sinais descritivos com scores usados como se fossem distribuições, mantém o sintético dentro do catálogo de oito identificadores e o exclui da geração de previsões, enquanto o controle uniforme é um identificador separado. A função grava duas seleções por previsão, não um único grupo. O fluxo consultado processa apenas PTI_REGULAR. A interface busca apenas um subconjunto de execuções e apresenta indicadores técnicos que não são equivalentes ao desempenho real de palpites apurados.

Não é seguro declarar o sistema pronto, nem declarar que probabilidades dos motores estão calibradas.

## 2. Evidências examinadas
- `sistema/DATABOOK_E_OPERACAO.md`
- `sistema/PLANO_HOMOLOGACAO.md`
- `sistema/ESPECIFICACAO_MOTORES.md`
- `sistema/app.js`
- `supabase/functions/run-engines/index.ts`
- `supabase/config.toml`
- `supabase/migrations/202612280003_synthetic_reference_calibration.sql`

Hashes de blobs lidos na main:
- DataBook: `112230ee1c9ad03d0dbd7c6fb99a7b7acba2bef0`
- Plano de homologação: `bbdc92c2bb973836c1f2bd4125c4275f840668f0`
- Especificação motores: `4aa08b6c2ea80dabd06741730a2db6004d2de14a`
- app.js: `517dac4c035cc277a8f23248a2096032837390f8`
- run-engines: `22baf406543f0bac603e9216898ae2d3e5074853`
- config.toml: `22b34f86a46a7744db5e9e8bfd45974f3736aaf9`
- referências sintéticas: `75677490c6499e9440e137e342a35f7e2cf915e7`

## 3. Achados críticos

### A-01 — Sintético modelado como um dos oito motores
**Evidência:** `engineIds` contém `synthetic_to_real_v1` na posição 7; o loop de geração de previsões faz `if(engine===engineIds[6]) continue`.
**Impacto:** o desenho confunde camada de calibração com motor preditivo. A função atualmente gera previsões para os outros sete identificadores, não oito palpites independentes.
**Correção:** retirar `synthetic_to_real_v1` da lista de motores preditivos; transformá-lo em serviço transversal de referência/calibração. Definir o oitavo motor de pesquisa/validação separado do controle uniforme. O controle uniforme deve permanecer baseline, não ser contado como estratégia descoberta.
**Critério:** teste de contrato demonstra oito motores de estudo e uma camada sintética transversal; cada motor produz uma previsão, e o controle uniforme é avaliado em coluna própria.

### A-02 — Semânticas de score incompatíveis são persistidas juntas
**Evidência em `scoresFor`:**
- frequência retorna proporções suavizadas;
- trajetória retorna inclinações;
- equilíbrio retorna resíduos padronizados;
- dependência retorna probabilidades condicionais;
- entropia multiplica vetor de probabilidades por fator escalar;
- tendências retornam diferenças entre janelas;
- sintético e aleatório retornam vetores uniformes.
**Impacto:** os campos `score` não possuem semântica comum. Inclinação, desvio e delta de janela não são probabilidades. A saída do motor de entropia pode não somar 1. Vetor uniforme do sintético não representa previsão.
**Correção:** armazenar tipo/unidade do score e proibir conversão implícita; cada motor deve ter estimador de probabilidade treinado e validado ou ser marcado DESCRIPTIVE/EXPERIMENTAL. Normalizar e calibrar fora da amostra.
**Critério:** testes para todos os motores verificam domínio [0,1], soma 1, ausência de NaN e calibração independente; se não calibrado, o painel não exibe “probabilidade válida”.

### A-03 — Dois grupos selecionados por previsão
**Evidência:** `selected=ordered.slice(0,2)`; `selection_size:2`; texto de pré-registro diz “seleção principal de dois grupos”.
**Impacto:** contradiz o requisito de um palpite por motor/horário/alvo.
**Correção:** uma seleção única (`selected_group`) e 25 scores/probabilidades arquivados. Top-3/Top-2 podem existir como análises secundárias, nunca como palpite oficial principal.
**Critério:** unicidade por universo/data/slot/alvo/motor/versão; uma única escolha auditável.

### A-04 — O fluxo de motores só consulta PTI_REGULAR
**Evidência:** `const universes=["PTI_REGULAR"]`.
**Impacto:** Federal não percorre a mesma cadeia de execução, previsão e avaliação. Não há operação completa de segundo universo nesta função.
**Correção:** implementar adaptadores e execuções independentes por universo, com validação explícita de fonte Federal e sem misturar populações.
**Critério:** testes negativos provam que evento Federal nunca entra em dataset PT-RIO e vice-versa.

### A-05 — Previsão depende de calendário e chaves de execução que podem faltar
**Evidência:** a previsão futura exige regra VALIDATED ou calendário observado PROVISIONAL e procura `runMap[engine|target|slot]`; se não houver execução para slot, não há palpite.
**Impacto:** bateria pode ficar incompleta sem uma falha operacional claramente exposta. O loop de previsão pode omitir motores/alvos silenciosamente.
**Correção:** criar registro de bateria esperada por horário; persistir sucesso/falha/ausência de cada motor; não ocultar previsões faltantes; calendário provisório deve permanecer marcado.
**Critério:** teste injeta falha de um motor e confirma status PARTIAL, alerta e preservação das demais previsões.

### A-06 — A função de trajetória é custosa e calcula curvas repetidas
**Evidência:** a cada evento atualiza contadores e adiciona 25 contagens acumuladas em arrays; depois calcula slope para cada grupo. A função é chamada repetidamente por alvo, slot e motor.
**Impacto:** trabalho repetido e uso de memória desnecessários em históricos crescentes.
**Correção:** um passe por série para construir prefix sums/estatísticas suficientes; cache por snapshot/escopo/versão; lote e limite de memória.
**Critério:** benchmark com histórico crescente mede tempo e memória; igualdade de resultados contra implementação de referência.

## 4. Achados altos

### A-07 — Walk-forward usa escores sem garantir distribuição válida
**Evidência:** `logLossForEngine` aplica `scoresFor` diretamente ao outcome; log-loss usa `Math.max(1e-12, probs[y])`, sem verificar soma 1 ou semântica.
**Impacto:** a métrica pode ser numericamente calculável, mas estatisticamente inválida para trajetória, equilíbrio e tendência.
**Correção:** exigir vetor probabilístico válido; scores descritivos não entram em log-loss até calibração treinada e avaliada fora da amostra.
**Critério:** teste rejeita scores não normalizados e confirma métricas apenas para modelos elegíveis.

### A-08 — TODOS é concatenado como uma série de cinco posições
**Evidência:** para TODOS, o código empilha G1–G5 de cada evento em uma série e calcula transições/entropia/log-loss nessa sequência.
**Impacto:** transições artificiais entre posições de um mesmo evento e entre fronteiras de eventos podem contaminar interpretações temporais. A previsão de presença no evento tem denominador e baseline diferentes.
**Correção:** manter dois datasets: agregado descritivo de ocorrências e estrutura por evento/posição; modelar presença em qualquer G1–G5 com baseline próprio.
**Critério:** testes provam que a transição temporal só usa a unidade temporal definida e que TODOS é avaliado por evento.

### A-09 — Slot agregado e slot individual misturados na mesma bateria
**Evidência:** slots é construído como [null, ...slotValues]; execução agrega todos os slots e depois calcula slots individuais.
**Impacto:** métricas globais podem ser interpretadas como métricas por horário, e custo de execução é multiplicado.
**Correção:** identificar explicitamente escopo ALL_SLOTS e não o tratar como previsão de horário. Separar estudos agregados de previsão por horário.
**Critério:** cada registro traz escopo e o painel nunca rotula ALL_SLOTS como horário.

### A-10 — IDs determinísticos podem impedir novas execuções do mesmo dia
**Evidência:** runId usa motor, versão, modo, universo, alvo, slot, dia e hash; cutoffAt é calculado antes da inserção; conflito ignora duplicata.
**Impacto:** reexecução com mesmo dataset/dia pode reutilizar o registro anterior e manter cutoff original; a rotina lê cutoff persistido, o que é bom para repetibilidade, mas não representa nova tentativa. Falhas parciais e revisões não têm identidade própria.
**Correção:** separar run lógico de tentativa; attempt_id único; snapshot idempotente; preservar falha/reexecução e motivo.
**Critério:** reexecução não duplica previsões, mas gera tentativa rastreável.

### A-11 — Painel lê somente execuções agregadas e um conjunto parcial de previsões
**Evidência em `app.js`: `orbit_engine_dashboard?...slot=is.null...limit=48`; previsões carregadas com data futura e limit 1000, depois filtradas para apenas o primeiro target_date/target_slot; forecast scores limit 5000.
**Impacto:** o painel não representa bateria completa por horário, pode omitir previsões posteriores e não mostra desempenho de apuração histórica abrangente.
**Correção:** API paginada por filtros de escopo; visão Hoje e histórico de previsões/apuração; não reduzir a lista a um único horário sem explicitar.
**Critério:** comparação automatizada entre registros no banco e totais apresentados.

### A-12 — Filtro de alvo e datas não implementa o escopo completo
**Evidência:** estado contém um único target; `apply()` lê um único select e datas manuais; não há janela percentual móvel nem multi-seleção G1–G5.
**Impacto:** filtro não corresponde ao desenho de estudo solicitado.
**Correção:** escopo compartilhado com universo, múltiplos alvos, slots e janela percentual; defaults PT-RIO e 100% do histórico válido.
**Critério:** testes de escopo garantem que todas as áreas consomem o mesmo filtro e exibem a população efetiva.

### A-13 — Indicadores do painel não são taxa de acerto dos palpites
**Evidência:** visão geral calcula contagem, grupos distintos, repetição, entropia e ranking; cartões de motores mostram entropia, CMI, log-loss de séries e “vantagem aparente”.
**Impacto:** o usuário não consegue responder com confiabilidade quantos palpites foram acertados em relação aos avaliados, individual e coletivamente.
**Correção:** criar ledger de forecast/outcome e camada de métricas baseada exclusivamente em previsões pré-registradas e outcomes confirmados.
**Critério:** totais reconciliam com ledger; taxa = hits/avaliáveis e pendências separadas.

## 5. Achados médios

### A-14 — Métricas de dependência e entropia precisam de desenho de amostra explícito
**Evidência:** a função concatena séries por slot e usa estimadores plug-in; notas reconhecem incompatibilidade com algumas referências históricas corrigidas.
**Impacto:** comparações com referências históricas podem ser inválidas por estimador/amostra diferentes.
**Correção:** especificar estimador, viés, permutação e unidade amostral por estudo; não comparar valores não harmonizados.

### A-15 — Sensores não cobrem todo o ciclo com prova suficiente
**Evidência:** painel consulta alguns campos agregados de health; o código lido não demonstra telemetria completa de cada motor, etapa e tentativa.
**Impacto:** falhas podem não ser diagnosticadas por componente e horário.
**Correção:** contratos de eventos de telemetria, correlation_id, etapa, duração, contagens, retries, severidade e alertas.
**Critério:** injeção de falhas em cada etapa gera alerta e registro correlacionado.

### A-16 — O backend não está ativo em produção
**Evidência documental:** DataBook declara que projeto Supabase não está conectado, segredos e deploy ainda dependem de provisionamento; o painel pode operar localmente.
**Impacto:** não há prova de banco central persistente nem coleta 24/7.
**Correção:** provisionamento pelo titular, secrets em ambiente seguro, migrações, deploy, smoke tests, cron e operação assistida.
**Critério:** healthchecks externos e execuções reais com logs por período de observação.

## 6. Situação por domínio

| Domínio | Estado da inspeção | Parecer |
|---|---|---|
| Documentação-base | Parcialmente implementada | Precisa consolidar contrato institucional |
| Histórico relacional | Acervo legado parcial | Não comprova cobertura longa |
| PT-RIO | Caminho de código presente | Precisa testes e produção |
| Federal | Isolamento descrito | Fluxo completo não demonstrado |
| Oito motores | Oito IDs declarados | Não são oito previsões válidas |
| Sintético→real | Referências históricas inseridas por migration | Camada não está corretamente separada no runner |
| Controle uniforme | ID e seed determinística | Referência, não estratégia |
| Palpites | Estrutura parcial | Dois grupos e sete previsões; não atende ao contrato |
| Apuração | Views/tabelas descritas | Reconciliação ponta a ponta não demonstrada |
| Desempenho geral | Parcial | Falta ledger e métricas completas |
| Sensores | Parcial | Sem cobertura comprovada por etapa |
| Painel | Publicado/local | Não é central operacional homologada |
| 24/7 | Infraestrutura descrita | Dependências externas não ativadas |
| Backup/restore | Requisito documentado | Restauração não comprovada nesta inspeção |

## 7. Ordem de correção — dependências

1. Congelar contratos de dado e escopo; manter o legado imutável.
2. Definir esquema de previsões individuais, outcomes e tentativas.
3. Separar oito motores de camada sintética e controle uniforme.
4. Corrigir semânticas: score, ranking, probabilidade e calibração.
5. Implementar uma seleção única por motor/horário/alvo.
6. Implementar previsão por universo e slot, com calendário explícito.
7. Implementar apuração e métricas individuais/coletivas.
8. Criar sensores e alertas em cada etapa.
9. Implementar recortes percentuais e walk-forward.
10. Reorganizar painel por tarefa humana.
11. Executar testes unitários, integração, estatísticos e operacionais.
12. Provisionar backend, fazer deploy e observar operação assistida.
13. Testar backup e restauração.
14. Emitir relatório de homologação com evidências.

## 8. Limites desta auditoria
- Não foram executados testes automatizados nesta inspeção.
- Não foi executado o SQL das migrations.
- Não foi acessado projeto Supabase de produção.
- Não foi realizado deploy.
- Não foi validada a coleta em tempo real.
- Não foram recalculados os estudos históricos.
- Não foi validado o PR da corrida dos 25 animais.
- Não foi modificado o branch main.
- A inspeção estática não substitui auditoria independente de segurança ou estatística.

**Parecer final:** o repositório contém uma base relevante, mas o produto descrito pelo usuário ainda não está implementado de ponta a ponta. A ORBIT permanece NÃO HOMOLOGADA INTEGRALMENTE até as correções e evidências listadas serem concluídas.


---

# Reauditoria integrada — PR #100 (28/12/2026)

## Escopo e segurança da intervenção

- Branch examinada: `redesign-central-hoje-motores-20261228`.
- PR de integração: #100, ainda aberto e sem merge.
- A `main` não foi alterada nesta reauditoria.
- Nenhuma migração foi aplicada ao banco de produção; nenhuma tabela histórica foi reescrita.
- Alterações foram feitas somente na branch de trabalho e estão sujeitas à validação final do CI.

## Correções implementadas nesta reauditoria

1. **Apuração sem mutar o palpite:** a previsão permanece imutável. O estado `SCORED` é derivado do vínculo append-only com o resultado oficial.
2. **Desempenho sem contaminação histórica:** as quatro visões de desempenho excluem previsões antigas sem seleção única. Contagens pendentes consideram a ausência de vínculo de apuração, inclusive nas visões por horário.
3. **Telemetria da apuração:** registra sucesso, quantidade de previsões apuradas e bloqueios por evento confirmado incompleto.
4. **Identidade de previsão:** trigger impede que universo, motor ou versão de uma previsão divirjam da execução que a originou.
5. **Calendário Federal:** a criação de previsões Federais deixou de usar calendário apenas observado/provisório; exige regra Federal explicitamente validada e histórico confirmado elegível.
6. **Qualidade de entrada:** lote de motores rejeita eventos sem exatamente cinco posições distintas, posições fora de 1–5 ou grupos fora de 1–25; registra entrada, saída e rejeições.
7. **Alvo TODOS:** os oito motores passaram a usar presença por evento, sem tratar G1–G5 concatenados como sequência. Frequência, trajetória, equilíbrio, dependência, entropia, tendência e seleção preditiva usam medidas compatíveis com o critério de acerto por evento.
8. **Prevenção de vazamento:** seleção preditiva de TODOS compara frequência e recência por perda Bernoulli walk-forward usando apenas o prefixo anterior a cada observação.
9. **Amostra de TODOS:** `sample_size` passa a representar eventos; observações de posição são registradas separadamente. Métricas posicionais inaplicáveis permanecem nulas.
10. **Legenda dos 25 grupos:** o gráfico da corrida agora identifica todos os 25 animais, com cores distintas e legenda responsiva.
11. **Desempenho do conjunto:** além da taxa por palpite, as visões e a tela apresentam conjuntos completos 8/8 e a taxa de conjuntos em que pelo menos um dos oito motores acertou. Conjuntos são separados por versão para não misturar versões de motores.

## Evidência de testes — limite temporal

- Uma execução anterior do CI aplicou as migrações no PostgreSQL descartável e aprovou o teste SQL de acerto G1, erro G2, acerto TODOS, bloqueio de previsão tardia e preservação da linha original.
- A mesma execução revelou erros de tipos no Deno; foram corrigidos os retornos recursivos e as referências a métricas nulas.
- Depois disso foram adicionadas novas migrações, testes, fórmulas de motores, filtros de dados e métricas de conjunto. **Essas alterações posteriores ainda precisam ser validadas por uma execução completa do backend CI no último commit.**
- A validação do Pages/HTML/JavaScript passou em commits recentes; ela não substitui a validação do backend.

## Limitações ainda abertas — não homologar

- Não há prova de migração aplicada em produção, nem de execução 24/7 com credenciais, agendador e coletor reais.
- O coletor Federal independente e sua cadeia de fontes ainda não estão implementados/validados. A regra de calendário Federal precisa ser alimentada por evidência oficial validada.
- A janela percentual móvel descrita na especificação ainda não está integrada como controle funcional no painel.
- As distribuições são normalizadas, mas não calibradas empiricamente; não há vantagem preditiva demonstrada por essa alteração.
- As novas fórmulas dos motores ainda precisam de testes unitários específicos com séries sintéticas controladas, testes de estabilidade e comparação walk-forward fora da amostra. O CI de tipos não prova validade estatística.
- A referência histórica de 116 eventos da corrida ainda não é reproduzível exatamente a partir do banco atual; não preencher lacunas por inferência.
- A auditoria/recuperação histórica mais antiga continua sendo um trabalho separado, com proveniência e conflitos explícitos.
- O PR #99 de reconstrução da corrida permanece separado; a legenda visual foi corrigida nesta branch, mas isso não homologa a amostra histórica de 116 eventos.

## Critério de conclusão

A PR #100 só deve ser considerada pronta para integração depois que o último commit passar integralmente: parser SQL, reset de todas as migrações, teste de apuração, `deno check`, parsers, scripts e verificações históricas. Mesmo com CI verde, produção, Federal, janela percentual, backup/restore e operação 24/7 continuam exigindo validação própria.
