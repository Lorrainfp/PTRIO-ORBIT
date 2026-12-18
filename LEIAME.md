# PT-RIO ORBIT (privado)

Rotina automatica do laboratorio PT-RIO no GitHub Actions. TESTE / NAO HOMOLOGADO.

- orbit/orbit.sh: a rotina (coleta, pontua, registra palpites, painel, Telegram).
- .github/workflows/orbit.yml: agenda (06:30, de hora em hora 09:40-22:40 e 23:30, horario de Sao Paulo).
- runtime/: codigo do laboratorio (copias verificadas por SHA-256). data/: store e livro-razao.
- Liga/desliga (pelo celular): bash ~/ptrio_nuvem.sh ativar | voltar | status
- Diagnostico (nao altera dados): gh workflow run orbit.yml -f modo=diagnostico
- Segredos (Settings > Secrets): TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID. Nunca no codigo. Repositorio PRIVADO.
- Depois de ativar, NAO rode a rotina no celular: dois livros-razao diferentes.
