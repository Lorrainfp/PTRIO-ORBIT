# PT-RIO ORBIT — relatório de fechamento corretivo

**Data:** 28/12/2026  
**Branch:** redesign-central-hoje-motores-20261228  
**HEAD no início deste relatório:** e0187ca59caace91c80abebc26401e6382c4254a  
**PR:** #100 — permanece aberta e não mesclada.

## Decisão executiva

A rodada corrigiu defeitos estruturais identificados na auditoria independente e acrescentou regressões para evitar retorno dos mesmos problemas. Isso ainda não equivale a homologação final.

**H5: NÃO HOMOLOGADO.**  
**Operação de produção: NÃO EXECUTADA.**  
**Vantagem preditiva: NÃO DEMONSTRADA.**

O CI Pages passou em commits recentes da branch. O backend no HEAD acima foi disparado, mas estava pendente/na fila no momento deste registro; não se declara aprovação antes do resultado final.

## Correções incorporadas nesta branch

### 1. Apuração e telemetria

- O teste de apuração agora reconhece as onze previsões elegíveis preparadas no mesmo evento: três previsões principais do cenário G1/G2/TODOS e oito previsões adicionais usadas no teste de coortes.
- A função continua apurando todas as previsões elegíveis. Não foi limitada artificialmente a três.
- O teste verifica records_in=11, records_out=11, os três resultados G1/G2/TODOS e a presença dos onze vínculos persistidos.
- Foi acrescentada regressão para segunda confirmação: não pode duplicar vínculos nem criar nova telemetria de apuração.

### 2. Desempenho consolidado

- A visão orbit_forecast_performance_system agora conta como pendente somente previsão PREREGISTERED sem vínculo em orbit_outcome_links.
- A visão por horário já aplicava esse critério; o teste agora verifica a contagem geral e a contagem por horário.

### 3. Confirmação e reconciliação

- A confirmação exige evento em CONSENSUS_SECONDARY, cinco posições distintas e evidência de pelo menos duas fontes em cada posição.
- A confirmação rejeita observações recebidas depois da última reconciliação; é obrigatório reconciliar novamente.
- A reconciliação considera a observação mais recente de cada fonte para cada posição. Observações antigas continuam preservadas como evidência, mas uma versão antiga da mesma fonte não cria conflito falso com a versão mais recente.
- Uma reconciliação automática posterior à confirmação oficial não altera o evento nem os prêmios. A tentativa é registrada na auditoria e devolve bloqueio explícito.
- As funções de confirmação e reconciliação ficam restritas ao service_role.

### 4. Execução dos motores

- O hash da entrada passou a representar a população efetivamente usada por universo, alvo e horário, com IDs de evento, datas, horários e grupos considerados.
- A execução começa como STARTED.
- O runner grava os 25 scores, lê o ledger de volta e exige exatamente 25 linhas por execução antes de marcar SUCCESS.
- Falhas deixam de herdar sucesso por padrão; execuções ainda STARTED são marcadas FAILED quando o lote falha.
- O controle uniforme usa a semente derivada do hash específico da população do palpite.

### 5. Coletor PT-RIO

- A contagem de observações usa as linhas efetivamente retornadas pelo banco com return=representation, distinguindo inserções novas e duplicatas ignoradas.
- A leitura do HTML passou a ser limitada por bytes durante o streaming, além de verificar Content-Length quando disponível.
- A gravação da telemetria retorna sucesso/falha; falha de telemetria degrada o resultado do lote e não é silenciosamente tratada como sucesso integral.
- A reconciliação por fonte mais recente evita que versões históricas da mesma fonte sejam interpretadas como duas fontes discordantes.

### 6. Estatística

- As comparações pareadas exigem data/horário do evento, estado de calendário e versão do motor.
- Os eventos são ordenados cronologicamente, não pelo identificador.
- Duplicidade de previsão por motor/evento é rejeitada, em vez de sobrescrita silenciosa.
- As coortes incluem universo, alvo, horário, calendar_status e engine_version.
- O intervalo bootstrap permanece baseado na reamostragem dos valores observados; o teste de hipótese usa distribuição bootstrap centrada sob a hipótese nula.
- Holm é aplicado à família global das comparações produzidas pelo relatório, e o tamanho da família é informado.
- Wilson permanece intervalo binomial descritivo; não substitui inferência robusta à dependência temporal.
- Probabilidades não calibradas continuam fora de Brier/log-loss.

