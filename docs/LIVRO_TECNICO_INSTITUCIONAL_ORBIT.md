# PT-RIO ORBIT — Livro Técnico Institucional
## Arquitetura, estatística, operação, auditoria e governança

**Edição:** 1.0 — 28/12/2026  
**Natureza:** especificação institucional e manual de referência.  
**Estado:** especificação consolidada; implementação e homologação integral ainda pendentes.  
**Regra de leitura:** este livro define o que o sistema deve fazer. Não declara como executado aquilo que ainda não tem evidência de execução.

---

## 0. Controle documental

| Campo | Definição |
|---|---|
| Sistema | PT-RIO ORBIT |
| Repositório | Lorrainfp/PTRIO-ORBIT |
| Produto | Laboratório estatístico integrado com registro de previsões e avaliação |
| Unidade temporal | Evento de resultado, com data, horário, universo e fonte |
| Unidades analíticas | G1, G2, G3, G4, G5 e agregado TODOS |
| Universos | PT-RIO regular e Federal oficial, sempre isolados |
| Saída operacional | Um grupo selecionado por motor, horário e alvo |
| Motores | Oito motores independentes; controle uniforme incluído como referência |
| Camada sintética | Referência e calibração transversal; não é motor de palpite |
| Evidência | Dados brutos, versões, parâmetros, hashes, previsões imutáveis, outcomes e logs |

### 0.1 Vocabulário normativo
- **DEVE / NÃO DEVE:** requisito obrigatório.
- **DEVERIA:** requisito recomendado, cuja exceção deve ser justificada.
- **PODE:** comportamento opcional.
- **Fato observado:** resultado capturado de uma fonte.
- **Resultado confirmado:** evento aprovado para a população oficial.
- **Candidato:** dado recebido, ainda sem homologação.
- **Quarentena:** registro impedido de alimentar análises oficiais.
- **Conflito:** duas evidências incompatíveis para a mesma identidade de evento.
- **Previsão/pré-registro:** saída gravada antes do resultado, imutável.
- **Palpite:** um grupo escolhido pelo motor para um horário e alvo.
- **Score/sinal:** medida própria de um método; não é necessariamente probabilidade.
- **Probabilidade:** valor entre 0 e 1 pertencente a uma distribuição normalizada.
- **Calibração:** correspondência empírica entre probabilidades previstas e frequências observadas.
- **Walk-forward:** avaliação cronológica em que cada previsão usa apenas informação anterior ao evento avaliado.
- **Controle uniforme:** seleção aleatória reproduzível entre 25 grupos, sem alegação de estratégia.
- **Sintético→real:** estudo de referência artificial e calibração/diagnóstico de sinais; não produz palpite independente.

---

# PARTE I — PRINCÍPIOS E VISÃO INSTITUCIONAL

## 1. Finalidade

A ORBIT deve funcionar como um sistema integrado de registro, pesquisa, previsão experimental e avaliação. Não é apenas um painel, nem oito fórmulas isoladas, nem um catálogo de gráficos.

O ciclo completo é:

1. receber evidências;
2. preservar a captura original;
3. interpretar e validar;
4. homologar ou colocar em quarentena;
5. formar a população histórica;
6. construir recortes reproduzíveis;
7. executar oito motores com funções distintas;
8. aplicar referências e correções sintético→real quando justificadas;
9. produzir e pré-registrar um palpite por motor, horário e alvo;
10. receber o resultado posterior;
11. apurar cada previsão;
12. calcular desempenho individual e coletivo;
13. disponibilizar informação operacional e auditoria;
14. monitorar a integridade de todas as etapas.

A finalidade é medir com rigor o desempenho dos palpites. O sistema não promete acerto, não transforma tendências em certezas e não chama uma diferença histórica de vantagem preditiva sem validação fora da amostra.

## 2. Princípios invioláveis

1. A evidência bruta é preservada.
2. Resultado corrigido nunca apaga a versão anterior.
3. PT-RIO, Federal e universo desconhecido não se misturam.
4. Fonte, banca/slot, data, horário e posição são dimensões distintas.
5. G1–G5 são posições independentes.
6. TODOS é um agregado das cinco posições; não é G6.
7. Observado, simulado, previsto, confirmado, quarentena e conflito são estados distintos.
8. Nenhuma previsão usa informação posterior ao seu corte.
9. Toda métrica declara população, denominador, período, método e incerteza.
10. Falha de coleta não é ausência de resultado.
11. Nenhuma previsão é reescrita após o evento.
12. Toda execução é rastreável a código, versão, parâmetros e dados.
13. O painel apresenta fatos persistidos; não inventa ou recalcula informalmente indicadores.
14. Uma execução parcial não pode ser apresentada como ciclo completo.
15. O sistema precisa degradar com segurança: falha de um motor não invalida silenciosamente os outros, mas marca a bateria como incompleta.

## 3. O que a máquina executa e o que a pessoa precisa enxergar

