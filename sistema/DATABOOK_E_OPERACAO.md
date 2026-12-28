# PT-RIO ORBIT — DataBook e operação

**Estado desta edição:** referência técnica e plano de homologação. Este documento não declara o sistema 24/7 homologado.

## 1. Objetivo e princípios

O PT-RIO ORBIT deve funcionar como um sistema de dados auditável, com histórico oficial imutável, análises reproduzíveis e previsões separadas dos fatos.

Princípios obrigatórios:

1. Preservar o conteúdo bruto recebido, sua origem, URL/identificador da fonte, instante de captura, instante de ingestão e SHA-256.
2. Nunca substituir silenciosamente um resultado. Correções geram nova versão, com autor, motivo, evidência e vínculo ao registro anterior.
3. Separar os universos PTI regular, Federal oficial e Desconhecido. Desconhecido fica em quarentena; Federal nunca entra no universo regular.
4. Separar fonte, banca/slot, data, horário e posição do prêmio. Slot é horário, não fonte.
5. Tratar G1–G5 como posições individuais. TODOS é uma visão agregada das cinco posições, não uma sexta posição.
6. Distinguir OBSERVADO, SIMULADO, PREVISTO, CONFIRMADO, QUARENTENA e CONFLITO. Importação estrutural não equivale a homologação.
7. Toda análise informa período, universo, slot, alvo, tamanho da amostra, baseline, método, incerteza, versão e corte temporal.
8. Nenhum motor pode usar dados publicados depois do corte da previsão (anti-vazamento temporal).
9. Falha de fonte não pode ser convertida em ausência de resultado. Ausência só existe quando a agenda e a fonte foram verificadas.
10. Backups e restauração precisam ser testados; logs e snapshots devem ser retidos.

## 2. Fluxo de dados — ingestão e homologação

```mermaid
flowchart TD
 A[Agenda de coleta] --> B[Adaptador da fonte]
 B --> C[Captura bruta imutável]
 C --> D[Hash + metadados + horário]
 D --> E[Parser versionado]
 E --> F{Validação estrutural}
 F -->|Inválido| Q[Quarentena com motivo]
 F -->|Válido| G{Universo e fonte identificados?}
 G -->|Não| Q
 G -->|Sim| H{Duplicidade ou conflito?}
 H -->|Conflito| Q
 H -->|Duplicata idêntica| I[Registrar ocorrência e deduplicar com trilha]
 H -->|Novo| J[Registro candidato]
 I --> K[Homologação]
 J --> K
 K -->|Aprovado| L[Histórico oficial append-only]
 K -->|Reprovado| Q
 L --> M[Recalcular métricas e snapshots]
```

## 3. Fluxo de análise e previsão

```mermaid
flowchart TD
 A[Histórico oficial homologado] --> B[Snapshot versionado do dataset]
 B --> C[Recorte: universo, slot, alvo e período]
 C --> D[Laboratório estatístico]
 D --> E[Oito motores independentes]
 D --> F[Referências sintéticas versionadas]
 F --> G[Diagnóstico transversal sintético→real]
 E --> H[Central: comparação, divergência e incerteza]
 G --> H
 H --> I[Preregistro: um grupo principal por motor]
 I --> J[Resultado posterior confirmado]
 J --> K[Apuração HIT/MISS]
 K --> L[Log-loss/Brier somente se calibrado; Top-k auxiliar]
 L --> M[Relatório de desempenho e nova versão]
```

A previsão deve guardar os 25 escores/ranks, seleção, justificativa, baseline, incerteza, versão do motor, hash do histórico, parâmetros e data/hora do corte. Uma previsão não pode ser editada depois do evento; correção deve gerar novo registro auditável.

## 4. Fluxo operacional 24/7 pretendido

