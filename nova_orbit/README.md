# PT-RIO ORBIT — Nova Central (reconstrução independente)

Esta pasta inicia um sistema novo. Não modifica, migra destrutivamente nem publica por cima do painel antigo.

## Objetivo
Transferir dados e cálculos dos painéis/fontes legados para um banco próprio, com proveniência por arquivo, SHA-256, evidências visuais e histórico versionado por quadro comparativo.

## Componentes
- `core.py`: banco de transferência, importadores SQLite/CSV/XLSX, registro de prints e cálculo retroativo de desempenho do livro-razão.
- `dashboard.py`: HTML novo, autônomo e responsivo, com um histórico separado por quadro.
- `cli.py`: execução local.
- `test_core.py`: testes de isolamento, idempotência, append-only e separação LIVE/BACKTEST.
- `universes.py`: classificação append-only de PT-RIO regular, Federal oficial, extração desconhecida e não classificada.
- `federal.py`: coleta somente os cinco prêmios Federal publicados na página do próprio PT-RIO (`ptrio.inf.br/loteria-federal-jogo-do-bicho/`); guarda HTML bruto, URL e SHA-256. Não consulta a CAIXA nem CSVs/feeds de terceiros.
- `strategies.py`: cinco estratégias walk-forward independentes para cada universo, alvos G1–G5/TODOS, tabela de previsões append-only e preservação da captura legada.
- `test_strategies.py`: valida calendário, transformação dos cinco prêmios, isolamento e conflitos.
- `test_universes.py`: testes de separação, proveniência, quarentena e integridade do índice Federal.

## Preparação no repositório
Executar a partir da raiz:
```bash
python -m nova_orbit.cli init
python -m nova_orbit.cli import-sqlite data/store/data.db --label "Banco histórico de resultados" --tables v_clean_results
python -m nova_orbit.cli import-sqlite data/lab/lab.db --label "Livro-razão do motor" --tables preds outcomes runs lab_log
python -m nova_orbit.cli calculate-lab
python -m nova_orbit.federal --start 5728 --out nova_orbit/data/ptrio_federal_dataset.jsonl --raw-dir nova_orbit/data/raw_ptrio_federal
python -m nova_orbit.cli classify-universes
python -m nova_orbit.cli reclassify-record 123 --universe DESCONHECIDA --status QUARENTENA --basis "fonte terceirizada sem confirmação"
python -m nova_orbit.cli dashboard --out site-novo/index.html
```

Planilha:
```bash
python -m nova_orbit.cli import-xlsx /caminho/planilha.xlsx --label "Planilha histórica atual"
```
Para CSV, use `import-csv arquivo.csv --label "..." --domain nome_da_aba`.

Prints:
```bash
python -m nova_orbit.cli evidence /caminho/print.png --label "Saída do motor - data/hora" --type screenshot --captured-at "AAAA-MM-DD HH:MM"
```
A transcrição pode ser vinculada por `--transcription`. O arquivo original nunca é alterado.

## Índices independentes e classificação

A transferência reconhece automaticamente o sidecar legado `data/store/federal_dataset.jsonl`, mas o registra como `DESCONHECIDA`: ele veio de uma coluna FED em fonte de terceiro e não comprova resultado oficial da CAIXA. O dataset `data/store/ptrio_federal_dataset.jsonl` só é aceito como `FEDERAL_OFICIAL` quando cada linha contém modalidade, fonte secundária explicitada, concurso, data, posição, bilhete/milhar e hash bruto; cada concurso/série precisa conter exatamente cinco posições únicas e grupo derivado consistente. A classificação fica `PROVISORIA` até conferência independente.

Registros `v_clean_results` com `banca=PT-RIO` ficam em `PT_RIO_REGULAR` com estado `PROVISORIA`, pois a proveniência e o calendário ainda precisam de homologação. Dados sem evidência suficiente ficam `NAO_CLASSIFICADA`. A tabela `universe_assignments` é versionada e append-only: cada reclassificação cria uma nova versão e preserva a anterior. Apenas domínios de resultados entram no resumo dos índices; logs, previsões, parse_runs e metadados internos não viram falsos resultados “não classificados”. O painel mostra totais confirmados, provisórios, em quarentena e pendentes por universo; não mistura esses índices nos cálculos.

## Limites importantes
1. Importar um arquivo não significa que seu conteúdo já foi validado ou que todo comparativo foi reproduzido.
2. Os importadores registram os dados em formato bruto e preservam fonte/hash; mapeamentos semânticos por painel ainda precisam ser homologados.
3. Cada execução cria uma versão nova. Nenhuma versão anterior é sobrescrita.
4. LIVE e BACKTEST não são misturados.
5. G5 legado agregado é transferido semanticamente para TODOS; G5 novo é somente quinto prêmio.
6. Os prints ficam referenciados e hashados. OCR/transcrição não é inventado.
7. A publicação pública e a substituição do endereço antigo ficam bloqueadas até a conferência da planilha, banco, motor, evidências e históricos dos comparativos.