### 3.1 Responsabilidade da máquina
A máquina deve:
- coletar, capturar, hashear e classificar dados;
- validar estrutura, duplicidade, consistência e temporalidade;
- executar os estudos e os motores;
- calcular scores e probabilidades separadamente;
- aplicar transformações de calibração versionadas;
- gerar palpites e gravá-los antes do resultado;
- associar resultados posteriores e calcular métricas;
- detectar falhas, atrasos e dados anômalos;
- produzir relatórios e trilhas de auditoria;
- economizar recursos por processamento incremental e cache verificável.

### 3.2 Responsabilidade humana
A pessoa responsável deve:
- decidir quais universos, horários, posições e janelas analisar;
- revisar e homologar evidências em conflito ou de fonte secundária;
- compreender a conclusão e o nível de evidência;
- comparar desempenho por motor e no conjunto;
- identificar se a taxa observada é baseada em amostra suficiente;
- autorizar alterações operacionais sensíveis;
- inspecionar exceções, alertas e relatórios de auditoria.

### 3.3 Hierarquia da informação
A tela inicial NÃO deve exibir stack traces, matrizes de transição, hashes longos, JSON ou métricas de diagnóstico sem contexto. Deve exibir:
1. situação atual da operação;
2. último resultado confirmado e sua origem;
3. próximos horários, com qualidade da agenda;
4. oito palpites pré-registrados e estado de cada um;
5. desempenho acumulado individual e coletivo;
6. alertas que exigem ação humana.

Detalhes estatísticos pertencem à área de estudos. Detalhes técnicos pertencem à auditoria. Referências sintéticas e experimentos artificiais ficam no laboratório, não dominam a visão operacional.

---

# PARTE II — DADOS, PROVENIÊNCIA E EVENTOS

## 4. Modelo conceitual do dado

### 4.1 Entidade Evento
Cada evento de resultado deve ter:
- identificador interno estável;
- universo;
- data local;
- fuso horário;
- slot/horário;
- fonte original;
- identificador externo, quando existir;
- estado de homologação;
- instante de publicação observado;
- instante de captura;
- instante de ingestão;
- versão do parser;
- evidência bruta e SHA-256;
- responsável e trilha de homologação.

### 4.2 Posições e grupos
Cada evento pode conter cinco prêmios:
- G1: primeiro prêmio;
- G2: segundo prêmio;
- G3: terceiro prêmio;
- G4: quarto prêmio;
- G5: quinto prêmio.

Cada milhar é preservada como texto de quatro dígitos, inclusive zeros à esquerda. O grupo deve ser derivado por regra documentada e conferido contra o grupo publicado. Divergência gera conflito/quarentena; não se escolhe silenciosamente uma versão.

### 4.3 Universo
Valores conceituais:
- PT-RIO regular;
- Federal oficial;
- Desconhecido/quarentena.

O Federal é fluxo independente, com coleta, calendário, histórico, estudos, previsões e apuração próprios. É proibido incorporar Federal ao conjunto PT-RIO para completar amostra ou produzir indicadores.

### 4.4 Fonte e slot
Fonte identifica quem publicou ou forneceu a evidência. Slot identifica o horário da apuração. A mesma fonte pode publicar vários horários; o mesmo horário pode aparecer em várias fontes. Não misturar as duas dimensões.

### 4.5 Estados
- OBSERVED/CANDIDATE: capturado, ainda não oficial.
- OFFICIAL_CONFIRMED: aprovado para análise oficial.
- SIMULATED: dado artificial, nunca resultado real.
- PREDICTED: previsão emitida antes do evento.
- QUARANTINED: bloqueado por regra ou revisão.
- CONFLICT: evidências incompatíveis.
- INVALIDATED: invalidado por decisão versionada.
- CORRECTED: nova versão ligada à anterior.

## 5. Pipeline de ingestão

1. Agenda identifica fonte, universo e horário esperado.
2. Adaptador solicita a fonte.
3. Resposta bruta é armazenada sem alteração.
4. Hash SHA-256 e metadados são calculados.
5. Parser versionado extrai campos.
6. Validador verifica data, horário, universo, milhares, grupos e cinco posições.
7. Deduplicador verifica identidade de evento e conteúdo.
8. Comparador de fontes identifica divergências.
9. Registros válidos seguem para homologação.
10. Homologação aprova, rejeita ou mantém em quarentena.
11. Só eventos aprovados alimentam histórico oficial.
12. Mudanças recalculam somente dependências afetadas.

### 5.1 Regras de qualidade
- Completude: cinco posições presentes quando o evento exigir cinco.
- Validade: data/hora/grupo/milhar obedecem ao contrato.
- Unicidade: não há duplicação silenciosa.
- Consistência: divergências são explícitas.
- Temporalidade: publicação/captura/corte/resultado respeitam a ordem.
- Proveniência: cada fato aponta para evidência e hash.
- Isolamento: universos não se misturam.
- Reprodutibilidade: mesmos dados, código e parâmetros produzem o mesmo resultado.