```mermaid
flowchart TD
 A[Agendador externo / fila persistente] --> B[Executar coleta por fonte e slot]
 B --> C[Capturar resposta bruta]
 C --> D[Validar e deduplicar]
 D --> E[Atualizar histórico oficial]
 E --> F[Executar motores e avaliação aplicável]
 F --> G[Gravar snapshot diário imutável]
 G --> H[Atualizar API / banco central]
 H --> I[Painel consulta dados e estado do serviço]
 B -->|Erro| X[Retry com limite e backoff]
 X -->|Persistiu erro| Y[Alerta + fila de falhas]
 Y --> Z[Reprocessamento idempotente]
```

**Importante:** GitHub Pages serve arquivos estáticos; não é um processo de coleta em execução contínua e não oferece banco compartilhado. GitHub Actions pode executar tarefas agendadas, mas não é um daemon 24/7 nem garante execução no minuto exato. Para operação contínua, o desenho precisa de um worker/serviço hospedado, armazenamento persistente e monitoramento. A escolha do provedor e a configuração de credenciais são decisões de infraestrutura, não algo que o HTML resolve.

## 5. Contrato mínimo do dado

Cada evento deve permitir reconstruir:

- Identidade: `event_id`, universo, fonte, identificador externo e versão.
- Tempo: data local, fuso, horário/slot, captura em UTC, ingestão em UTC e publicação observada.
- Resultado: G1, G2, G3, G4 e G5 como milhares de quatro dígitos e grupos derivados.
- Proveniência: URL/arquivo bruto, SHA-256, parser e versão, evidência e responsável pela homologação.
- Estado: candidato, homologado, quarentena, conflito, corrigido ou invalidado.
- Auditoria: evento anterior relacionado, motivo da alteração e timestamps.

Esquema CSV de intercâmbio: `data,horario,universo,fonte,g1,g2,g3,g4,g5`. O importador atual interpreta G1–G5 como milhares. CSV importado começa como não homologado. O CSV não substitui o registro bruto nem a trilha de proveniência.

## 6. Regras de qualidade e integridade

| Dimensão | Condição de aceite |
|---|---|
| Completude | Cinco posições presentes quando o tipo de evento exigir cinco; ausências justificadas e registradas |
| Validade | Data, hora, universo, fonte, milhar e grupo compatíveis com o contrato |
| Unicidade | Chave de evento/posição sem duplicata silenciosa |
| Consistência | Mesma ocorrência não pode ter valores divergentes sem conflito explícito |
| Temporalidade | Captura, publicação, corte e previsão ordenados e rastreáveis |
| Proveniência | Todo fato oficial aponta para evidência bruta e hash |
| Isolamento | PTI, Federal e Desconhecido nunca se misturam |
| Imutabilidade | Originais preservados; correções versionadas |
| Reprodutibilidade | Mesmo snapshot + código + parâmetros produzem o mesmo resultado |
| Recuperação | Backup restaurado em teste e comparado por contagens e hashes |
| Observabilidade | Última coleta, atraso, falhas, fila, duração e saúde visíveis |
| Segurança | Segredos fora do código; permissões mínimas; logs sem credenciais |

## 7. Contrato estatístico dos oito motores

1. **Frequência e distribuição** — contagens e proporções por grupo, posição, slot e janela; referência uniforme.
2. **Trajetória e corrida** — contagem cumulativa dos 25 grupos, inclinações, cruzamentos e evolução do ranking.
3. **Equilíbrio e desvios** — resíduos observado–esperado e desvios padronizados; scores não são probabilidades.
4. **Dependência condicional** — matriz de transição, probabilidades condicionais suavizadas e informação mútua.
5. **Entropia e informação** — entropia marginal, taxa de entropia e sinais informacionais; TODOS usa presença binária por evento.
6. **Tendências e janelas** — diferenças entre janelas recentes e anteriores, estabilidade e mudança de regime.
7. **Validação preditiva e seleção** — compara candidatos (frequência e recência) em walk-forward expansivo e emite um palpite próprio.
8. **Controle uniforme** — grupo pseudoaleatório uniforme entre 1 e 25, com semente registrada; baseline de comparação, não estratégia aprendida.

