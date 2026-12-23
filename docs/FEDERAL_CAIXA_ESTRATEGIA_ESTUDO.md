# Federal CAIXA no PT-RIO ORBIT — origem, horários e método

## 1. O que é um registro Federal no jogo do bicho

A Federal não é uma extração própria da banca. O resultado base é a Loteria Federal da CAIXA. O portal oficial publica cinco prêmios principais por concurso. Para a leitura tradicional do jogo do bicho, cada prêmio é transformado em:

1. **Bilhete oficial:** número completo publicado pela CAIXA, preservado como texto.
2. **Milhar:** os quatro últimos algarismos do bilhete, preservando zeros à esquerda.
3. **Dezena:** os dois últimos algarismos da milhar.
4. **Grupo:** 00 corresponde ao grupo 25; de 01 a 99, grupo = floor((dezena - 1) / 4) + 1.

O motor guarda o bilhete original e os campos derivados. Grupo, milhar e dezena são derivados, nunca substituem a evidência original. Os cinco prêmios são posições G1–G5. Não são inventados sexto ou sétimo prêmios por soma/multiplicação: essas regras variam entre bancas e não fazem parte dos cinco prêmios oficiais.

Fonte oficial: https://loterias.caixa.gov.br/Paginas/Federal.aspx
Regra oficial de formação dos bilhetes e cinco globos: https://loterias.caixa.gov.br/Paginas/regras-sorteios.aspx

## 2. Horário oficial e horário da banca são campos diferentes

A coleta guarda `data_apuracao`, `horario_oficial`, `agenda_status` e `horario_tipo=SORTEIO_CAIXA`. O horário de divulgação em um site/banca não é usado como se fosse o horário do sorteio da CAIXA.

Vigências documentadas:
- Antes de 03/11/2025: Federal às quartas e sábados, 19h.
- De 03/11/2025 até 18/07/2026: quartas e sábados, 20h.
- A partir de 19/07/2026: quartas às 20h e domingos às 11h.

Fontes CAIXA:
- Comunicado de mudança de horário em 03/11/2025: https://www.caixa.gov.br/loterias/comunicados-importantes/Paginas/default.aspx
- Cronograma oficial de julho/2026, com a alteração do calendário: https://www.caixa.gov.br/Downloads/caixa-loterias/Cronograma_07_Julho_2026.pdf
- Regras e calendário vigente: https://loterias.caixa.gov.br/Paginas/regras-sorteios.aspx

Datas especiais recebem sobreposição individual somente quando há evidência publicada e URL registrada. Na série importada, 10 exceções têm horário rastreável (incluindo o concurso 6106 em 03/10/2026 às 21h, antecipado oficialmente por causa das eleições). Dois eventos continuam sem horário homologado: 6077 (25/06/2026) e 6118 (16/11/2026), pois as fontes consultadas divergem. O concurso 6127 de 19/12/2026 foi incluído como suplemento secundário, com horário 21h atribuído a partir da notícia do SBT; continua provisório e não é apresentado como confirmação direta CAIXA.

No painel PT-RIO, a Federal de quarta-feira ocupa o espaço de apuração noturna em que a PTN não ocorre. Isso não transforma a hora de divulgação da banca no horário oficial CAIXA. Domingo é uma agenda distinta, e não deve ser copiada para PTM ou para outro horário regular.

## 3. Cobertura da coleta

O coletor começa no concurso 5728 (04/01/2023). Quando a consulta direta CAIXA funciona, consulta concurso a concurso e arquiva cada JSON bruto. Quando a CAIXA responde 403, baixa o espelho público de dados abertos do Jogo Bicho Sorte: 394 concursos e 1.970 prêmios, concursos 5728 a 6121, período 04/01/2023 a 29/11/2026. Em seguida, complementa com seis concursos recentes (6122 a 6127, de 02/12 a 19/12/2026) transcritos de páginas públicas de resultados e um comunicado oficial da Fazenda de MG. A cobertura passa a 400 concursos e 2.000 prêmios, até 19/12/2026. O CSV declara derivação da API CAIXA, mas o ORBIT não conseguiu verificar diretamente essas respostas nesta execução; os 394 concursos permanecem PROVISÓRIOS. O CSV fornece somente os quatro dígitos finais, não o bilhete completo. Os seis concursos recentes trazem bilhetes completos, mas continuam provisórios por serem páginas secundárias. Nenhuma dessas fontes é apresentada como captura direta da CAIXA.

Endpoint público usado, não documentado como API estável:
`https://servicebus2.caixa.gov.br/portaldeloterias/api/federal`
`https://servicebus2.caixa.gov.br/portaldeloterias/api/federal/{concurso}`

Cada resposta JSON direta é arquivada por concurso e SHA-256. No fallback, o CSV integral é arquivado por SHA-256 e cada linha conserva a URL e a identificação da fonte secundária. O JSONL analítico contém uma linha por prêmio, com concurso, data, série, posição, bilhete (quando a fonte o fornece), milhar, dezena, grupo derivado, horário e hash da captura. Reimportar a mesma fonte é idempotente. Capturas diretas e secundárias permanecem como observações de origem distintas; se houver divergência no mesmo concurso/série/posição, o evento inteiro fica fora do motor e é mostrado como conflito. O registro antigo nunca é sobrescrito.

