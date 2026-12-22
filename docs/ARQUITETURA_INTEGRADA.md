# PT-RIO ORBIT — contrato de operação

**Objetivo:** manter uma cadeia única e verificável entre dados históricos, motor analítico, painel institucional, Termux, GitHub Actions e governança. O ChatGPT apoia auditorias, desenvolvimento e revisão; não substitui os registros do repositório.

## Fonte oficial por camada

1. **Histórico e dados:** `data/raw_in/`, `data/store/data.db` e `data/lab/lab.db`. Preservar os originais. Painel, auditoria e PDF consultam os bancos em modo somente leitura.
2. **Motor central:** `runtime/` contém coleta, parsers, normalização, calendário, hipóteses e laboratório. Alterações exigem atualizar e validar `runtime/SHA256SUMS`.
3. **Apresentação:** `orbit/dashboard.py` coordena o HTML; `orbit/painel_inst.py` é o renderer web oficial. `site/index.html` é o único painel institucional. `orbit/tela.py` e `orbit/painel2.py` são utilitários textuais locais, não painéis web concorrentes.
4. **Operação:** `orbit/menu.sh` é a entrada do Termux. `orbit/orbit.sh` e `.github/workflows/` executam e validam as rotinas do GitHub Actions. Toda saída deve permitir identificar o commit de origem.
5. **Documentos:** `orbit/artefatos_documentos.py` gera, valida e empacota HTML, PDF, PNG, CSV, JSON, manifesto e governança. Não envia mensagens nem depende de serviço de chat.
6. **Governança:** `ESTADO.md`, `CHANGELOG.md`, `PENDENCIAS.md`, `DIARIO_OPERACIONAL.md`, `PROTOCOLO.md`, `PROTOCOLO_IA.md` e `PASSAGEM_IA.md`.

## Acesso ao painel

- Menu Termux: `bash orbit/menu.sh`, opção 1.
- Execução direta: `python3 orbit/dashboard.py . site`.
- Abertura no Android: `termux-open "$PWD/site/index.html"`.
- O painel só deve ser considerado atualizado depois de conferir commit, horário, manifesto e hashes.

## Regras obrigatórias

- Não editar `data/` manualmente nem alterar resultados históricos durante geração de painel, PDF ou ZIP.
- Nunca substituir silenciosamente o renderer oficial por um legado. Falha do renderer oficial deve reprovar a geração.
- O manifesto deve identificar dependências de código, workflows, bancos e artefatos; se qualquer dependência ou commit mudar, a verificação deve exigir regeneração.
- O ZIP é pacote de consulta e transferência, não backup dos bancos.
- Comparações entre grupos são estritamente pareadas: exatamente dois grupos por análise.
- G1 considera somente o primeiro prêmio; G5 considera qualquer um dos cinco, conforme a definição do estudo.
- Distinguir frequência observada, probabilidade teórica, associação e previsão.
- Preservar o histórico documental de integrações antigas, mas não reativar código, comandos, credenciais ou workflows de mensageria.
- Nenhum merge automático. Entregar branch/PR e aguardar aprovação humana.

## Critérios de aceite

- Painel oficial gerado localmente e aberto pelo Termux.
- CI de sintaxe, testes, geração e validação documental concluída.
- Bancos íntegros e sem alterações não autorizadas.
- Manifesto com commit e hashes correspondentes à geração.
- Estado, changelog, pendências e passagem atualizados.


## Mensageria — suspensão temporária e referência futura

Telegram está fora da arquitetura de execução atual. A operação vigente é Termux + GitHub Actions + apoio do ChatGPT. Não instalar, chamar ou reativar bot/poller/dispatcher/workflows até autorização expressa e homologação ponta a ponta.

Preservar como referência futura: API base `https://api.telegram.org`; override `PTRIO_TG_API`; endpoints Bot API `/bot<TG_TOKEN>/sendMessage`, `sendDocument`, `sendPhoto`, `getUpdates`, `setMyCommands`, `answerCallbackQuery`, `editMessageMedia`; nomes históricos de credenciais `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `TG_TOKEN`, `TG_CHAT`, `TG_CMD`; configuração local histórica `~/.ptrio_tg.env` e `~/.ptrio_segredos/telegram.json`. São referências, não integrações ativas.

Não registrar valores de tokens, IDs privados ou URLs autenticadas em arquivos versionados. Preservar os valores já existentes no armazenamento de segredos; não os excluir nesta etapa. A futura implementação deve revalidar permissões, fluxo, limites, entrega de arquivos e privacidade.


## Engenharia e rastreabilidade — vista explodida

O módulo orbit/mapa_engenharia.py inventaria peças, caminhos, contratos e propagação lógica de falhas. O painel único incorpora a vista e o simulador; site/engenharia.json contém inventário e hashes de código, sem bancos nem raws. Simulação é estática/sintética, não teste prático de fonte, Android, SQLite oficial ou URL pública. Consulte docs/ENGENHARIA_RASTREABILIDADE.md e docs/RELATORIO_IMPACTO_QUARENTENA_E_OPERACAO.md.
