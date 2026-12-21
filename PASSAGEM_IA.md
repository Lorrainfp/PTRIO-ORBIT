# Passagem de servico para IA (leia primeiro)

## O que e
Laboratorio estatistico sobre resultados publicos do jogo do bicho (PT-RIO). TESTE / NAO HOMOLOGADO.
Nao e recomendacao de aposta. Hipotese H1 (gap_v1, G1, 3 grupos): decidir somente com n=250.

## Fluxo
1. Nuvem: .github/workflows/orbit.yml chama orbit/orbit.sh, que usa runtime/ (coleta, parsers, livro-razao).
2. A nuvem grava data/store/data.db (coleta) e data/lab/lab.db (previsoes e resultados) e faz commit.
3. Celular (Termux): orbit/poller_local.py le o Telegram e entrega arquivos; o que nao conhece vai para a nuvem.
4. Comandos no Termux: painel, sistema. No Telegram: /ajuda, /painel, /pdf, /sistema.

## Regras
- Seguir PROTOCOLO.md. Nunca editar data/ a mao; previsoes e resultados sao append-only.
- Mexeu em runtime/: atualizar runtime/SHA256SUMS, senao a rotina para.
- Um mantenedor por vez: git pull antes, conferir o ultimo numero no CHANGELOG.md.
- Nunca colocar token ou senha no codigo, no chat ou em documentos.
- Nada esta pronto sem saida real de teste.

## Segredos (so os locais)
- ~/.ptrio_tg.env: lido pelo leitor do Telegram. ~/.ptrio_segredos/telegram.json: usado pelo comando sistema.
- Trocar o token exige atualizar os dois e o segredo TELEGRAM_BOT_TOKEN no GitHub.

## Pontos a verificar antes de evoluir (vistos em 21/12/2026)
- PENDENCIAS.md e CHANGELOG.md estao fora de ordem, com itens antigos e numeros de rodada repetidos.
- orbit.yml executa painel2.py e depois dashboard.py; confirmar se painel2.py ainda e necessario.
- orbit.yml executa tg_comandos.py e menu_telegram.py, alem do leitor local: risco de um consumir o comando do outro.
- healthchecks.io e gatilho externo: configuracao nao confirmada.
- Parser OJOGODOBICHO: teste em orbit/teste_parser.py.

## Como continuar
Ler este arquivo, ESTADO.md, PROTOCOLO.md e PENDENCIAS.md. Fazer uma evolucao pequena, testar,
registrar no CHANGELOG.md e atualizar este arquivo quando a arquitetura mudar.
