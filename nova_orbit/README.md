# PT-RIO ORBIT — Nova Central (reconstrução independente)

Esta pasta inicia um sistema novo. Não modifica, migra destrutivamente nem publica por cima do painel antigo.

## Objetivo
Transferir dados e cálculos dos painéis/fontes legados para um banco próprio, com proveniência por arquivo, SHA-256, evidências visuais e histórico versionado por quadro comparativo.

## Componentes
- `core.py`: banco de transferência, importadores SQLite/CSV/XLSX, registro de prints e cálculo retroativo de desempenho do livro-razão.
- `dashboard.py`: HTML novo, autônomo e responsivo, com um histórico separado por quadro.
- `cli.py`: execução local.
- `test_core.py`: testes de isolamento, idempotência, append-only e separação LIVE/BACKTEST.

## Preparação no repositório
Executar a partir da raiz:
```bash
python -m nova_orbit.cli init
python -m nova_orbit.cli import-sqlite data/store/data.db --label "Banco histórico de resultados" --tables v_clean_results
python -m nova_orbit.cli import-sqlite data/lab/lab.db --label "Livro-razão do motor" --tables preds outcomes runs lab_log
python -m nova_orbit.cli calculate-lab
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

## Limites importantes
1. Importar um arquivo não significa que seu conteúdo já foi validado ou que todo comparativo foi reproduzido.
2. Os importadores registram os dados em formato bruto e preservam fonte/hash; mapeamentos semânticos por painel ainda precisam ser homologados.
3. Cada execução cria uma versão nova. Nenhuma versão anterior é sobrescrita.
4. LIVE e BACKTEST não são misturados.
5. G5 legado agregado é transferido semanticamente para TODOS; G5 novo é somente quinto prêmio.
6. Os prints ficam referenciados e hashados. OCR/transcrição não é inventado.
7. A publicação pública e a substituição do endereço antigo ficam bloqueadas até a conferência da planilha, banco, motor, evidências e históricos dos comparativos.

## Catálogo de transferência
G1, G2, G3, G4, G5, TODOS, estratégias, comparador pareado, coocorrência, propagação, rankings, calendário/horários, desvios legados, LIVE, BACKTEST e auditoria forense. Cada chave mantém seu próprio registro de execuções e períodos.
