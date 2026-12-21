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

## Acesso de outra pessoa
- GitHub: Settings > Collaborators, com a conta dela e verificacao em duas etapas.
- Telegram: ela envia /start; Actions > PT-RIO ORBIT > modo convite mostra o ID; acrescentar ao segredo TELEGRAM_CHAT_ID.

## Observacoes
- menu_telegram.py so registra o menu de comandos; nao le mensagens.
- O painel enviado pela nuvem e gerado por orbit/dashboard.py + painel_inst.py.
- Pontos abertos: PENDENCIAS.md.

## Como continuar
Ler este arquivo, ESTADO.md, PROTOCOLO.md e PENDENCIAS.md. Fazer uma evolucao pequena, testar,
registrar no CHANGELOG.md e atualizar este arquivo quando a arquitetura mudar.
