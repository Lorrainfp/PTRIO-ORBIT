# Operacao externa — somente GitHub

## Arquitetura adotada

O PT-RIO ORBIT deve operar sem Cloudflare, Workers, Pages externos, túneis, agendadores de terceiros ou serviços de monitoramento externos.

- **Conexão de desenvolvimento:** ChatGPT ↔ GitHub, pelo conector autorizado.
- **Execução:** GitHub Actions, no próprio repositório.
- **Publicação do painel:** GitHub Pages, pelo workflow `.github/workflows/orbit.yml`.
- **Acionamento:** agenda nativa do GitHub Actions ou execução manual em Actions.
- **Execução local opcional:** Termux, sem depender de serviço de nuvem adicional.

## Como executar

1. Abra Actions no repositório `Lorrainfp/PTRIO-ORBIT`.
2. Selecione **PT-RIO ORBIT**.
3. Toque em **Run workflow** e escolha a branch `main`.
4. Use `auto` para a rotina completa ou `diagnostico` para diagnóstico somente leitura.
5. Acompanhe a execução até concluir. A publicação só ocorre quando as etapas anteriores terminam com sucesso.

A agenda automática é controlada pela configuração do workflow e pela variável `ORBIT_ATIVO`. O horário do GitHub Actions pode variar; não deve ser tratado como relógio exato.

## Integrações desativadas / não utilizadas

- Cloudflare, Workers, Pages externos, Quick Tunnels e `cloudflared`: não fazem parte da arquitetura e não devem ser configurados.
- cron-job.org ou qualquer agendador externo: não utilizar.
- healthchecks.io ou vigia externo: não utilizar.
- Telegram e entrega por mensageria: permanecem suspensos; não são requisito para executar ou publicar o painel.

## Segurança e preservação

- Não colocar PAT, tokens, senhas ou URLs privadas em arquivos versionados ou no chat.
- Não apagar nem reescrever bancos, históricos, raws ou evidências para ajustar a infraestrutura.
- A integração ChatGPT–GitHub autoriza operações no repositório, mas não substitui a execução do workflow nem comprova que o site foi publicado.
- Considerar a publicação concluída somente após confirmar o sucesso do job `publicar` no GitHub Actions.