**Semântica probabilística de TODOS:** nos motores de frequência, dependência condicional e validação preditiva, cada valor representa a probabilidade de presença daquele grupo em um evento de cinco posições. São 25 probabilidades marginais de presença (variáveis Bernoulli, não necessariamente independentes); não devem ser normalizadas por softmax nem precisam somar 1. Nos demais motores, scores são sinais de ordenação e qualquer normalização visual continua explicitamente não calibrada. O controle uniforme permanece identificado como baseline, não como probabilidade de ocorrência do sorteio.

**Camada sintético→real:** transversal aos oito motores. Compara sinais reais com famílias artificiais e mede risco de falso padrão; não é motor de palpite, não ocupa uma das oito saídas e não calibra automaticamente os motores.

Nenhum motor recebe selo de vantagem por frequência bruta, atraso ou ajuste retrospectivo. A alegação de vantagem exige desempenho fora da amostra, incerteza, baseline apropriado e correção por múltiplas tentativas.

## 8. Rotina diária e monitoramento

Em cada ciclo, o serviço deve:

1. Ler a agenda vigente e identificar fontes/slots esperados.
2. Coletar sem duplicar; guardar resposta bruta antes de interpretar.
3. Validar, classificar universo e colocar ambiguidades em quarentena.
4. Atualizar o histórico oficial somente após homologação.
5. Recalcular análises afetadas e executar motores apenas com dados disponíveis no corte.
6. Avaliar previsões cujo resultado já foi confirmado.
7. Gravar snapshot diário, métricas, versões e hashes.
8. Atualizar o painel e emitir alertas de atraso, falha, divergência ou quebra de qualidade.

Painel operacional deve exibir: última coleta bem-sucedida por fonte, último evento homologado, atraso atual, eventos esperados/recebidos, quarentena, conflitos, saúde do worker, última execução dos motores, último snapshot e último backup testado.

## 9. Critérios de homologação para produção

A operação só pode ser declarada homologada quando todos forem demonstrados com evidências:

- [ ] Fonte e permissão de coleta documentadas para cada universo.
- [ ] Coleta automática agendada pelo Supabase Cron e monitorada, sem depender do navegador do usuário.
- [ ] Supabase PostgreSQL, Edge Functions e pg_cron ativos em plano sem pausa automática.
- [ ] Segredos e credenciais configurados em armazenamento seguro.
- [ ] Histórico oficial migrado, reconciliado e com proveniência.
- [ ] Agenda observada recente disponível; regras não homologadas geram apenas previsões PROVISIONAL, e regras VALIDATED têm prioridade.
- [ ] Quarentena, conflito, duplicidade e correção testados.
- [ ] Oito motores executáveis, versionados e com testes.
- [ ] Referências sintéticas específicas por motor disponíveis; onde faltarem, registrar ausência e impedir alegação de calibração.
- [ ] Walk-forward e testes anti-vazamento aprovados.
- [ ] Snapshots diários, backups e restauração comprovados.
- [ ] Alertas, retries, idempotência e reprocessamento testados.
- [ ] Teste ponta a ponta do resultado bruto até painel e auditoria.
- [ ] Período de operação assistida sem perda de coleta.

## 10. Estado comprovado da publicação e do código

**Comprovado:** o painel está publicado no GitHub Pages; a interface inclui filtros, importação CSV, IndexedDB local, exportação JSON, gráficos de 25 grupos e área de motores/previsões. A publicação da interface e os testes de backend são executados por GitHub Actions.

**Implementado no repositório, mas ainda não ativado em nuvem:** migrações PostgreSQL para banco central, views públicas de leitura, três Edge Functions (coleta, motores e bootstrap), token privado, Vault, agendamento pg_cron (coleta a cada 5 minutos e motores diários às 00:15 BRT), reconciliação e quarentena, backfills 2019+ e 1994–2024, snapshots, pré-registros imutáveis, avaliações e backup privado. O deploy também republica o painel com a URL e chave pública do Supabase.