O arquivo público independente `jogobichosorte.com/dados-abertos` documenta uma série de 394 concursos/1.970 prêmios entre 04/01/2023 e 29/11/2026, com derivação dos quatro últimos dígitos e grupo. Como o endpoint CAIXA retornou 403 nesta execução, o ORBIT usa esse arquivo somente como fonte secundária provisória dentro do universo Federal; ele não é apresentado como captura direta nem como dado confirmado pela CAIXA:
https://jogobichosorte.com/dados-abertos/

## 4. Federal integrada ao conjunto de resultados do jogo do bicho

A Federal **não é tratada como um produto ou sistema de palpites separado**. Seus cinco prêmios alimentam o histórico de resultados do jogo do bicho: cada prêmio é convertido em milhar, dezena e grupo, e aparece na mesma visão operacional dos resultados regulares. A tabela unificada identifica explicitamente a origem Federal, a data, o horário e a posição G1–G5.

Para auditoria, a proveniência técnica continua registrada em uma classificação própria (`FEDERAL_OFICIAL`), sem duplicar os concursos nem perder o bilhete original, a série, o concurso, a fonte ou o hash. Isso é um índice de origem e qualidade, não um segundo aplicativo nem um conjunto de palpites independente.

Os cálculos estatísticos mantêm recortes próprios por origem:
- **PT-RIO regular:** eventos regulares com data, horário e cinco posições consistentes.
- **Resultados derivados da Federal:** concursos e séries da Loteria Federal, com cinco prêmios por evento e horário da apuração quando homologado.
- **Desconhecida:** extrações de terceiros sem comprovação suficiente de origem. Permanecem em quarentena ou provisórias e não são promovidas a Federal.

A visão operacional reúne os resultados elegíveis de PT-RIO e Federal. Já o walk-forward calcula cada estratégia dentro do histórico da respectiva origem, evitando misturar calendários e populações diferentes. Assim, a Federal alimenta o conjunto do jogo do bicho sem apagar a sua procedência ou contaminar a avaliação de outro recorte.

## 5. Estratégias e avaliação

As mesmas cinco famílias de estratégia são executadas separadamente dentro de cada universo:
- `freq_all_v1`: frequência de todo o histórico anterior daquele mundo.
- `freq_recent20_v1`: frequência dos 20 eventos anteriores daquele mundo.
- `gap_v1`: maior intervalo desde a última ocorrência naquele mundo.
- `random_v1`: benchmark aleatório determinístico, reproduzível e separado por universo.
- `repeat_prev_v1`: grupos do evento anterior, completados pela frequência do próprio mundo.

Alvos: G1, G2, G3, G4, G5 e TODOS. Para cada evento, o motor usa somente eventos anteriores (walk-forward), mínimo inicial de 20 eventos e k=3. Conflitos e eventos incompletos são excluídos. A tabela registra amostra, acertos, taxa, referência nominal, diferença e intervalo de Wilson. A referência de TODOS é uma aproximação independente de cinco posições e deve ser lida como referência, não como probabilidade exata quando os grupos dependem entre si.

A transcrição da captura de 23/12/2026 às 17:21 é preservada em tabela própria. Como os estados estão cortados e não há identificador de concurso/horário ligado a cada linha, ela não entra no treinamento nem no cálculo de desempenho até ser conciliada com o resultado original.

A dupla operacional 07–24 permanece registrada apenas para a Federal de 23/12/2026 às 20h, aguardando a conferência. Ela não foi produzida pelas cinco estratégias novas e não é contada no BACKTEST.

## 6. Comandos

Coleta histórica direta da CAIXA:
```bash
python3 -m nova_orbit.federal --start 5728 \
  --out nova_orbit/data/federal_caixa_dataset.jsonl \
  --raw-dir nova_orbit/data/raw_federal_caixa
```

Transferir e recalcular os mundos:
```bash
python3 -m nova_orbit.cli --db data/nova_orbit/nova.db transfer --root . --out site-novo/index.html
```

Testes:
```bash
python3 -m unittest nova_orbit.test_core nova_orbit.test_universes nova_orbit.test_strategies -v
```

## 7. Limites

A API CAIXA é um endpoint público do portal, mas não é documentado como contrato estável e respondeu HTTP 403 no runner. O coletor usa timeout, tentativas, validação do concurso, cinco posições por série e hashes. Se o endpoint direto falhar com 403, o fallback secundário é marcado como PROVISÓRIO; se o CSV secundário também falhar, a coleta falha sem substituir o JSONL válido anterior. A série não é considerada homologada apenas por ter sido baixada ou transcrita: continua provisória até confronto com a página/cronograma oficial e conferência de eventuais exceções.


## 8. Configuração própria por mundo

Além do histórico e do fingerprint separados, cada universo mantém versões append-only de sua própria configuração: k, histórico mínimo, janela recente, estratégias habilitadas e alvos habilitados. Os padrões começam iguais (k=3, mínimo 20, janela 20) para permitir comparação justa, mas podem ser ajustados isoladamente após walk-forward. Cada execução grava a versão usada. A estratégia `freq_recent20_v1` exige janela 20 para que o nome continue descrevendo o cálculo.