### 5.2 Correção de dado
Uma correção deve gerar:
- novo registro/versão;
- referência ao registro anterior;
- autor;
- motivo;
- evidência;
- data da correção;
- impacto sobre análises e previsões.

Previsões já emitidas não são recalculadas retroativamente para coincidir com a correção. A avaliação pode mudar de estado se o evento for invalidado, mas a alteração deve ser registrada e explicada.

---

# PARTE III — ESCOPO ESTATÍSTICO E JANELAS

## 6. Populações e recortes

Toda execução recebe um objeto de escopo:
- universo;
- slot (um horário ou todos, explicitamente identificado);
- alvo (G1–G5 ou TODOS);
- limite cronológico inferior e superior;
- janela percentual;
- regra de ordenação;
- estado de homologação aceito;
- corte temporal;
- hash do dataset;
- versão do código e parâmetros.

### 6.1 Janela percentual móvel
A janela é calculada sobre eventos válidos ordenados cronologicamente, nunca por uma data inicial inventada.

Para N eventos válidos, proporção q e início normalizado s:
- tamanho da janela = arredondamento documentado de q×N;
- início = índice correspondente a s×(N−tamanho);
- fim = início+tamanho.

Exemplos:
- 100%, início 0%: histórico completo;
- 80%, início 0%: primeira parte, deixando a cauda final de fora;
- 80%, início 100%: parte final, deixando o começo de fora;
- 80%, início intermediário: janela móvel contínua.
A implementação deve definir e testar regra de arredondamento, inclusive N pequeno.

### 6.2 Treino, validação e teste
- Treino: ajuste do método.
- Validação: escolha de hiperparâmetros e calibração.
- Teste: avaliação final não utilizada na seleção.
- Walk-forward: simulação temporal contínua do uso real.

Não usar o conjunto de teste para escolher o melhor motor. Não usar informação futura, inclusive calendário futuro inferido de resultados posteriores, no corte da previsão.

## 7. Alvo TODOS
TODOS significa presença do grupo em qualquer uma das cinco posições de um mesmo evento. Para avaliação:
- um palpite por motor/evento;
- acerto se o grupo escolhido aparecer em G1–G5;
- evento é unidade do denominador;
- probabilidade de presença é distinta de probabilidade de uma posição específica;
- a referência uniforme de acerto não é 1/25: para cinco posições independentes uniformes, a probabilidade de presença é 1−(24/25)^5; se as posições não forem independentes, estimar a referência de forma compatível com o desenho.
A série concatenada G1…G5 pode responder perguntas descritivas específicas, mas não substitui a análise por evento e não pode criar transições artificiais entre o quinto prêmio de um evento e o primeiro do próximo sem regra explícita.

---

# PARTE IV — CONTRATO DOS OITO MOTORES

## 8. Contrato comum de execução
Cada motor recebe:
- universo e slot;
- alvo;
- janela;
- dataset snapshot;
- corte temporal;
- hash dos dados;
- parâmetros;
- versão;
- baseline;
- referências sintéticas aplicáveis;
- conjunto de treino/validação/teste.

Cada execução grava:
- identificador da execução;
- motor e versão;
- estado e duração;
- população e amostra;
- sinais próprios;
- ranking dos 25;
- seleção de um grupo;
- probabilidades, se estimáveis;
- método de calibração;
- incerteza;
- justificativa;
- baseline;
- hash e corte;
- logs e exceções.

### 8.1 Motor 1 — Frequência e distribuição
**Pergunta:** como as ocorrências se distribuem entre os 25 grupos no escopo escolhido?

Cálculos:
- contagem por grupo;
- proporção observada;
- diferença em relação a 1/25;
- intervalos binomiais/multinomiais;
- frequência por G1–G5, TODOS e slot;
- ranking em janelas;
- estabilidade de ranking;
- comparação recente/histórica.

Sinal: proporção suavizada e diferença para referência.
Previsão: distribuição multinomial suavizada; parâmetro de suavização selecionado no treino/validação.
Palpite: grupo com maior probabilidade calibrada.
Risco: frequência passada pode ser ruído; amostras pequenas geram incerteza grande.

### 8.2 Motor 2 — Trajetória e corrida
**Pergunta:** como a frequência acumulada e a posição relativa dos grupos evoluem ao longo das rodadas?

Cálculos:
- contagem acumulada dos 25 grupos a cada evento;
- inclinação por regressão linear em índice temporal;
- inclinação em janelas móveis;
- segunda diferença/aceleração;
- cruzamentos de trajetórias;
- posição no ranking por rodada;
- persistência e reversão;
- sensibilidade a janela e ponto inicial.

