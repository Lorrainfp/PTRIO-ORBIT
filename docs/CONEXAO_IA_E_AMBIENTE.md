# Contrato público de conexão e ambiente — PT-RIO ORBIT

Este documento é a referência técnica para uma IA, pessoa ou automação que precise localizar o projeto, preparar um ambiente autorizado e conectar uma nova ferramenta sem criar caminhos paralelos.

> Segurança: este arquivo documenta caminhos, nomes de variáveis e procedimentos. Ele nunca deve conter valores de tokens, senhas, cookies, chaves privadas, IDs privados de chat ou URLs de healthcheck com segredo.

## 1. Raiz do projeto e caminhos

### Termux / Android
O caminho de trabalho convencional é:

```bash
cd ~/PTRIO-ORBIT
git rev-parse --show-toplevel
```

Não presuma que a pasta esteja nesse endereço em toda instalação. O comando `git rev-parse --show-toplevel` identifica a raiz real do checkout. O menu operacional fica em `orbit/menu.sh`.

### GitHub Actions
A raiz é o diretório de checkout fornecido pelo runner, normalmente `$GITHUB_WORKSPACE`. Os workflows ficam em `.github/workflows/`.

### Mapa de diretórios
| Caminho | Responsabilidade |
|---|---|
| `orbit/` | Orquestração, painel, Telegram, CLI, relatórios, auditoria e testes de integração. |
| `runtime/` | Coletores, parsers, normalização, calendário, laboratório e regras centrais. |
| `data/raw_in/` | Capturas originais recebidas das fontes; preservar como evidência. |
| `data/store/data.db` | Banco de observações, resultados, fontes e trilha de ingestão. |
| `data/store/raw/` | Arquivos brutos arquivados; preservar. |
| `data/lab/lab.db` | Banco de previsões, avaliações e outcomes do laboratório. |
| `data/state.json`, `data/runs.jsonl` | Estado operacional e registros de execução. |
| `site/` | Artefatos gerados. O painel oficial é `site/index.html`; não editar manualmente. |
| `docs/` | Arquitetura, contratos, catálogos e documentação técnica. |
| `.github/workflows/` | Agendamento, execução, validação e publicação. |

O banco SQLite unificado ainda é uma migração planejada, não presumir que exista `data/orbit.db`. Até a migração auditada, os dois bancos acima são distintos e devem ser tratados conforme seus contratos atuais.

## 2. Entradas oficiais e fluxo

- Termux: `bash orbit/menu.sh`.
- Telegram: comando público `/orbit`, definido em `orbit/catalogo_comandos.py` e publicado por `orbit/menu_telegram.py`.
- GitHub Actions: workflow `.github/workflows/orbit.yml`; entrada manual por `workflow_dispatch`, com `modo` e, quando autorizado, `tg_cmd`.
- Motor de painel: `orbit/dashboard.py`, que coordena a coleta de dados para apresentação e chama `orbit/painel_inst.py`, o renderer institucional.
- Arquivo oficial: `site/index.html`. Termux e Telegram devem consumir a mesma saída oficial; não criar painel HTML alternativo.
- Envio Telegram: `orbit/tg.py`; recepção/dispatcher na nuvem: `orbit/tg_comandos.py`; poller local: `orbit/poller_local.py`.

O Termux deve regenerar o painel oficial com `python3 orbit/dashboard.py "$ROOT" "$ROOT/site"` e abrir `site/index.html` por `termux-open`. O Telegram deve enviar o mesmo `site/index.html` produzido pelo motor oficial. Uma falha do renderer oficial deve ser reportada; nunca trocar silenciosamente para `painel2.py`.

## 3. Credenciais: nomes e locais autorizados

### GitHub Actions
O workflow mapeia os seguintes Secrets para variáveis de ambiente:

| Secret no GitHub | Variável de ambiente consumida | Uso |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | `TG_TOKEN` | Token do bot Telegram. |
| `TELEGRAM_CHAT_ID` | `TG_CHAT` | Um ou mais IDs de destino, separados por vírgula. |
| `HEALTHCHECKS_PING_URL` | `HC_URL` | URL privada de ping do Healthchecks, se configurada. |
| `GITHUB_TOKEN` | `GH_TOKEN` | Token temporário fornecido pelo próprio GitHub Actions. |

Configuração: GitHub → Settings → Secrets and variables → Actions. Criar/atualizar os nomes acima com valores fornecidos pelo proprietário. Não colocar os valores em arquivos versionados.

### Termux
O poller local lê, prioritariamente, as variáveis `TG_TOKEN` e `TG_CHAT` do ambiente e também o arquivo privado:

`$HOME/.ptrio_tg.env`

Formato local (somente nomes e marcadores; substituir no próprio aparelho, nunca neste repositório):

```ini
TG_TOKEN=COLOCAR_TOKEN_LOCALMENTE
TG_CHAT=COLOCAR_ID_AUTORIZADO_LOCALMENTE
```

Permissões recomendadas:

```bash
chmod 600 "$HOME/.ptrio_tg.env"
```

O dispatcher também aceita, como alternativa legada, um diretório indicado por `PTRIO_SEGREDOS` contendo `telegram.json`, ou `$HOME/.ptrio_segredos/telegram.json`. Estrutura esperada: chaves `token` e `chat_id`. Manter esses arquivos fora do repositório e com permissões restritas.

`PTRIO_TG_API` é opcional e só deve ser definido quando houver uma API Telegram compatível autorizada; por padrão usa a API oficial.

