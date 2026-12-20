# Pendencias (escolha UMA por rodada)

_Revisado em 2026-12-19 (rodada 0006): endurecimento de CI; nenhuma pendencia da lista fechada._

Atualizado em 2026-12-19 (rodada 0005). Itens 1, 2 e 8 tem codigo/instrucoes; 3, 4, 5, 6 e 7 aguardam arquivos ou decisao.

1. [instrucoes prontas - acao externa] Gatilho externo (agendador gratuito ou celular) para nao depender so da agenda do GitHub, que perde disparos. Ver EXTERNO.md (cron-job.org + PAT fine-grained) e orbit/trigger_remoto.sh.
2. [codigo pronto - falta configurar] Vigia externo de verdade: avisar quando a nuvem para. orbit.yml pinga HEALTHCHECKS_PING_URL (sucesso) e .../fail (falha); criar check no healthchecks.io e segredo (ver EXTERNO.md). Pausar o check quando ORBIT_ATIVO=false.
3. [bloqueado: anexar tg_comandos.py e orbit/orbit.sh] Comandos /status e /hoje no Telegram com offset guardado em data/ (a versao da 0002 repetia respostas e foi desativada).
4. [bloqueado: anexar gerador do painel e orbit/orbit.sh] Painel: tabela dos palpites de hoje por estrategia e placar ao vivo com comparacao ao acaso.
5. [bloqueado: anexar coleta/orbit.sh e testar rede do GitHub] Segunda fonte de dados que a nuvem alcance (o Resultado Facil bloqueia o GitHub): hoje ha uma fonte so.
6. [decisao do titular] Painel com link publico: decidir hospedagem (repositorio publico so do painel ou outro servico). Precisa do caminho do HTML gerado e de token de publicacao.
7. [bloqueado: anexar schema/consultas do livro-razao] Auditoria do livro-razao considerando lacunas preenchidas depois ("as-of").
8. [codigo pronto - testado localmente; nao testado no GitHub real] Compactar brutos SEM apagar originais: orbit/backup_raw.sh (tar.gz + restauracao com cmp) e passo dominical no orbit.yml (artifact ptrio-raw-semanal). git gc nao se aplica ao runner efemero.