**Pendente de ação do proprietário da conta:** criar/provisionar o projeto Supabase em plano que não pause, cadastrar as variáveis e segredos privados no GitHub e executar uma vez o workflow de deploy. Sem esse projeto e essas credenciais, não existe banco central onde possamos gravar o histórico nem serviço externo que possa executar 24/7.

**Pendente de homologação dos dados:** os arquivos do legado e os arquivos históricos externos serão importados como candidatos com origem, hash e estado de reconciliação. Concordância entre fontes secundárias não transforma automaticamente um registro em resultado oficial; a confirmação humana continua necessária. O calendário não precisa ser homologado para começar: horários observados recentes podem gerar previsões marcadas PROVISIONAL.

**Limite atual:** o painel publicado ainda pode operar em modo local via IndexedDB enquanto o backend não estiver configurado. Isso não equivale ao banco central nem à operação 24/7.

**Conclusão:** a arquitetura e o código de operação contínua estão preparados no repositório, mas a operação real só começa após a provisão do projeto Supabase e a execução do primeiro deploy. A homologação final depende da carga, reconciliação, confirmação dos dados e teste de recuperação.
 
## 11. Auditoria real do acervo legado (28/12/2026)

A auditoria foi executada em GitHub Actions em modo somente leitura; os bancos originais não foram modificados.

| Item | Resultado verificado |
|---|---:|
| Integridade SQLite de `data/store/data.db` | `ok` |
| Observações PT-RIO no banco | 4.490 |
| Período disponível no banco | 01/11/2026 a 27/12/2026 |
| View limpa (`v_clean_results`) | 4.135 |
| Observações sinalizadas para quarentena/temporal/anulação na migração | 355 |
| Arquivos HTML deduplicados | 241 |
| HTMLs de coleta automática adicionais | 586 |
| Observações extraídas dos HTMLs adicionais | 10.915 ocorrências |
| Registros antigos de laboratório e JSONL preservados na primeira simulação | 14.815 |

Distribuição das 4.490 observações do banco por fonte: PIXNOBICHO 3.070; RESULTADO_FACIL 770; OJOGODOBICHO 390; JB_PREMIADO 260. Distribuição por slot: 09:00 = 890; 11:00 = 860; 14:00 = 915; 16:00 = 850; 18:00 = 445; 19:00 = 95; 21:00 = 435. Cada posição G1–G5 tem 898 observações.

As 10.915 ocorrências extraídas dos 586 HTMLs adicionais são observações de fonte em capturas repetidas, não 10.915 sorteios únicos. A reconciliação e a deduplicação por evento/posição precisam determinar quantos eventos completos e quantos conflitos existem após a migração.

O banco `lab.db` é um banco de previsões/avaliações (não é o histórico de resultados): contém 5.025 previsões, 4.995 outcomes, 1.510 previsões legadas, 100 execuções e 101 registros de log. Esses registros são preservados em arquivo separado, sem serem misturados ao histórico oficial.

**Conclusão sobre completude histórica:** o acervo relacional existente cobre apenas 01/11/2026–27/12/2026. Ele não comprova um histórico completo de anos anteriores. O pipeline de migração está preparado para carregar tudo que está preservado, mas o período anterior precisa ser obtido de fontes históricas verificáveis. Nenhum resultado será inventado para preencher lacunas.

## 12. Backend central preparado

A nova infraestrutura em `supabase/` contém:

- PostgreSQL com eventos, G1–G5, evidências brutas, observações por fonte, conflitos, quarentena, previsões, execuções de motores, snapshots e arquivo legado.
- Edge Function `collect-pt-rio`, agendada por pg_cron a cada cinco minutos.
- Edge Function `run-engines`, agendada diariamente às 00:15 de Brasília.
- Workflow de implantação Supabase e workflow de migração idempotente do acervo histórico.
- Painel web que consulta apenas eventos `OFFICIAL_CONFIRMED` e exibe estado do coletor, motores e snapshots.

O status de consenso de fontes secundárias não equivale à confirmação oficial. A confirmação humana e auditada permanece explícita. O Federal é preservado em arquivo separado e não entra no coletor PTI.

