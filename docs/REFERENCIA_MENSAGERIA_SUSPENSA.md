# Referência de mensageria — suspensa temporariamente

**Estado em 22/12/2026: SUSPENSA.** O titular decidiu retirar a integração Telegram do caminho ativo devido a falhas recorrentes. A operação atual é exclusivamente Termux + GitHub Actions + ChatGPT.

Este documento preserva endereços, nomes de variáveis e contratos técnicos para uma possível reimplementação futura. Não representa autorização para executar ou reativar a integração.

## Referências preservadas

- API base: `https://api.telegram.org`
- Variável histórica para substituir a base: `PTRIO_TG_API`
- Rotas Bot API usadas:
  - `https://api.telegram.org/bot<TG_TOKEN>/sendMessage`
  - `https://api.telegram.org/bot<TG_TOKEN>/sendDocument`
  - `https://api.telegram.org/bot<TG_TOKEN>/sendPhoto`
  - `https://api.telegram.org/bot<TG_TOKEN>/getUpdates`
  - `https://api.telegram.org/bot<TG_TOKEN>/setMyCommands`
  - `https://api.telegram.org/bot<TG_TOKEN>/answerCallbackQuery`
  - `https://api.telegram.org/bot<TG_TOKEN>/editMessageMedia`
- Segredos históricos no GitHub Actions: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.
- Variáveis históricas de ambiente: `TG_TOKEN`, `TG_CHAT`, `TG_CMD`, `PTRIO_TG_API`.
- Variáveis de limites antigas: `TG_MAX_TXT`, `TG_MAX_DOC`, `TG_MAX_PHO`.
- Arquivos locais históricos: `~/.ptrio_tg.env` e `~/.ptrio_segredos/telegram.json`.
- Identificadores de chat eram enviados no campo `chat_id`; `TG_CHAT` aceitava uma lista separada por vírgulas.
- Métodos de envio/documentos: `sendMessage`, `sendDocument`, `sendPhoto`; recebimento antigo por `getUpdates`; publicação do menu por `setMyCommands`.

## Regras de preservação e segurança

1. Não apagar os nomes dos segredos nem os endereços acima.
2. Não apagar, rotacionar ou recriar os valores já existentes nos segredos do GitHub nesta etapa.
3. Não copiar valores reais de token, chat ID privado, URL autenticada ou arquivo de credenciais para Git, dossiês, logs ou conversas.
4. O código e os workflows atuais não devem ler essas credenciais nem chamar a API Telegram.
5. Não manter bot, poller, dispatcher, callback, comando, notificação ou envio de arquivo ativos.
6. Reimplementação somente após nova autorização expressa, em PR separado, com testes de autenticação, autorização de chat, duplicidade, limites, entrega/hash de arquivos, recuperação de falhas e validação ponta a ponta.

## Serviços externos não relacionados ao Telegram

O acionamento GitHub continua documentado em `EXTERNO.md`: endpoint de workflow dispatch, PAT de escopo restrito e variável `PTRIO_PAT`. O vigia Healthchecks mantém o segredo `HEALTHCHECKS_PING_URL` e o padrão `https://hc-ping.com/<uuid>`. Enquanto Telegram estiver suspenso, alertas devem usar e-mail ou outro canal expressamente aprovado; não configurar envio Telegram.

## Histórico técnico

A especificação antiga de menus e ações foi removida do caminho ativo. Para reconstruir detalhes históricos, consultar o histórico Git dos antigos arquivos `orbit/tg.py`, `orbit/tg_comandos.py`, `orbit/poller_local.py`, `orbit/menu_telegram.py`, `runtime/ptrio_telegram.py` e `docs/CATALOGO_TELEGRAM.md`. Não restaurar esses arquivos diretamente na branch principal.