## Catálogo de transferência
G1, G2, G3, G4, G5, TODOS, estratégias, comparador pareado, coocorrência, rankings, calendário/horários, desvios legados, LIVE, BACKTEST e auditoria forense. Cada chave mantém seu próprio registro de execuções e períodos.

## Transferência integrada em uma execução
Depois de colocar a planilha atual e os prints em pastas locais, a rotina completa pode ser executada assim:

```bash
python -m nova_orbit.cli transfer \
  --root . \
  --spreadsheet "/caminho/planilha_atual.xlsx" \
  --evidence-dir "/caminho/prints_motor" \
  --snapshots-dir "/caminho/exports_json_dos_paineis" \
  --raw-dir "/caminho/pasta_raw" \
  --out "site-novo/index.html"
```

Os parâmetros de planilha, prints e snapshots são opcionais se ainda não estiverem disponíveis. A execução lê os bancos legados sem escrita, cria o banco próprio em `data/nova_orbit/nova.db`, recalcula os históricos possíveis e gera o HTML novo. Prints pequenos são incorporados ao HTML com seu hash; snapshots JSON ficam preservados por painel e data.

## Publicação estática na Cloudflare Workers

O repositório inclui `wrangler.jsonc`, que publica somente os arquivos da pasta `dist/`, e `scripts/build_cloudflare.sh`, que gera `dist/index.html` antes do deploy. O script usa um banco temporário para a compilação e lê os bancos de origem sem alterá-los.

Configuração no Cloudflare Dashboard → Workers & Pages → `ptrio-orbit` → Settings → Builds:
- Root directory: `/` (raiz do repositório).
- Build command: `bash scripts/build_cloudflare.sh`.
- Deploy command: `npx wrangler@4.177.0 deploy`.
- Preview command: `npx wrangler@4.177.0 preview`.

O arquivo Wrangler inclui `previews: {}` para satisfazer a configuração de Worker Previews. O preview de uma branch gera uma URL de teste; o deploy da branch de produção publica o endereço principal. Não habilite produção antes de conferir a prévia e importar os arquivos históricos que faltam.

Para reproduzir localmente:
```bash
bash scripts/build_cloudflare.sh
```
O HTML resultante estará em `dist/index.html`.

## Histórico por quadro
Cada quadro tem chave independente, versões append-only, fingerprint das fontes e recortes por mês. O painel mostra todas as versões, não apenas a última. A reconstrução de propagação segue a lógica do painel legado (quatro estratégias, BACKTEST pontuado, k=3 e janelas móveis). O comparador pareado mantém A e B direcionais e calcula separadamente os seis universos G1–G5/TODOS.

## Testes
```bash
python -m unittest nova_orbit.test_core nova_orbit.test_universes nova_orbit.test_strategies -v
```


## Estratégias por universo e resultados Federal publicados pelo PT-RIO

Cada universo possui seu próprio fingerprint, histórico, cobertura por horário, conflitos e avaliação walk-forward. O motor executa `freq_all_v1`, `freq_recent20_v1`, `gap_v1`, `random_v1` e `repeat_prev_v1` separadamente em PT-RIO regular, Federal oficial e Desconhecida. Nenhum resultado/frequência/atraso atravessa universos. O mínimo inicial é 20 eventos anteriores, k=3; alvos G1–G5 e TODOS. A transcrição de 23/12/2026 é preservada como evidência com estado truncado e não entra no treino.

Para obter os resultados Federal, execute `python -m nova_orbit.federal --start 5728`. Agora a coleta é feita diretamente da página de resultados Federal do PT-RIO. Cada evento recebe um identificador interno formado pela data e hora (não é número oficial de concurso), e somente G1–G5 entram no universo Federal; 6º e 7º prêmios derivados e posições 6–10 ficam fora do cálculo. A página observada publica Federal às quartas (20h) e domingos (11h) a partir de 19/07/2026; antes disso, o histórico observado inclui quartas e sábados. A introdução textual da página ainda contém uma regra antiga, por isso o motor registra o horário efetivamente exibido em cada bloco e não inventa eventos em datas sem resultado publicado. A origem permanece provisória até conferência independente. O histórico antigo de CSV de terceiros não é mais usado pela rotina automática.


### Configuração independente de cada mundo

Cada universo mantém histórico append-only de configuração (`universe_strategy_config_history`). Os padrões começam em k=3, histórico mínimo=20 e janela recente=20, mas a configuração de PT-RIO, Federal e Desconhecida pode evoluir sem alterar as outras. Exemplo para ajustar apenas a Federal:

```bash
python -m nova_orbit.cli --db data/nova_orbit/nova.db set-strategy-config --universe FEDERAL_OFICIAL --k 2 --min-history 25 --reason "ajuste após validação walk-forward da Federal"
```

O motor registra a versão da configuração em cada execução. `freq_recent20_v1` permanece com janela 20 para não mudar o significado do nome.
