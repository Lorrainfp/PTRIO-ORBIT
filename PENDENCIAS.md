# Pendencias (escolha UMA por rodada)

1. Verificacao automatica de Pull Requests (workflow que roda bash -n, sintaxe, SHA256SUMS e recusa mudanca em data/) e evolucoes via PR.
2. Vigia: alertar no Telegram se nenhuma rotina concluiu com sucesso por mais de 3 horas em dia de sorteio.
3. Painel: encurtar a linha de coleta em "Saude" e mostrar a tabela de evidencia de todas as estrategias (ao vivo e backtest).
4. Comandos de leitura no Telegram (/status, /hoje) respondidos pela propria rotina.
5. Backup semanal do estado (artefato ou release) e teste de restauracao.
6. Mostrar o horario real do sorteio (HH:20) alem do slot em hora cheia.
7. Compactar paginas brutas antigas (gzip) sem perder a rastreabilidade por hash.
8. Relatorio automatico quando a H1 chegar a n=250 (decisao com os numeros finais).
