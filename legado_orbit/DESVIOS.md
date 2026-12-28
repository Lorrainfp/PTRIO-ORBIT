# DESVIOS

Excecoes ao protocolo / versoes novas de arquivos originais.


## 2026-12-20 (rodada 0015) — OJOGODOBICHO
- `runtime/ptrio_parsers.py` v2: `parse_ojogodobicho` + `PARSERS["OJOGODOBICHO"]=("ojogo_v1", parse_ojogodobicho)`. hash novo `f2db30b9f628e39f...`
- `runtime/ptrio_coletor.py` v2: `SITES["OJOGODOBICHO"]=("https://www.ojogodobicho.com","/deu_no_poste.htm")`. hash `f7239def9ac9be59...`
- `runtime/ptrio_ciclo.py` v2: `SOURCES` inclui `("OJOGODOBICHO", [raw_base+"/COLETA_AUTOMATICA/OJOGODOBICHO/*/*.html"])`. hash `ef56a3c8b8941c8d...`
- Slots: PPT=09:00 PTM=11:00 PT=14:00 PTV=16:00 PTN=18:00. FED ignorada. Coruja=21:00 pendente (outra tabela).
- Motivo: pendencia 5 — segunda fonte alcancavel pela nuvem (sonda 0013).
- Deduplicacao por SHA-256 em store.ingest_raw evita reimportar as 3 pastas.


## 2026-12-20 (rodada 0017) — fix OJOGO alias
- `runtime/ptrio_parsers.py` v3: PTN=19:00 (era 18:00); caption date (era title). hash `f2db30b9f628e39f...`
- `data/store/data.db`: obs OJOGO 20/12 18:00 removidas; re-parse com parser corrigido.
- Motivo: R4-1 (1593 0108 1588 6905 6797 entre 19/12 19:00 e 20/12 18:00).
- EXCECAO: data/ editado localmente pelo titular (uma vez so). Proximo estado vem da nuvem.

## 2026-12-20 - 20/12 falso e nuvem parada
- OJOGODOBICHO gravou 19/12 como 20/12 (25 linhas anuladas na 0036, nada apagado). 0035 alterou o parser sem atualizar SHA256SUMS e travou a rotina ate a 0037a.
