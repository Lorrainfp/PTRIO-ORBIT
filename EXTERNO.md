# Sinais externos (gatilho e vigia)

Objetivo: nao depender so da agenda do GitHub (que perde disparos) e ser avisado quando a nuvem para.
Nada aqui guarda token no repositorio: o PAT fica no agendador externo ou em variavel de ambiente do celular.

## 1) Gatilho externo (pendencia 1)

### Token (fine-grained PAT)
1. GitHub > Settings > Developer settings > Personal access tokens > Fine-grained tokens > Generate new token.
2. Resource owner: Lorrainfp. Repository access: Only select repositories > PTRIO-ORBIT.
3. Permissions: Actions = Read and write; Metadata = Read (automatico). Contents nao e necessario.
4. Expiracao: 90 dias (anote para renovar).
5. Copie o token (aparece uma vez). Nao cole no chat, no repositorio nem em arquivo versionado.

### cron-job.org (agendador gratuito)
1. Crie a conta e um cron job.
2. URL: https://api.github.com/repos/Lorrainfp/PTRIO-ORBIT/actions/workflows/orbit.yml/dispatches
3. Metodo: POST.
4. Headers:
   - Authorization: Bearer <PAT>
   - Accept: application/vnd.github+json
   - X-GitHub-Api-Version: 2022-11-28
   - Content-Type: application/json
5. Body: {"ref":"main","inputs":{"modo":"auto"}}
6. Fuso: America/Sao_Paulo. Horario sugerido: a cada 20 min das 07:00 as 23:59; segundo job das 00:00 as 01:40.
7. Teste "Run now": deve responder 204; a execucao aparece em Actions.
Se o plano gratuito nao permitir cabecalhos, use outro agendador com cabecalhos (ex.: Cloudflare Worker com cron) ou o celular.

### Celular (Termux), opcional
- Guarde o PAT fora do repositorio: export PTRIO_PAT=... (ou ~/.ptrio_pat com chmod 600 e source).
- Disparo manual: bash orbit/trigger_remoto.sh auto
- Agendamento: cron do Termux ou termux-job-scheduler (o celular precisa estar ligado e online).

## 2) Vigia externo (pendencia 2)

healthchecks.io e um "dead man's switch": a rotina manda um sinal; se os sinais param, ele avisa.

1. Crie a conta e um check "PTRIO ORBIT".
2. Periodo/carencia iniciais: 1h / 30min. Depois que o gatilho externo estiver ativo, aperte (ex.: 30min / 20min).
3. Copie a Ping URL (https://hc-ping.com/<uuid>).
4. No GitHub: Settings > Secrets and variables > Actions > New repository secret: HEALTHCHECKS_PING_URL = <ping url>.
5. No healthchecks.io, configure a integracao (Telegram ou e-mail) e teste.
6. Como funciona: orbit.yml pinga a URL no fim de uma execucao auto com sucesso; em falha pinga <url>/fail; sem ping no prazo, o healthchecks avisa.

Atencao: quando pausar a rotina (ORBIT_ATIVO=false), pause tambem o check no healthchecks.io; senao ele avisa "parou". Ao reativar, retome o check.

## 3) Conferir
- Actions > PT-RIO ORBIT: execucoes disparadas pelo cron-job.org aparecem como "workflow_dispatch".
- healthchecks.io: o check fica "up" apos a primeira execucao auto com sucesso; teste o alerta com "Send test notification".
- Sem os segredos/contas acima, a rotina continua igual: os passos novos sao silenciosos.