Sinal: vetor de inclinações, acelerações, posição e mudança de ranking.
Essas grandezas NÃO são probabilidades.
Transformação preditiva: estimador treinado exclusivamente no passado que relaciona os sinais de trajetória aos outcomes posteriores; regularização e calibração temporal. Sem amostra suficiente, o motor publica score experimental, não probabilidade homologada.
Palpite: grupo de maior saída preditiva calibrada, com regra de desempate estável.
Estudo dos 25 animais: todos os grupos são apresentados. Qualquer destaque de oito deve indicar regra exata, mostrar os 25 e manter os demais visíveis. A corrida é um estudo deste motor, não o produto inteiro.

### 8.3 Motor 3 — Equilíbrio e desvios
**Pergunta:** quais grupos apresentam desvios em relação a uma referência explicitamente definida?

Cálculos:
- expectativa sob baseline;
- resíduos observado−esperado;
- desvio padronizado;
- intervalos;
- estabilidade entre janelas;
- influência de tamanho amostral;
- correção de múltiplas comparações (ex.: FDR).

O desvio padronizado é score, não probabilidade.
Transformação preditiva: mapear o vetor de desvios para distribuição de resultados futuros em treino/validação, com regularização e teste fora da amostra.
Não presumir que grupo atrasado esteja “devido”.

### 8.4 Motor 4 — Dependência condicional
**Pergunta:** a sequência/contexto anterior altera a distribuição do próximo grupo?

Cálculos:
- matriz de transição 25×25;
- probabilidades condicionais suavizadas;
- entropia condicional;
- informação mútua;
- dependência por posição e slot;
- permutação que preserve estrutura temporal pertinente;
- intervalo e tamanho efetivo da amostra.

Previsão: distribuição condicionada ao contexto anterior, com fallback explícito ao baseline quando o contexto for raro.
Não concatenar slots diferentes nem fronteiras de evento sem regra.

### 8.5 Motor 5 — Entropia e informação
**Pergunta:** qual o grau de incerteza e quanto contexto anterior reduz essa incerteza?

Estudos separados:
- entropia marginal H(X);
- entropia condicional H(X_t|X_{t−1});
- taxa de entropia;
- informação mútua;
- correção de viés;
- intervalos por bootstrap/permutação;
- estratificação por posição e horário.

Entropia não identifica, por si só, qual grupo será sorteado.
Previsão: a camada do motor deve usar medidas informacionais como descritores ou preditores de um modelo treinado; não multiplicar uma probabilidade por um fator escalar sem renormalizar e validar.
A saída probabilística precisa somar 1.

### 8.6 Motor 6 — Tendências e janelas
**Pergunta:** sinais recentes diferem do passado e a diferença persiste em dados posteriores?

Cálculos:
- contagens e proporções por janela recente e anterior;
- diferença absoluta e relativa;
- janelas móveis;
- mudança de regime;
- persistência;
- reversão;
- estabilidade ao deslocar a janela;
- avaliação posterior da tendência.

Diferença entre janelas é score, não probabilidade.
Transformação preditiva: modelo validado que relaciona sinais de tendência com resultados futuros; controle de múltiplas janelas para evitar seleção retrospectiva.

### 8.7 Motor 7 — Validação preditiva e seleção
**Pergunta:** quais modelos demonstraram desempenho futuro melhor que controles sob condições comparáveis?

Funções:
- executar replay walk-forward de candidatos;
- manter previsões históricas imutáveis;
- comparar com uniforme, frequência e recência;
- medir log-loss, Brier, top-1/top-k, calibração e cobertura;
- calcular intervalos por bootstrap em blocos/eventos;
- controlar múltiplas tentativas;
- medir estabilidade por slot e alvo;
- selecionar estratégia apenas com regra pré-definida;
- gerar um palpite próprio com a versão escolhida.

O motor não pode selecionar e avaliar no mesmo conjunto. Se não houver vantagem consistente, deve declarar “sem vantagem demonstrada”.

### 8.8 Motor 8 — Controle uniforme aleatório
**Pergunta:** qual desempenho seria esperado de uma escolha sem informação, sob o mesmo calendário e escopo?

Funções:
- escolher um grupo uniforme entre 1 e 25;
- registrar algoritmo e semente;
- permitir reprodução exata;
- emitir um palpite por horário e alvo;
- apurar nos mesmos eventos dos outros motores;
- gerar distribuição de referência por simulações;
- nunca reivindicar estratégia descoberta.

A saída não deve ser confundida com ranking aprendido. Empates de score uniforme não podem ser resolvidos por ordem fixa, pois isso deixaria de ser aleatório.

### 8.9 Registro da implementação dos motores — versão v5

Esta seção descreve o código atualmente implementado na branch de integração. É um registro de método e não uma declaração de homologação ou vantagem preditiva.