**Estado de implantação:** código e migrações estão no repositório, mas não existe ainda projeto Supabase conectado. Até criar o projeto, configurar variáveis/segredos e executar o SQL de ativação, não existe banco central em produção nem coleta ativa. O checklist de instalação está em [INSTALACAO_BACKEND_CENTRAL.md](INSTALACAO_BACKEND_CENTRAL.md).

## 13. Fontes de backfill histórico descobertas e testadas

Além do acervo local, foram identificados três arquivos públicos complementares:

1. **eojogodobicho.com** — arquivo mensal com páginas diárias desde julho de 2019. O smoke test de janeiro de 2024 percorreu 30 páginas, extraiu 560 ocorrências G1–G5 e encontrou zero divergências entre grupo publicado e grupo derivado. O parser guarda a página original e importa somente os cinco prêmios sorteados; 6º e 7º prêmios derivados ficam de fora.
2. **arquivosdojogodobicho.blogspot.com** — arquivo de resultados do Rio anterior a 2011, com posts por data/horário e rótulos mensais.
3. **obicheiro.blogspot.com** — arquivo mensal de 2011 a 2024. O período 2019–2024 se sobrepõe ao eojogodobicho e permite reconciliação entre arquivos.

Os feeds Blogger e os parsers foram testados em CI: janeiro/1994 = 80 posts, 71 interpretados, 352 ocorrências e 8 linhas divergentes em quarentena; janeiro/2012 = 108 posts, 100 interpretados, 407 ocorrências e 6 linhas divergentes em quarentena. Janeiro/2024 no eojogodobicho = 30 páginas, 560 ocorrências e zero divergência de grupo. Esses são testes de amostra, não o backfill integral. A migração integral ainda não foi executada porque o projeto Supabase não está conectado.

**Classificação das fontes:** são arquivos secundários que reproduzem resultados divulgados em outras mídias. Um deles declara expressamente não ter relação com a organização do jogo. Portanto, nenhuma captura desses arquivos será automaticamente chamada de resultado oficial. Os registros entram como `SINGLE_SOURCE_ARCHIVE`, `CONSENSUS_SECONDARY` ou `CONFLICT`, e só passam a `OFFICIAL_CONFIRMED` depois de homologação humana auditada.

O intervalo histórico pretendido com esses arquivos é 1994–2026, sujeito à disponibilidade real de cada mês e à validação de conflitos. Não há cobertura comprovada para 1988–1993. A lacuna 2011–2024 será medida pelo backfill; meses ausentes serão registrados, não preenchidos por inferência.

## 14. Calendário, pré-registro e avaliação

Depois da migração, `orbit_observed_calendar` resume horários efetivamente observados por fonte, ano e dia da semana. `orbit_create_calendar_proposals()` transforma essas observações em regras DRAFT; não as homologa. Cada regra só passa a VALIDATED após revisão de vigência, exceções e evidência por `orbit_validate_calendar_rule()`.

A rotina diária dos motores cria rankings para os 25 grupos em G1–G5 e TODOS. Se houver regra VALIDATED para um slot futuro, ela também registra previsões imutáveis antes do sorteio, com os 25 escores, top 3, corte temporal, versão do motor e hash do histórico. Depois que o evento é confirmado humanamente, o sistema calcula automaticamente top-1, top-3, rank recíproco e cobertura por posição, gravando o resultado em `orbit_outcome_links`.

**PT-RIO:** na ausência de regra VALIDATED, a execução pode gerar pré-registros marcados PROVISIONAL a partir de horários observados recentes; isso não homologa a agenda. **Federal:** só pode gerar previsão com histórico confirmado elegível e regra Federal VALIDATED. Em ambos os universos, sem evento OFFICIAL_CONFIRMED não existe avaliação oficial.

O roteiro SQL de revisão está em `supabase/bootstrap/homologation_queries.sql`. Ele primeiro mostra cobertura, horários observados e fila de revisão; comandos de homologação em lote ficam comentados e exigem decisão explícita.