### 7. Painel e pacote

- O painel agora informa que o desempenho mostrado é acumulado no banco e não acompanha a janela histórica selecionada acima.
- O contador de motores deixa de afirmar que o número representa o recorte temporal do gráfico.
- O pacote ENTREGA/ORBIT_CODIGO_FONTE_COMPLETO_20261228.txt recebeu apêndice com o conteúdo integral vigente dos dez arquivos corrigidos nesta rodada, incluindo migrations, testes, coletor, runner, estatística e painel.

## Arquivos corretivos

- supabase/migrations/202612280016_confirmation_and_system_pending_guard.sql
- supabase/migrations/202612280017_engine_execution_status_contract.sql
- supabase/migrations/202612280018_latest_source_observation_reconciliation.sql
- supabase/migrations/202612280019_preserve_confirmed_events.sql
- supabase/tests/forecast_scoring.sql
- supabase/functions/collect-pt-rio/index.ts
- supabase/functions/run-engines/index.ts
- sistema/scripts/statistical_homologation.py
- sistema/scripts/test_statistical_homologation.py
- sistema/app.js
- ENTREGA/ORBIT_CODIGO_FONTE_COMPLETO_20261228.txt

## Situação H1–H5

| Nível | Situação neste fechamento |
|---|---|
| H1 — código e testes básicos | Correções incorporadas; aprovação depende do backend CI integral no HEAD final. |
| H2 — integração | Fluxo de banco, coleta, motores, pré-registro, apuração e painel continua exigindo CI integral e validação conectada. |
| H3 — estatística e temporalidade | Métodos e testes corrigidos; não há vantagem preditiva demonstrada nem reprodução canônica dos 116 eventos. |
| H4 — operação | Não comprovada: sem coleta contínua em produção, backup/restauração definitivos e monitoramento 24/7. |
| H5 — homologação integral | **NÃO HOMOLOGADO.** Exige H1–H4 comprovados e evidências no SHA final. |

## Pendências que não podem ser declaradas concluídas por código isolado

1. Executar e obter CI backend integral verde no SHA final, incluindo aplicação de todas as migrations, SQL, Deno, oito motores, temporalidade, parsers e estatística.
2. Conectar e validar o projeto Supabase definitivo, sem aplicar migrations de produção nesta rodada.
3. Validar coleta real e operação contínua, com autorização e comportamento real das fontes.
4. Reproduzir a amostra histórica original de 116 eventos a partir do arquivo/fonte canônica e seu hash; não reconstruir por aproximação.
5. Homologar Federal separadamente, com fonte, parser, calendário e histórico próprios.
6. Executar backup e restauração em ambiente descartável e, depois, comprovar o procedimento no ambiente definitivo.
7. Demonstrar desempenho fora da amostra contra o controle uniforme, com amostra suficiente e desenho pré-registrado.

## Proteção da main e registro de incidente de edição

A branch de trabalho permanece separada e o PR #100 permanece aberto. Nenhum merge, deploy ou aplicação em produção foi executado.

Durante esta rodada, duas migrations foram criadas por engano na main por omissão do parâmetro de branch. Foram removidas imediatamente em commits corretivos. A comparação entre a main anterior à rodada (4c888784de8d7152ff51fac1ad6312b4b3b11f37) e a main atual mostra zero arquivos diferentes; entretanto, o SHA da main avançou quatro commits devido à criação e remoção. O histórico não foi reescrito. Esse incidente fica registrado sem ocultação.

## Critério de encerramento

O sistema só poderá receber H5 quando o backend CI integral estiver verde no SHA final, as integrações e testes estiverem comprovados, a amostra histórica estiver reconciliada e H4 tiver evidência operacional. Até lá, a classificação correta permanece: **BASE CORRIGIDA EM VALIDAÇÃO — HOMOLOGAÇÃO NÃO CONCEDIDA**.
