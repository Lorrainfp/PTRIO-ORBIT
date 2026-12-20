# PT-RIO ORBIT (privado)

Rotina automatica do laboratorio PT-RIO no GitHub Actions. TESTE / NAO HOMOLOGADO.

- orbit/orbit.sh: a rotina (coleta, pontua, registra palpites, painel, Telegram).
- .github/workflows/orbit.yml: agenda a cada 20 min das 07:10 as 22:50, mais 23:30 e 00:10-01:10 (horario de Sao Paulo). A variavel ORBIT_ATIVO liga/desliga.
- runtime/: codigo do laboratorio (copias verificadas por SHA-256). data/: store e livro-razao.
- Liga/desliga (pelo celular): bash ~/ptrio_nuvem.sh ativar | voltar | status
- Diagnostico (nao altera dados): gh workflow run orbit.yml -f modo=diagnostico
- Segredos (Settings > Secrets): TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID. Nunca no codigo. Repositorio PRIVADO.
- Opcional: HEALTHCHECKS_PING_URL (vigia externo). Gatilho externo e vigia: ver EXTERNO.md.
- Depois de ativar, NAO rode a rotina no celular: dois livros-razao diferentes.