**G1–G5 (alvo posicional):**
- Frequência: distribuição categórica suavizada por Laplace.
- Trajetória: inclinação temporal do indicador de presença de cada grupo por evento; não é probabilidade.
- Equilíbrio: desvio padronizado da taxa recente de presença em relação à taxa da janela histórica anterior.
- Dependência condicional: matriz de transição de primeira ordem 25×25, com suavização.
- Entropia: sinal por grupo baseado na entropia condicional binária de sua presença, ponderado pela probabilidade estimada de presença e pela quantidade de transições.
- Tendência: diferença entre taxas de presença na janela recente e na janela anterior.
- Validação preditiva: seleção entre frequência suavizada e recência, comparadas por log-loss walk-forward expansivo.
- Controle uniforme: permutação pseudoaleatória reproduzível por semente registrada.

**TODOS (unidade de análise = evento):**
- Um grupo conta como presente uma vez no evento se aparecer em qualquer uma das cinco posições.
- Frequência, trajetória, equilíbrio e tendência usam a matriz evento×grupo de presença.
- Dependência condicional usa transições binárias de presença de cada grupo entre eventos consecutivos.
- Entropia usa entropia condicional binária por grupo, sem concatenar G1–G5.
- Validação preditiva compara frequência e recência com perda Bernoulli walk-forward nas 25 variáveis de presença.
- São exigidos pelo menos dois eventos para os motores que dependem de transições.
- O tamanho da amostra de TODOS é o número de eventos; o total de observações de posição é registrado separadamente.

**Semântica da saída:** em TODOS, as taxas de presença de grupos não formam uma distribuição categórica mutuamente exclusiva. A distribuição normalizada exibida para escolher um único grupo representa preferência relativa do motor, não a probabilidade calibrada de o grupo aparecer no evento. Toda saída permanece marcada como `NORMALIZED_NOT_CALIBRATED`. O controle uniforme permanece identificado como baseline, e scores de trajetória, equilíbrio, entropia e tendência não são apresentados como probabilidades calibradas.

A seleção preditiva utiliza somente prefixos históricos em cada dobra. A comparação sintética continua transversal e diagnóstica; não altera automaticamente as saídas nem calibra probabilidades.

# 9. Camada sintético→real (não é motor)
Finalidade: medir quanto dos padrões e sinais observados pode surgir naturalmente em processos artificiais e estimar correções apenas quando houver evidência.

Funções:
1. catálogo de famílias sintéticas;
2. sementes reproduzíveis;
3. geradores com parâmetros e versões;
4. replicações suficientes;
5. métricas equivalentes às métricas reais;
6. distribuição nula e intervalos;
7. teste de compatibilidade;
8. estimativa de falso sinal;
9. calibração do score com resultados reais fora da amostra;
10. controle de domínio de validade;
11. versionamento e monitoramento de drift.

Famílias possíveis:
- uniforme IID;
- marginais históricas sem dependência;
- processo com dependência controlada;
- processo com tendência/regime;
- reamostragem em blocos, quando apropriada.

Não comparar métricas incompatíveis (por exemplo, entropia plug-in em amostra pequena contra entropia corrigida em outra amostra) sem harmonização. Não aplicar uma subtração genérica “real menos sintético” como correção universal.

A transformação score→probabilidade deve ser ajustada com previsões e outcomes reais em validação temporal. A simulação informa a distribuição de sinais e o risco de falso padrão; não substitui calibração empírica.

---

# PARTE V — PROBABILIDADES, PALPITES E APURAÇÃO

## 10. Contrato de probabilidade
Para cada alvo posicional G1–G5, uma previsão probabilística completa deve conter 25 valores:
- cada valor em [0,1];
- soma igual a 1 dentro da tolerância numérica definida;
- nenhum NaN/Infinity;
- versão do estimador;
- calibração aplicada;
- conjunto de treino e validação;
- corte temporal;
- intervalo/medida de incerteza quando estimável.

Validade matemática não equivale a calibração estatística.

### 10.1 Níveis de maturidade
- DESCRIPTIVE: score/ranking apenas.
- EXPERIMENTAL: distribuição calculável, mas validação insuficiente.
- PROBABILITY_VALID: distribuição normalizada e reprodutível.
- CALIBRATED: evidência de calibração fora da amostra.
- ADVANTAGE_SUPPORTED: evidência consistente de melhora frente a baseline, com incerteza e controle de seleção.

O painel deve mostrar o nível, nunca apenas “probabilidade”.

### 10.2 Calibração
Métodos possíveis (selecionados em validação, não por preferência):
- suavização Dirichlet/multinomial;
- regressão logística/multinomial;
- isotonic/temperature scaling quando adequado;
- calibração por grupos de probabilidade;
- ensemble apenas quando pesos forem escolhidos fora da amostra.

A calibração deve medir:
- reliability diagram;
- erro de calibração;
- Brier multiclasses;
- log-loss;
- cobertura;
- intervalo de confiança.