### Regras de segurança
1. Nunca pedir para uma IA revelar, imprimir ou copiar valores secretos.
2. Nunca gravar credenciais em `orbit/`, `runtime/`, `docs/`, `ESTADO.md`, logs, PDFs ou issues.
3. Se um token aparecer em commit, log ou mensagem pública, revogá-lo e gerar outro imediatamente.
4. Uma IA pode verificar a presença de uma variável sem imprimir seu valor: `test -n "${TG_TOKEN:-}"`.
5. IDs de chat são dados de acesso e não devem ser publicados.
6. Não usar `env`, `set -x` ou dumps completos de configuração em logs de CI.

## 4. Portas de integração (pontos de extensão)

Neste projeto, “porta” significa contrato lógico de integração, não uma porta TCP aberta. O sistema não deve abrir um servidor de rede só para permitir a entrada de outra IA.

| Porta lógica | Contrato | Adaptador atual | Como integrar sem duplicar |
|---|---|---|---|
| CLI local | Comando de entrada e código de saída | `orbit/menu.sh` | Acrescentar ação ao menu/catalogo e chamar o motor existente. |
| Comandos e menus | Chaves de ação, rótulos, descrição e callback | `orbit/catalogo_comandos.py` | Registrar uma ação única e ligar o handler local/nuvem. |
| Telegram | Receber comando/callback e enviar mensagem/arquivo | `orbit/tg_comandos.py`, `orbit/poller_local.py`, `orbit/tg.py` | Reutilizar dispatcher e funções de envio; não criar bot/poller concorrente. |
| Painel | Dados preparados → HTML institucional | `orbit/dashboard.py` → `orbit/painel_inst.py` | Estender o renderer oficial e seus testes; não criar segundo painel. |
| Dados históricos | Consultas SQLite com escopo definido | `data/store/data.db`, `data/lab/lab.db` | Usar conexão somente leitura para análise; não escrever fora do motor autorizado. |
| Coleta | Fonte → captura original → parser → validação → armazenamento | `runtime/` | Criar adaptador/parsers testáveis e preservar o arquivo original recebido. |
| Automação | Execução agendada ou manual | `.github/workflows/orbit.yml` | Acrescentar workflow/entrada documentada, com permissões mínimas e falha explícita. |
| Documentos | Arquivos gerados, manifesto e hashes | `orbit/artefatos_telegram.py` | Registrar o artefato no catálogo e validar formato/hash antes de entregar. |
| Governança multi-IA | Proposta → diff → testes → PR → revisão | `PROTOCOLO_IA.md`, `PASSAGEM_IA.md` | Toda IA declara arquivos, risco, evidência, testes, commit/PR e pendências. |

### Contrato para uma nova IA ou serviço
Toda integração nova deve declarar:
- nome e finalidade;
- porta lógica utilizada;
- caminho de entrada e saída;
- arquivos/módulos que pretende ler ou alterar;
- variáveis de ambiente necessárias (somente nomes);
- permissões mínimas;
- formato de dados e erros;
- timeout/retry e idempotência, quando houver rede;
- testes automatizados e evidência de execução;
- procedimento de desligamento/rollback.

Nenhum serviço HTTP/TCP deve ser exposto por padrão. Se uma API local ou remota for aprovada futuramente, documentar porta, interface, autenticação, escopo de rede, rate limit, logs sem segredos e testes de segurança antes de habilitá-la.

## 5. Regras de propriedade e escrita

- Enquanto a nuvem estiver ativa, ela é a proprietária do livro-razão; o Termux consulta os bancos locais em modo somente leitura.
- Não permitir dois escritores concorrentes no mesmo banco SQLite.
- Não alterar `data/` para fazer teste passar.
- Não mover nem apagar `data/raw_in/`, `data/store/raw/` ou bancos sem backup, inventário de consumidores e teste de restauração.
- A unificação futura deve preservar IDs, relações, contagens, hashes, triggers, views e trilhas de auditoria.
- Comparações de grupos são estritamente pareadas: exatamente dois grupos por comparação.

## 6. Sequência obrigatória para uma IA entrante

1. Identificar a raiz com `git rev-parse --show-toplevel`.
2. Ler `PASSAGEM_IA.md`, `PROTOCOLO_IA.md`, `ESTADO.md`, `PENDENCIAS.md`, `CHANGELOG.md` e este contrato.
3. Verificar branch, commit, status Git, PRs e workflows recentes.
4. Mapear o caminho real antes de alterar qualquer arquivo.
5. Procurar referências estáticas e dinâmicas, imports, workflows, catálogo, Termux e Telegram.
6. Fazer uma mudança lógica por PR sempre que possível.
7. Executar testes focados e regressões; registrar o resultado verdadeiro.
8. Não fazer merge, publicar segredo, apagar histórico ou mudar visibilidade do repositório sem autorização explícita.
9. Atualizar documentação, changelog e pendências.
10. Entregar resumo com diff, commit/PR, testes, riscos e validação operacional ainda necessária.

## 7. Limitações atuais que não podem ser escondidas

- O repositório `Lorrainfp/PTRIO-ORBIT` está atualmente privado. Um documento versionado nele não é público enquanto essa visibilidade não mudar ou enquanto não houver uma cópia em repositório público separado.
- Não tornar o repositório inteiro público como consequência automática de tornar este documento público: isso pode expor código, histórico, dados e arquivos operacionais. Publicar somente este contrato exige um destino público separado ou uma decisão consciente sobre a visibilidade do repositório.
- A integração de painel único no Termux precisa ser validada no próprio Android e comparada com o HTML enviado pelo Telegram.
- A migração para um único SQLite ainda precisa ser executada em etapa separada e auditada.
- A documentação descreve as portas de extensão; ela não concede credenciais, permissões ou acesso a sistemas externos por si só.
