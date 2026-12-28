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
 D --> E[Referências sintéticas versionadas]
 D --> F[Oito motores independentes]
 E --> F
 F --> G[Central: comparação, divergência e incerteza]
 G --> H[Preregistro antes do evento]
 H --> I[Resultado posterior confirmado]
 I --> J[Apuração walk-forward]
 J --> K[Log-loss, Brier, Top-k, cobertura e calibração]
 K --> L[Relatório de desempenho e nova versão]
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

1. Frequência e distribuição — contagens e proporções por grupo, posição, slot e janela; referência uniforme 1/25.
2. Trajetória — curva cumulativa dos 25 grupos, posições, cruzamentos e inclinação.
3. Equilíbrio e desvios — observado versus esperado, intervalos e correção para múltiplas comparações.
4. Dependência — entropia condicional e informação mútua condicional, com permutações compatíveis com o desenho temporal.
5. Entropia — distinguir entropia marginal, condicional e taxa de entropia; corrigir viés e apresentar intervalo.
6. Tendências — janelas, mudanças de regime e projeções claramente separadas da descrição.
7. Sintético→real — diferença absoluta e relativa por motor/posição/slot; referência sintética versionada e domínio de validade.
8. Validação preditiva — walk-forward preregistrado, log-loss, Brier, Top-k, cobertura, calibração e comparação com uniforme e baselines simples.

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
- [ ] Coleta automática agendada e monitorada, sem depender do navegador do usuário.
- [ ] Worker/serviço persistente e banco central multiusuário configurados.
- [ ] Segredos e credenciais configurados em armazenamento seguro.
- [ ] Histórico oficial migrado, reconciliado e com proveniência.
- [ ] Calendário por vigência, slot, exceções e evidências validado.
- [ ] Quarentena, conflito, duplicidade e correção testados.
- [ ] Oito motores executáveis, versionados e com testes.
- [ ] Referências sintéticas anteriores recuperadas e vinculadas por motor.
- [ ] Walk-forward e testes anti-vazamento aprovados.
- [ ] Snapshots diários, backups e restauração comprovados.
- [ ] Alertas, retries, idempotência e reprocessamento testados.
- [ ] Teste ponta a ponta do resultado bruto até painel e auditoria.
- [ ] Período de operação assistida sem perda de coleta.

## 10. Estado comprovado da publicação atual

**Comprovado:** a aplicação está publicada em GitHub Pages; o workflow de validação e deploy executou com sucesso no commit `802ed066c2c063fbed0305bb33f8b1ed4c3e1217`. A interface possui filtros, importação CSV estrutural, IndexedDB local, exportação JSON e estatísticas descritivas básicas.

**Não comprovado / não implementado nesta publicação:** banco central, sincronização multi-dispositivo, coletor automático, worker 24/7, calendário homologado, histórico oficial carregado, snapshots diários no servidor e execução/homologação dos oito motores. A persistência IndexedDB pertence ao navegador/dispositivo que importou os dados.

**Conclusão:** a publicação é uma versão inicial funcional para inspeção e testes controlados. Não usar como operação oficial 24/7 nem como fonte única do histórico até concluir todos os critérios da seção 9.