## 11. Palpite único e pré-registro
Para cada universo, data, horário, alvo e motor:
- exatamente um grupo selecionado;
- vetor de 25 scores;
- vetor de probabilidades quando disponível;
- ranking completo;
- justificativa;
- versão;
- parâmetros;
- janela;
- hash do dataset;
- corte;
- estado da agenda (VALIDATED/PROVISIONAL);
- timestamp de pré-registro.

A previsão é append-only. Nova versão cria nova previsão identificada; nunca substitui uma anterior.

Se o produto operar em múltiplos alvos, cada alvo é uma previsão distinta. TODOS é um alvo agregado próprio, não sexta posição.

## 12. Resultado, apuração e métricas
Estados de avaliação:
- PENDING;
- HIT;
- MISS;
- VOID;
- CONFLICT;
- NOT_EVALUABLE.

Uma previsão pendente não é erro. Conflito não é outcome. Anulação deve guardar motivo.

### 12.1 Métricas de seleção
Taxa de acerto = acertos / previsões avaliáveis.
Sempre apresentar numerador, denominador, pendentes, anulados e intervalo de incerteza.

Para cada motor:
- total emitido;
- avaliável;
- hit/miss;
- taxa;
- taxa por slot;
- taxa por alvo;
- taxa por janela;
- taxa por período;
- streak e evolução temporal, sem interpretação causal;
- comparação pareada com controles.

### 12.2 Métricas probabilísticas
- Log-loss multiclasses;
- Brier multiclasses;
- top-1/top-k;
- calibração;
- cobertura;
- ganho frente ao uniforme;
- intervalo por bootstrap em blocos/eventos.

Para G1–G5, baseline uniforme top-1 é 1/25.
Para TODOS, a chance de presença exige baseline específico do evento e da dependência entre posições; não usar 1/25 automaticamente.

### 12.3 Desempenho geral dos oito
Apresentar separadamente:
1. taxa agrupada = soma dos acertos / soma das previsões avaliáveis;
2. média simples das oito taxas;
3. mediana;
4. distribuição por horário/posição;
5. quantidade de motores acima/abaixo do controle;
6. concordância entre motores;
7. desempenho do melhor motor escolhido previamente;
8. desempenho do conjunto/consenso, se houver método formal e validação própria.

Não contar oito palpites como oito eventos independentes quando a comparação estatística for pareada por sorteio. A unidade de reamostragem deve respeitar evento/horário.

---

# PARTE VI — SENSORES, OPERAÇÃO E CAPACIDADE

## 13. Observabilidade por etapa
Cada etapa deve emitir eventos de telemetria estruturados:
- correlation_id / run_id;
- componente;
- etapa;
- início/fim;
- duração;
- estado;
- registros lidos, aprovados, rejeitados e pendentes;
- retries;
- erro classificado;
- versão de código;
- memória/CPU quando o ambiente permitir;
- relações com evento, snapshot, motor e previsão.

Sensores obrigatórios:
1. agenda;
2. disponibilidade da fonte;
3. coleta;
4. captura bruta;
5. hash;
6. parser;
7. validação;
8. deduplicação;
9. reconciliação;
10. homologação;
11. banco;
12. snapshots;
13. recortes;
14. cada motor individual;
15. camada sintética;
16. geração de previsão;
17. pré-registro;
18. associação de outcome;
19. apuração;
20. API/painel;
21. backup;
22. restauração.

Alertas devem indicar severidade, componente, horário, impacto, tentativa automática e ação humana necessária. Falha de motor deve gerar bateria parcial explicitamente identificada.

## 14. Eficiência e memória
- Processar somente eventos novos/alterados.
- Criar snapshots identificados por hash e versão.
- Cache só é válido quando hash, parâmetros e código coincidem.
- Limitar lotes e concorrência.
- Separar filas de coleta, motores, apuração e relatórios.
- Evitar guardar arrays redundantes de todo o histórico.
- Usar índices para universo/data/slot/estado/target/engine.
- Persistir agregados e reconstruir detalhes sob demanda.
- Manter raw em armazenamento de evidência, não duplicar no dashboard.
- Ter política de retenção explícita para logs e artefatos.
- Medir duração, pico de memória e tamanho por tarefa.
- Toda reexecução deve ser idempotente.

## 15. Operação e continuidade
GitHub Pages publica conteúdo estático; não executa coleta contínua. GitHub Actions é executor de tarefas, não daemon 24/7. Para operação persistente é necessário banco e worker hospedado, com segredos e permissões mínimos.

Nenhuma senha, service-role key ou token deve ser colocado em commit, documentação pública ou chat. O provisionamento de infraestrutura deve ser feito pelo titular da conta no ambiente seguro do provedor.

---

# PARTE VII — PAINEL INSTITUCIONAL

## 16. Princípios de interface
O painel é ferramenta de operação e análise, não um relatório de engenharia exposto sem hierarquia.

