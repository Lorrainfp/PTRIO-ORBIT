# Telegram — comando público único e catálogo funcional

## Entrada oficial

O único comando publicado pelo método Telegram `setMyCommands` é:

| Comando | Descrição | Resultado |
|---|---|---|
| `/orbit` | Central PT-RIO ORBIT | Abre os menus por função |

`/menu` continua como alias de compatibilidade. `/start`, `/ajuda` e `/help` mostram a ajuda. Os atalhos antigos continuam aceitos pelo dispatcher, mas não são registrados como comandos públicos separados.

## Menus da central

### Painel e documentos

| Botão | Ação | Saída |
|---|---|---|
| Painel institucional HTML | `painel` | `site/index.html` |
| Crítica técnica | `critica` | `site/critica.html` |
| Auditoria forense | `forense` | `site/forense.html` |
| PDF do sistema | `sistema` | `site/ptrio_sistema.pdf` |
| Todos os documentos | `documentos` | ZIP integral, PDF do sistema e painel HTML |
| Verificar documentos e hashes | `verificar` | Validação do manifesto e artefatos |
| Relatório estatístico PDF | `pdf` | `site/relatorio.pdf` |
| Pacote ZIP | `pacote` | Pacote de documentos e gráficos |
| Gráfico H1 | `h1` | `site/plots/h1.png` |
| Estratégias | `strat` | `site/plots/strategies.png` |
| Mapa de cobertura | `heatmap` | `site/plots/heatmap.png` |

### Operação e dados

| Botão | Ação | Saída |
|---|---|---|
| Status operacional | `status` | Conteúdo de `ESTADO.md` |
| Resultados de hoje | `hoje` | Resultados de hoje em `data/store/data.db` |
| Estado do sistema | `estado` | Download de `ESTADO.md` |
| Cobertura das fontes | `fontes` | Auditoria das fontes |
| Atualização do painel | `refresh` | Informação sobre o próximo ciclo |
| Baixar arquivo | `baixar_menu` | Lista de arquivos permitidos |
| Definir proprietário | `owner` | Orienta `/owner local` ou `/owner cloud` |

### Auditoria e confiabilidade

| Botão | Ação | Saída |
|---|---|---|
| Diagnóstico integrado | `integracao` | `orbit/integracao.py`, somente leitura |
| Diagnóstico rápido | `diag` | Saúde, integridade e versão |
| Auditoria das fontes | `audit` | Revisão da coleta |
| Integridade SQLite | `integridade` | `PRAGMA integrity_check` em modo somente leitura |
| Testes de sintaxe | `testes` | Análise sintática dos módulos Python |
| Saúde dos arquivos | `saude` | Presença e tamanho dos arquivos principais |
| Logs recentes | `logs` | Últimos runs e commits |
| Histórico Git | `historico` | Últimos 15 commits |
| Comparar alterações | `comparar` | Diff recente e saúde |
| Análise estatística | `analisar` | Análise somente leitura |
| Versão e commit | `versao` | Branch, commit e Python |
| Backup operacional | `backup` | ZIP de backup rápido |

### Gestão e automação

| Botão | Ação | Saída |
|---|---|---|
| Listar agenda | `agenda` | Rotinas agendadas |
| Agendar rotina | `agendar` | Instrução de uso e encaminhamento para agente |
| Cancelar rotina | `cancelar` | Instrução de uso e encaminhamento para agente |
| Preparar PR de correção | `corrigir` | Pull request; sem merge automático |
| Preparar PR de atualização | `atualizar` | Pull request; sem merge automático |
| Deploy | `deploy` | Checagens e confirmação explícita |

## Arquivos disponíveis no submenu

| Chave para `/baixar` | Arquivo |
|---|---|
| `estado` | `ESTADO.md` |
| `leiame` | `LEIAME.md` |
| `changelog` | `CHANGELOG.md` |
| `pendencias` | `PENDENCIAS.md` |
| `protocolo` | `PROTOCOLO.md` |
| `passagem` | `PASSAGEM_IA.md` |
| `externo` | `EXTERNO.md` |
| `desvios` | `DESVIOS.md` |
| `relatorio` | `RELATORIO_H1_N250.md` |
| `painel` | `site/index.html` |
| `critica` | `site/critica.html` |
| `forense` | `site/forense.html` |
| `forense_json` | `site/forense.json` |
| `resumo_forense` | `site/forense_resumo.txt` |
| `sistema` | `site/ptrio_sistema.pdf` |
| `relatorio_pdf` | `site/relatorio.pdf` |
| `manifesto` | `site/manifesto_artefatos.txt` |
| `state` | `data/state.json` |

Uso: `/baixar NOME`. O menu de arquivos envia os mesmos itens por botões.

## Atalhos antigos mantidos

Os seguintes comandos continuam sendo tratados pelo dispatcher para não quebrar integrações e hábitos existentes. Eles não são publicados individualmente no menu principal do Telegram:

- Estado e consultas: `/status`, `/hoje`, `/estado`, `/owner`.
- Painel e arquivos: `/painel`, `/critica`, `/arquivo`, `/baixar`, `/forense`, `/auditoria-html`.
- Gráficos e relatórios: `/fontes`, `/pdf`, `/relatorio`, `/grafico`, `/h1`, `/estrategias`, `/strat`, `/heatmap`, `/pacote`, `/zip`, `/tudo`, `/documentos`, `/docs`, `/verificar`, `/check`, `/sistema`.
- Diagnóstico: `/versao`, `/logs`, `/log`, `/historico`, `/history`, `/saude`, `/health`, `/diagnostico`, `/diag`, `/integracao`, `/auditoria`, `/audit`, `/testes`, `/test`, `/integridade`, `/integrity`, `/comparar`, `/compare`, `/backup`, `/analisar`, `/analise`.
- Gestão: `/corrigir`, `/atualizar`, `/deploy`, `/agendar`, `/cancelar`, `/agenda`.

## Fonte de verdade e prevenção de duplicidades

- `orbit/catalogo_comandos.py` é a fonte única de comando público, categorias, botões, descrições e arquivos.
- `orbit/menu_telegram.py` publica somente `COMANDOS`, que contém apenas `orbit`.
- `orbit/tg_comandos.py` trata o comando público, os callbacks e os atalhos antigos.
- Testes em `orbit/test_telegram_catalog.py` verificam comando único, ações únicas, callbacks dentro do limite do Telegram e catálogo completo.
- Não manter cópias paralelas do catálogo em scripts ou workflows.
