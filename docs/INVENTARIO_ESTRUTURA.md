# Inventário e organização de diretórios — PT-RIO ORBIT

## Estado observado no Git

Inventário baseado na árvore versionada da integração 0050, sem mover, apagar ou reescrever bases:

- Diretórios funcionais de primeiro nível: `.github/`, `data/`, `docs/`, `orbit/` e `runtime/`.
- `site/` é saída gerada e está excluída do Git por `.gitignore`.
- Documentos Markdown na raiz são contratos/artefatos de governança e operação; vários são referenciados diretamente pelo Telegram e pelos workflows.
- `data/raw_in/` mantém capturas brutas por fonte e data.
- `data/store/raw/` mantém arquivos brutos endereçados por conteúdo/hash.
- `data/store/` e `data/lab/` são camadas de persistência distintas; não misturar observações coletadas com previsões/avaliações do laboratório.
- `orbit/` contém apresentação, adaptadores Telegram, governança, relatórios, automação e testes.
- `runtime/` contém motor de coleta, parsers, calendário e componentes de execução.

## Responsabilidade de cada diretório

| Caminho | Responsabilidade | Regra |
|---|---|---|
| `.github/workflows/` | Agendamento, CI, publicação e notificações | Workflows versionados e auditáveis |
| `data/raw_in/` | Capturas originais por fonte/data | Preservar evidência; não editar como dado normalizado |
| `data/store/` | Store de observações e raws por hash | Consultas analíticas em somente leitura |
| `data/lab/` | Previsões, avaliações e logs do laboratório | Não misturar com o store |
| `runtime/` | Motor central de coleta e processamento | Regras de domínio ficam aqui |
| `orbit/` | Interfaces, relatórios, Telegram, auditorias e testes | Adaptadores não duplicam regras do motor |
| `docs/` | Contratos, catálogos e arquitetura | Documentação institucional |
| `site/` | HTML, PDF, PNG, JSON, TXT e manifesto gerados individualmente | Saída regenerável; não é fonte histórica |
| raiz | Estado, protocolo, changelog, passagem e governança | Manter caminhos existentes enquanto houver referências |

## Inventário dos módulos de interface e operação

| Módulo | Uso identificado | Classificação |
|---|---|---|
| `orbit/painel_inst.py` | Renderer do painel web oficial | Ativo |
| `orbit/dashboard.py` | Coleta agregada e coordenação do HTML | Ativo |
| `orbit/painel2.py` | Geração de painel local/alternativo | Ativo no menu Termux; não é o painel web oficial |
| `orbit/tela.py` | Interface textual/local | Ativo no Termux |
| `orbit/menu.sh` | Menu operacional do Termux | Ativo |
| `orbit/tg_comandos.py` | Recepção e despacho de comandos Telegram | Ativo |
| `orbit/menu_telegram.py` | Registro de comandos Telegram | Ativo |
| `orbit/catalogo_comandos.py` | Fonte única do catálogo Telegram | Ativo |
| `orbit/tg.py` | Envio de mensagens/arquivos e gestão de chat | Ativo |
| `orbit/telegram_termux.py` | Gera, valida e envia os artefatos individualmente no Termux | Ativo; envio sob demanda |
| `orbit/exportar_catalogo_telegram.py` | Gera o documento de árvore a partir do catálogo | Ativo; evita divergência de ordem |
| `runtime/ptrio_telegram.py` | Configuração e envio local, sem recepção de comandos | Ativo; função diferente de tg_comandos |
| `orbit/orbit.sh` | Orquestração de rotina | Ativo |
| `orbit/integracao.py` | Diagnóstico integrado somente leitura | Ativo |
| `orbit/auditoria_dependencias.py` | Mapa estático de referências | Ativo; não remove arquivos |

## Fluxo único de menus e documentos

`orbit/catalogo_comandos.py` define a ordem, os rótulos, as chaves, os caminhos e os tipos de envio. `orbit/menu_telegram.py`, `orbit/tg_comandos.py`, `orbit/poller_local.py`, `orbit/telegram_termux.py` e `orbit/exportar_catalogo_telegram.py` consomem essa fonte. A lista de arquivos no Telegram e no Termux é a mesma. PDFs, HTMLs, JSON, TXT, Markdown e PNGs são entregues separadamente; nenhum ZIP documental é criado ou enviado. Os aliases antigos `/pacote`, `/zip` e `/tudo` chamam a entrega individual.

## Candidatos a obsolescência

Nenhum arquivo foi classificado como obsoleto apenas por nome, idade ou falta de referência textual. A busca estática não prova ausência de uso dinâmico, execução por workflow, comando manual no Termux ou dependência humana.

Em particular:
- `painel2.py` não deve ser apagado: o menu do Termux o chama.
- `tg.py` não deve ser apagado: a rotina usa seu caminho de envio.
- `runtime/ptrio_telegram.py` não substitui `tg_comandos.py`: um envia; o outro recebe e despacha.
- Os documentos da raiz não devem ser movidos enquanto os caminhos forem usados por Telegram, scripts ou workflows.
- `site/` pode ser regenerado; não deve ser tratado como arquivo-fonte.

## Política de reorganização

1. Não mover bancos, raws, manifestos, estado ou documentos de governança como parte de uma limpeza cosmética.
2. Não duplicar código nem catálogos para criar atalhos.
3. Antes de mover qualquer módulo, mapear imports Python, subprocessos, shell scripts, workflows, callbacks Telegram, caminhos documentados e uso no Termux.
4. Toda mudança de caminho deve atualizar os consumidores na mesma alteração e passar por CI.
5. Remoção exige prova de não uso e revisão explícita; candidatos ficam documentados até essa prova.
6. Os artefatos de `site/` são gerados a partir da mesma revisão e validados pelo gerador de documentos.

## Limitações desta auditoria

O inventário cobre a árvore versionada e referências textuais conhecidas. Não afirma cobertura de arquivos locais não versionados, secrets, variáveis GitHub, arquivos criados em runtime ou configurações externas do bot. A integridade dos bancos deve ser verificada no ambiente de execução por `/integracao` e `/integridade`.