Padrões:
- tipografia, espaçamento e cores consistentes;
- contraste e acessibilidade;
- responsividade mobile/tablet/desktop;
- tabelas com cabeçalhos, unidades e denominadores;
- gráficos com eixos, período, amostra, legenda e descrição;
- estado vazio, erro, carregamento e dado desatualizado;
- filtros globais claramente indicados;
- sem gráficos decorativos ou indicadores sem ação;
- sem esconder categorias para simplificar visual;
- detalhe progressivo: resumo executivo primeiro, método e auditoria sob demanda.

## 17. Áreas do produto
1. **Hoje:** status operacional, último resultado, próximos eventos, oito palpites, pendências, alertas e desempenho recente.
2. **Resultados:** histórico, fontes, G1–G5, TODOS, filtros e divergências.
3. **Motores:** oito páginas de estudo, cada uma com objetivo, método, sinais, gráficos, palpite, calibração e desempenho.
4. **Desempenho:** motor a motor e geral; hit rate, cobertura, probabilidades, comparação com controles e evolução.
5. **Laboratório:** janelas percentuais, treino/teste, walk-forward, sintético-real, simulações e estudos históricos.
6. **Dados e auditoria:** proveniência, quarentena, conflitos, sensores, execuções, logs, backup e restauração.

## 18. O que mostrar na tela inicial
- Universo selecionado (PT-RIO por padrão).
- Data/horário local.
- Último resultado confirmado e fonte.
- Próximo horário e qualidade do calendário.
- Oito palpites: um por motor, sem fingir que previsão experimental é homologada.
- Estado de cada previsão: pré-registrada, pendente, apurada, anulada.
- Desempenho: acertos/avaliáveis, taxa e intervalo.
- Desempenho geral dos oito e controles.
- Alertas acionáveis.
Não colocar sintético vs real como bloco dominante da tela inicial.

---

# PARTE VIII — TESTES, HOMOLOGAÇÃO E GOVERNANÇA

## 19. Pirâmide de testes
### Unitários
- contagem, frequência, inclinação, aceleração;
- resíduos e padronização;
- transições, entropia e informação mútua;
- janelas e arredondamento;
- normalização de probabilidades;
- seleção e desempate;
- cálculo de acerto para G1–G5 e TODOS;
- hashes e IDs determinísticos.

### Integração
- captura → parser → validação → quarentena/homologação;
- histórico → snapshot → motor → previsão;
- previsão → outcome → score;
- retry e idempotência;
- isolamento de universo;
- API → painel;
- falha de um motor sem ocultar os demais.

### Estatísticos
- dados artificiais com resultado conhecido;
- ausência de vazamento temporal;
- calibração fora da amostra;
- cobertura de intervalos;
- controle uniforme;
- correção por múltiplas comparações;
- bootstrap pareado por evento;
- teste de robustez a janelas e sementes.

### Operacionais
- indisponibilidade de fonte;
- resposta malformada;
- conflito entre fontes;
- banco indisponível;
- falha parcial de motor;
- timeout;
- duplicação;
- restauração de backup;
- operação prolongada assistida.

## 20. Critérios de homologação
Não homologar se qualquer um dos seguintes falhar:
- dados sem proveniência;
- mistura de universos;
- previsões mutáveis;
- corte temporal violado;
- score tratado como probabilidade;
- probabilidade fora de [0,1] ou soma diferente de 1;
- ausência de apuração;
- divergência entre painel e banco;
- falha de sensor sem alerta;
- backup sem restauração testada;
- resultados de teste sem artefato/referência reproduzível.

Estados finais:
- NOT_IMPLEMENTED;
- IMPLEMENTED_NOT_TESTED;
- TESTED_PASS;
- TESTED_FAIL;
- BLOCKED_EXTERNAL_DEPENDENCY;
- HOMOLOGATED.

## 21. Relatórios e evidências
Cada ciclo de homologação guarda:
- commit SHA;
- workflow/run ID;
- versão do ambiente;
- comandos executados;
- testes e resultados;
- logs;
- artefatos;
- contagens antes/depois;
- hashes;
- falhas e correções;
- aprovador e data.

A homologação de código, estatística, dados e produção é separada. Um teste verde de sintaxe não prova validade estatística; uma migração aplicada não prova qualidade do dado; uma página publicada não prova serviço 24/7.

---

# PARTE IX — ESTUDOS HISTÓRICOS E LIMITES

## 22. Referências recuperadas
Os seguintes números são referências históricas preservadas em conversas/documentos anteriores; não devem ser anunciados como resultados reproduzidos na base atual sem reexecução:
- estudo real/sintético de 133 eventos: repetição interna real 30,0752%; média IID sintética 34,7532%; grupos distintos por evento 4,67669 real e 4,61548 sintético; z aproximado −1,13 e p aproximado 0,26;
- estudo temporal de 129 eventos: entropia marginal 99,44% do máximo; taxa de entropia corrigida média 4,4939 bits; informação mútua condicional média 2,1997 bits e permutação p=0,693;
- walk-forward histórico: 570 previsões; log-loss condicional 4,6569 bits contra uniforme 4,6439; ganho −0,0131 bits, pior que uniforme; IC bootstrap da diferença de perdas aproximadamente [0,00216; 0,02396];
- estudo legado da corrida com 116 sorteios: existência reportada, mas dados exatos não recuperados no acervo consultado. Não reconstruir por inferência nem misturar com séries de 112/129/133 eventos.

