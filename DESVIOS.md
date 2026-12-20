# DESVIOS

Excecoes ao protocolo / versoes novas de arquivos originais.


## 2026-12-20 (rodada 0015) — OJOGODOBICHO
- `runtime/ptrio_parsers.py` v2: `parse_ojogodobicho` + `PARSERS["OJOGODOBICHO"]=("ojogo_v1", parse_ojogodobicho)`. hash novo `f2db30b9f628e39f...`
- `runtime/ptrio_coletor.py` v2: `SITES["OJOGODOBICHO"]=("https://www.ojogodobicho.com","/deu_no_poste.htm")`. hash `f7239def9ac9be59...`
- `runtime/ptrio_ciclo.py` v2: `SOURCES` inclui `("OJOGODOBICHO", [raw_base+"/COLETA_AUTOMATICA/OJOGODOBICHO/*/*.html"])`. hash `ef56a3c8b8941c8d...`
- Slots: PPT=09:00 PTM=11:00 PT=14:00 PTV=16:00 PTN=18:00. FED ignorada. Coruja=21:00 pendente (outra tabela).
- Motivo: pendencia 5 — segunda fonte alcancavel pela nuvem (sonda 0013).
- Deduplicacao por SHA-256 em store.ingest_raw evita reimportar as 3 pastas.
