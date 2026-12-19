# CHANGELOG

## 0002 - Assistente - 2026-12-18
- Implementadas todas as 8 pendencias: pr-check.yml, vigia.py, painel_melhoria.py, tg_comandos.py, backup semanal + testar_restore.py, horarios_20.py, compactar_raw.py e h1_relatorio.py.
- Testado localmente: bash -n, ast.parse e sha256sum -c em runtime/SHA256SUMS.
- Nao testado ao vivo no GitHub Actions ate o proximo ciclo agendado/manual.

## 0001 - Claude (conta 1) - 2026-12-16
- Nuvem 24/7 (GitHub Actions): orbit/orbit.sh, orbit.yml, tg_arquivo.py; painel e resumos no Telegram.
- Controle no celular: ptrio_nuvem.sh iniciar | ativar | voltar | status | estado (celular fica somente leitura quando a nuvem esta ativa).
- ESTADO.md gerado a cada rotina; PROTOCOLO.md, PENDENCIAS.md e este CHANGELOG para o revezamento.
- Testado: simulacao de ponta a ponta (celular, repositorio e GitHub simulados). NAO testado no GitHub real.
