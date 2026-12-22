# Replay histórico cego G1–G5/X5

## Arquivos separados

O replay usa três bancos derivados, fora de `data/`:

- **Vault**: `replay_cego_vault.db`, guarda a verdade histórica completa e append-only.
- **Ledger de previsões**: `replay_cego_ledger.db`, guarda apenas previsões congeladas, prefixo utilizado, corte e hashes. Não possui coluna `actual`.
- **Ledger de revelações**: `replay_cego_reveals.db`, recebe o resultado e a pontuação somente depois do congelamento.

O banco oficial `data/store/data.db` é aberto somente para leitura na preparação.

## Fluxo no Termux

Na raiz do repositório:

    python3 orbit/replay_cego.py prepare \
      --store data/store/data.db \
      --vault reports/replay_cego/replay_cego_vault.db \
      --ledger reports/replay_cego/replay_cego_ledger.db \
      --reveals reports/replay_cego/replay_cego_reveals.db \
      --min-hist 12 --k 3

Congelar as previsões do próximo evento:

    python3 orbit/replay_cego.py freeze-next \
      --vault reports/replay_cego/replay_cego_vault.db \
      --ledger reports/replay_cego/replay_cego_ledger.db \
      --reveals reports/replay_cego/replay_cego_reveals.db

Revelar apenas um prêmio/alvo por chamada:

    python3 orbit/replay_cego.py reveal-next \
      --vault reports/replay_cego/replay_cego_vault.db \
      --ledger reports/replay_cego/replay_cego_ledger.db \
      --reveals reports/replay_cego/replay_cego_reveals.db

Executar novamente `reveal-next` para abrir G1, G2, G3, G4, G5 e X5, nessa ordem. O próximo evento não pode ser congelado até que todos os seis alvos do evento anterior tenham sido revelados. X5 é a união dos grupos que apareceram em qualquer das cinco posições; G5 continua sendo exclusivamente o 5º prêmio.

Auditar o replay:

    python3 orbit/replay_cego.py verify \
      --vault reports/replay_cego/replay_cego_vault.db \
      --ledger reports/replay_cego/replay_cego_ledger.db \
      --reveals reports/replay_cego/replay_cego_reveals.db \
      --store data/store/data.db

## Garantias implementadas

- `freeze-next` consulta a data/hora do evento-alvo, mas lê resultados somente de eventos com sequência estritamente menor.
- A previsão é persistida antes que `reveal-next` consulte o resultado do evento-alvo.
- O ledger de previsões não contém resultados reais.
- Cada evento congela a matriz completa de seis alvos por cinco preditores.
- A revelação abre um alvo por vez e pontua todos os preditores daquele alvo.
- O avanço para o evento seguinte fica bloqueado enquanto a revelação anterior estiver incompleta.
- Vault, previsões e revelações possuem tabelas append-only e cadeias SHA-256 separadas.
- A auditoria reexecuta os preditores sem chamar o motor LIVE e compara picks, prefixo, cutoff, hash, resultado e hit.
- A verificação opcional com `--store` confirma que o vault continua sendo prefixo idêntico do banco PT-RIO atual; a população é filtrada por `banca='PT-RIO'`.
- O teste de não vazamento altera resultados do evento-alvo e do futuro mantendo o prefixo anterior; as previsões congeladas precisam permanecer idênticas.

## Limites que continuam explícitos

O replay usa somente eventos completos e inequívocos presentes na view operacional de resultados limpos. A política para conflitos de múltiplas fontes, duplicatas idênticas por reingestão, eventos parciais/void e cobertura histórica precisa ser homologada separadamente. O módulo não substitui os artefatos originais dos estudos nem declara estratégias vencedoras. A avaliação fora da amostra e a migração dos gráficos/estudos históricos para o motor compartilhado continuam necessárias.

A primeira execução oficial deve ocorrer sobre cópia/snapshot verificado, sem editar o banco original. Não executar backfill real automaticamente no CI.
