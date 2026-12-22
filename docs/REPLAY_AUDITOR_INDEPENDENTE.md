# Auditor independente do replay G1–G5/X5

## Objetivo

`orbit/replay_auditor.py` reexecuta as previsões armazenadas no ledger do laboratório sem chamar o preditor do motor `runtime/ptrio_lab_x5.py`. A implementação independente reproduz, a partir do snapshot persistido, os cinco algoritmos e confere cada saída contra o que foi congelado.

## Execução no Termux

Na raiz do repositório:

    python3 orbit/replay_auditor.py --db data/lab/x5_replay.db --store data/store/data.db

Ambos os bancos são abertos com `mode=ro`. O auditor não escreve em banco, previsão, resultado ou `data/`.

## Verificações

- Integridade SQLite do ledger.
- Sequência e SHA-256 de cada evento do snapshot.
- Snapshot persistido como prefixo idêntico do banco oficial atual; crescimento append-only é permitido, alteração/reordenação do prefixo não.
- Cadeia SHA-256 de todos os registros.
- Reexecução independente dos preditores `random_v1`, `freq_all_v1`, `freq_recent20_v1`, `gap_v1` e `repeat_prev_v1`.
- Picks, alvo, corte temporal, tamanho do histórico, hash do prefixo, resultado real e acerto.
- Previsões LIVE: somente o prefixo estritamente anterior à data/hora-alvo pode participar.
- Outcomes LIVE: só podem ser conferidos depois que o evento completo aparece no snapshot.
- Correspondência entre quantidade de registros de previsão/resultado e registros da cadeia.

O comando termina com código 0 somente quando não encontra divergências; caso contrário retorna código 2 e lista os problemas.

## Limites

Este auditor valida a reprodutibilidade dos preditores já registrados no laboratório. Ele não declara estratégia vencedora, não substitui avaliação temporal fora da amostra, não decide conflitos de fontes e não converte sorteios incompletos em eventos válidos. O replay cego progressivo, com cofre de resultados separado e abertura controlada, permanece uma etapa distinta de implementação/homologação.