## 15. Teste de acesso das fontes de coleta diária

O teste automatizado confirmou parsing ao vivo em O Jogo do Bicho e PixNoBicho. O acesso do runner GitHub ao Resultado Fácil retornou HTTP 403. O parser da fonte foi testado com fixture estrutural, e o coletor foi corrigido para registrar HTTP 403/bloqueio de robots como execução PARCIAL — nunca como sucesso sem dados.

**Acesso do runner GitHub não prova o acesso do Supabase Edge.** Depois de provisionar o backend, a primeira coleta precisa confirmar se o IP do Supabase também é aceito. Se não for, a fonte permanece registrada como bloqueada e será substituída por outra fonte que passe no teste. O painel mostrará o estado parcial e não inventará resultados.

## 16. Ativação automatizada do serviço

Depois que o projeto Supabase e os segredos do repositório forem configurados, o workflow de deploy aplica as migrações, publica três Edge Functions e chama `bootstrap-cron` com a chave service_role. A função aceita somente JWT com papel `service_role`, grava URL e token no Vault e agenda os trabalhos sem exigir que o usuário cole segredos no SQL Editor:

- Coletor: a cada 5 minutos.
- Motores, snapshots e previsões elegíveis: diariamente às 00:15 no horário de Brasília.
- Limpeza de histórico técnico do pg_cron: diariamente; dados científicos e trilha de auditoria não são apagados.

A ativação é idempotente: reexecutar o deploy atualiza os segredos do Vault e os jobs nomeados, sem criar uma segunda agenda.

## 17. Pipeline de implantação e carga inicial

```mermaid
flowchart TD
 A[Projeto Supabase + credenciais no GitHub] --> B[Deploy backend]
 B --> C[Migrations PostgreSQL]
 C --> D[Deploy 3 Edge Functions]
 D --> E[Vault + pg_cron ativados]
 E --> F[Republicação automática do painel]
 E --> G[Migração do acervo local preservado]
 G --> H[Backfill 2019+]
 G --> I[Backfill 1994–2024]
 H --> J[Reconciliação e cobertura]
 I --> J
 J --> K[Revisão de resultados e calendário]
 K --> L[Homologação humana]
 L --> M[Pré-registro diário e avaliação após confirmação]
```

A carga 2019+ e a carga Blogger 1994–2024 são independentes e podem ocorrer em paralelo depois da migração local. O painel mede a cobertura por mês/fonte e expõe meses sem arquivo, falhas e divergências; não preenche lacunas por estimativa.

## 18. Estado real dos motores, referências e calibração

As referências globais carregadas em `202612280003_synthetic_reference_calibration.sql` descrevem estudos anteriores (repetição/diversidade, entropia/dependência e walk-forward). Elas são **referências diagnósticas globais**, não calibração empírica específica de cada motor. Não devem ser copiadas nem atribuídas artificialmente a cada motor.

### 18.1 Implementação vigente — oito saídas

| Motor | ID | Implementação executável | Papel e limite |
|---|---|---|---|
| 1 · Frequência | `frequency_distribution_v1` | Frequência categórica suavizada para G1–G5; presença por evento em TODOS | Candidato descritivo; não presume que frequência passada persista |
| 2 · Trajetória | `trajectory_race_v1` | Inclinação temporal das ocorrências/presenças por grupo | Score de trajetória, não probabilidade |
| 3 · Equilíbrio | `equilibrium_deviation_v1` | Desvio padronizado entre janela recente e base anterior | Score de desvio; não significa que grupo esteja “devido” |
| 4 · Dependência | `conditional_dependence_v1` | Transições de primeira ordem com suavização; fallback uniforme quando contexto é insuficiente | Dependência observacional, não causalidade |
| 5 · Entropia | `entropy_rate_v1` | Sinal por grupo derivado de entropia condicional e confiabilidade amostral | Sinal informacional experimental |
| 6 · Tendências | `trend_windows_v1` | Diferença entre taxas em janelas recentes e anteriores | Score sensível à janela |
| 7 · Validação preditiva | `predictive_validation_v1` | Compara frequência e recência por log-loss walk-forward expansivo | Seleção de candidato; não prova vantagem por si só |
| 8 · Controle uniforme | `uniform_control_v1` | Seleção pseudoaleatória uniforme com semente reproduzível | Baseline; não é estratégia aprendida |