Esses resultados não demonstram vantagem geral. Estudos antigos precisam de dados, código, parâmetros e população equivalentes para reprodução.

## 23. Limitações de dados conhecidas
O DataBook registra auditoria de legado em 28/12/2026:
- SQLite integrity_check: ok;
- 4.490 observações no banco relacional, 01/11/2026–27/12/2026;
- view limpa: 4.135;
- 355 observações sinalizadas;
- 241 HTML deduplicados;
- 586 HTMLs adicionais de coleta;
- 10.915 observações extraídas dessas capturas repetidas, não 10.915 sorteios únicos;
- 14.815 registros antigos de laboratório/JSONL preservados em simulação de migração;
- lab.db: 5.025 previsões, 4.995 outcomes, 1.510 previsões legadas, 100 runs e 101 logs.
O histórico relacional não comprova cobertura integral de anos anteriores. Amostras de arquivos externos não equivalem a backfill integral homologado.

---

# PARTE X — DICIONÁRIO DE FUNÇÕES E CONTRATOS

## 24. Contratos lógicos de funções
Os nomes abaixo são contratos funcionais; a implementação pode distribuir funções por módulos, mas não pode eliminar responsabilidades.

| Função | Entrada | Saída persistida | Falha que deve detectar |
|---|---|---|---|
| schedule_due_sources | agenda, data, universo | tarefas de coleta | horário sem regra |
| collect_source | fonte, slot, credencial | captura bruta | timeout/HTTP |
| persist_raw_evidence | payload, metadados | URI/hash | hash divergente |
| parse_result | raw, parser_version | candidatos | formato desconhecido |
| validate_result | candidato, schema | relatório de validação | milhar/grupo inválido |
| classify_universe | fonte/evidência | universo/nível de confiança | universo ambíguo |
| deduplicate_event | chave, conteúdo | vínculo/duplicata | duplicata conflitante |
| reconcile_sources | observações | consenso/conflito | divergência |
| approve_event | candidato, evidência, revisor | evento oficial ou rejeitado | ausência de justificativa |
| build_dataset_snapshot | escopo/corte | snapshot/hash | vazamento temporal |
| select_window | eventos, percentuais | IDs/índices do recorte | janela vazia ou inválida |
| run_engine_01…08 | snapshot/escopo | execução, scores, ranking | score inválido |
| generate_synthetic_reference | família/semente/parâmetros | referência versionada | gerador não reproduzível |
| calibrate_engine_output | scores, treino/validação | vetor probabilístico | calibração fora do domínio |
| validate_probability_vector | vetor, alvo | resultado de validação | NaN, soma inválida |
| select_single_group | probabilidades/scores | grupo escolhido | empate sem regra |
| preregister_forecast | previsão/escopo | registro imutável | duplicação/alteração |
| attach_confirmed_outcome | forecast/evento | vínculo | evento incompatível |
| score_forecast | previsão/outcome | HIT/MISS/VOID | outcome não confirmado |
| aggregate_engine_metrics | previsões avaliadas | indicadores por motor | denominador incorreto |
| aggregate_system_metrics | motores/eventos | indicadores coletivos | dupla contagem |
| monitor_stage | telemetria | health event/alert | falha silenciosa |
| rebuild_affected_snapshots | eventos alterados | snapshots versionados | cache obsoleto |
| verify_backup_restore | backup | relatório de recuperação | hash/contagem divergente |

## 25. Matriz de responsabilidades por área
- Dados: preservação, captura, proveniência, reconciliação e histórico.
- Estatística: estudos, incerteza, recortes e controles.
- Motores: sinais e palpite individual.
- Calibração: score→probabilidade com evidência fora da amostra.
- Previsões: pré-registro imutável.
- Apuração: outcome e classificação HIT/MISS.
- Desempenho: métricas individuais e gerais.
- Sensores: detecção e diagnóstico de falhas.
- Painel: apresentação adequada ao operador.
- Auditoria: reconstrução independente e evidência.

---

## 26. Declaração de estado
Este livro constitui a especificação institucional consolidada da ORBIT. A leitura do código-fonte em 28/12/2026 identificou lacunas descritas no relatório de auditoria correspondente. Até que os testes e dependências de infraestrutura sejam executados e documentados, o sistema deve ser considerado **NÃO HOMOLOGADO INTEGRALMENTE**.

A meta não é simplesmente exibir oito motores. É comprovar que cada motor tem função própria, gera um palpite rastreável, é avaliado após o resultado e contribui para uma medida geral correta do desempenho do sistema.