O catálogo é centralizado em `supabase/functions/_shared/engine-catalog.ts` e testado para conter exatamente oito IDs únicos. A camada `synthetic_to_real_v1` é separada e transversal.

### 18.2 Contrato do palpite e da apuração

Cada motor emite **um único grupo principal** por universo, horário e alvo. O Top-3 é guardado como alternativa auxiliar na justificativa e não conta como três palpites. Os 25 scores/ranks permanecem disponíveis para auditoria.

- G1–G5: HIT se o grupo principal coincidir com o grupo confirmado naquela posição; caso contrário, MISS.
- TODOS: HIT se o grupo principal aparecer em qualquer uma das cinco posições do mesmo evento; caso contrário, MISS. Não existe acerto parcial para o palpite único.
- Antes da confirmação: PENDING. Registros legados com múltiplas seleções são preservados, mas excluídos dos denominadores oficiais.
- A previsão é append-only; o resultado posterior é associado por vínculo de apuração, sem reescrever a previsão original.
- O corte temporal exclui eventos cujo sorteio ainda não ocorreu ou cuja confirmação foi registrada depois do instante da execução.

### 18.3 Scores, distribuições e probabilidades

Score descritivo, vetor normalizado e probabilidade calibrada são conceitos distintos. O estado atual das saídas é `NORMALIZED_NOT_CALIBRATED`; portanto, o painel não deve chamar esses valores de probabilidades calibradas. Log-loss/Brier probabilísticos só podem ser interpretados como tais quando houver vetor validado e status de calibração empírica. Para TODOS, a presença por evento não é uma categoria mutuamente exclusiva; a normalização usada para escolher um grupo representa preferência relativa, não probabilidade calibrada de presença.

### 18.4 Auditoria estatística preparada

O script `sistema/scripts/statistical_homologation.py` recebe exportação de previsões e séries por alvo/slot e produz:
- taxa de acerto e intervalos de Wilson;
- comparação pareada de cada motor com o controle uniforme nos mesmos eventos;
- bootstrap circular em blocos com múltiplas sementes;
- ajuste de Holm para múltiplas comparações;
- mundos diagnósticos uniforme IID, marginal empírico IID, Markov empírico e bootstrap em blocos;
- log-loss/Brier somente para previsões explicitamente marcadas como CALIBRATED.

Essas rotinas e seus testes são executados no CI. Para TODOS, a comparação de acertos é feita por evento, mas a simulação de transições entre grupos é suprimida: não se concatena G1–G5 nem se cria sequência artificial entre posições. A execução com dados históricos reconciliados ainda depende da carga e da homologação dos eventos. Bootstrap e mundos sintéticos não substituem teste final intocado fora da amostra e não autorizam, isoladamente, alegação de vantagem preditiva.

### 18.5 Limites que permanecem

Ainda não há vantagem preditiva demonstrada, nem probabilidade calibrada homologada. A amostra exata dos 116 eventos do estudo anterior precisa ser reconstruída e comparada com o recorte original. O backfill histórico integral, a separação por horário/alvo e a validação walk-forward com dados reconciliados só podem ser concluídos depois que o banco central receber as fontes históricas elegíveis. Federal permanece sem coletor independente e indisponível para operação contínua até existir fonte autorizada, histórico e calendário próprio VALIDATED.

### 18.6 Janela móvel do painel

A interface oferece 30, 60, 100, 116, 200 eventos ou todo o histórico, com posição de 0 a 100% dentro da população filtrada. O recorte é cronológico e usa eventos oficiais confirmados. Essa janela controla a análise histórica exibida; não reescreve previsões já registradas nem muda retroativamente o conjunto de treino de uma execução anterior.
