# Passagem de serviço para IA — PT-RIO ORBIT

**Leia este arquivo antes de propor ou executar mudanças.** O contrato técnico detalhado está em [docs/ARQUITETURA_INTEGRADA.md](docs/ARQUITETURA_INTEGRADA.md).

## Objetivo operacional

Manter um único sistema coerente entre GitHub Actions, repositório, Termux, Telegram, bancos históricos, painel, relatórios e documentos. Os módulos podem ser separados, mas não podem divergir em dados, regras, versões ou resultados.

## Fonte oficial por camada

1. **Dados históricos:** `data/raw_in/`, `data/store/data.db` e `data/lab/lab.db`. Preservar os originais. Painel, auditoria e PDF devem ler os bancos em modo somente leitura.
2. **Motor central:** `runtime/` — coleta, parsers, normalização, calendário, hipóteses e laboratório. Mudanças em runtime exigem atualizar `runtime/SHA256SUMS`.
3. **Apresentação:** `orbit/dashboard.py` coordena o HTML e `orbit/painel_inst.py` é o renderer web oficial. `orbit/painel2.py` e `orbit/tela.py` mantêm a interface local de terminal; não são fonte alternativa do painel web.
4. **Comunicação:** `orbit/poller_local.py`, `orbit/tg_comandos.py`, `orbit/tg.py`, `orbit/menu_telegram.py` e `orbit/catalogo_comandos.py`. O catálogo central define comandos, descrições, ajuda e botões; `orbit/auditoria_dependencias.py` mapeia referências sem excluir arquivos. Verificar o caminho local e o caminho da nuvem e confirmar handler funcional.
5. **Operação:** `orbit/orbit.sh` e `.github/workflows/` executam, validam e publicam. O Termux pode executar comandos locais, mas toda saída deve identificar a versão de origem.
6. **Governança:** `ESTADO.md`, `CHANGELOG.md`, `PENDENCIAS.md`, `DIARIO_OPERACIONAL.md`, `PROTOCOLO.md`, `PROTOCOLO_IA.md` e este arquivo.

## Entrega de documentos

- `python orbit/artefatos_telegram.py . build`: regenera os documentos oficiais.
- `python orbit/artefatos_telegram.py . check`: verifica hashes, dependências, commit e ZIP.
- `site/ptrio_documentos.zip`: pacote integral com HTMLs, JSON, PDFs, PNGs, manifestos e governança.
- `site/ptrio_sistema.pdf`: PDF de passagem de serviço que também incorpora o conteúdo legível de `index.html`, `critica.html` e `forense.html`.
- `/documentos`: gera/valida e entrega pacote, PDF consolidado e painel HTML; os demais arquivos ficam no ZIP.
- `/integracao`: diagnóstico somente leitura de bancos, hashes do runtime, painel, manifesto e arquivos de integração.
- `/verificar`: valida a última geração sem regenerar.

## Regras imutáveis

- Nunca editar `data/` manualmente nem modificar resultados históricos para fazer testes passarem.
- Nunca publicar renderer legado silenciosamente quando `painel_inst` falhar. Falha do painel oficial deve reprovar a geração.
- Não considerar um arquivo atual só porque existe: conferir commit, manifesto, hash e conteúdo.
- Não excluir arquivo sem mapear importações, chamadas, workflows, Termux, Telegram, uso dinâmico e histórico Git.
- Comparações entre grupos são estritamente pareadas: exatamente dois grupos por análise.
- G1 considera somente o primeiro prêmio; G5 considera qualquer um dos cinco.
- Não confundir frequência observada, probabilidade teórica, força de propagação e previsão.
- Nenhum merge automático. Entregar branch/PR e aguardar validação/aprovação humana.
- Nunca incluir tokens, IDs privados ou credenciais no código, logs, PDF ou contexto enviado a outras IAs.

## Protocolo de colaboração entre IAs

A IA que receber esta passagem deve responder neste formato:
1. Diagnóstico e objetivo.
2. Evidência concreta (arquivo, função, trecho ou teste).
3. Arquivos que pretende alterar e motivo.
4. Riscos e compatibilidade com as seis camadas.
5. Testes executados e resultado real.
6. Diff/commit/PR e pendências.
7. O que precisa de decisão humana.

Não repetir varreduras já concluídas sem motivo. Não afirmar que algo funciona sem teste. Não inventar métricas, arquivos, comandos ou resultados. Se o contexto estiver incompleto, pedir o artefato exato antes de alterar.

## Estado desta evolução

Esta evolução introduz:
- falha fechada do painel web, sem fallback silencioso para o renderer antigo;
- identificação do renderer e commit no HTML oficial;
- manifesto que rastreia os principais motores, adaptadores, workflows, bancos e documentos e reprova se o commit mudar;
- PDF de sistema com conteúdo legível dos três HTMLs oficiais;
- entrega Telegram reduzida a três arquivos principais, com todos os demais no ZIP;
- confirmação imediata e geração do pacote em worker no poller local;
- comando `/integracao` nos caminhos local e nuvem;
- testes de regressão específicos.

**Não é certificado ainda como integração integral de produção.** A CI desta branch precisa passar e os comandos, botões, envio real de arquivos, sincronização Termux/GitHub e preservação dos bancos precisam de validação operacional. Os arquivos históricos e possíveis obsoletos não foram apagados.

## Continuação

Ler `ESTADO.md`, `PENDENCIAS.md`, `CHANGELOG.md` e `docs/ARQUITETURA_INTEGRADA.md`. Rodar `/integracao` e `/verificar`; para regenerar tudo, usar `/documentos`. Registrar cada alteração e manter este documento atualizado.


## Complemento do estudo do painel (0049)
- `orbit/painel_estudo.py` acrescenta cinco blocos ao renderer institucional: rastreabilidade, projeção descritiva da H1, qualidade/cobertura, estabilidade e sobreposição entre estratégias.
- Testes: `python3 -m unittest orbit.test_painel_estudo -v`.
- Todas as consultas SQLite são somente leitura. Não altera `data/`, `runtime/`, previsões, outcomes, agenda, tokens nem entrega Telegram.
- Valores extraídos do dossiê reconstruído de PDF não são tratados como números atuais confirmados; a validação real ocorre quando o painel é gerado sobre os bancos atuais.


## Unidade dos três relatórios e pacote do dossiê
- Único overview web oficial: `site/index.html`, gerado por `orbit/dashboard.py` com `orbit/painel_inst.py`.
- Relatórios complementares: `site/critica.html` e `site/forense.html`; não são painéis concorrentes.
- Tema compartilhado: `orbit/painel_tema.py`, usado pelos três renderers.
- `DOSSIE_PAINEL.md` é incluído no manifesto e no ZIP integral, junto de `PASSAGEM_IA.md` e `CHANGELOG.md`.
- Teste de integração: `python3 -m unittest orbit.test_integracao_sistema -v`.


## Contrato de conexão para novas IAs e ferramentas

A referência técnica de entrada é [docs/CONEXAO_IA_E_AMBIENTE.md](docs/CONEXAO_IA_E_AMBIENTE.md). Ela contém os caminhos de diretórios, arquivos de configuração, nomes das variáveis, portas lógicas de integração e regras de segurança. Leia também [NORTE_DO_SISTEMA.md](NORTE_DO_SISTEMA.md) para entender a origem, os objetivos e o destino do projeto.

- Raiz Termux convencional: `~/PTRIO-ORBIT`; confirme sempre com `git rev-parse --show-toplevel`.
- Raiz GitHub Actions: `$GITHUB_WORKSPACE`.
- Configuração local Telegram: `$HOME/.ptrio_tg.env`, com `TG_TOKEN` e `TG_CHAT`; alternativa legada documentada em `docs/CONEXAO_IA_E_AMBIENTE.md`.
- GitHub Actions: Secrets `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `HEALTHCHECKS_PING_URL`; o workflow injeta as variáveis de ambiente correspondentes.
- Nunca publicar os valores das credenciais. Publicar somente nomes, caminhos e instruções.
- Portas de integração são contratos lógicos; não abrir portas TCP/HTTP sem projeto, autenticação e aprovação.
- Painel único: `orbit/dashboard.py` + `orbit/painel_inst.py` geram `site/index.html`. O Termux deve abrir esse HTML; o Telegram deve entregar o mesmo artefato. Calendário e filtros permanecem dentro do painel.
- Não presumir que o SQLite único já existe: a migração de `data/store/data.db` e `data/lab/lab.db` para `data/orbit.db` continua sendo etapa futura e auditada.

O repositório está privado no momento. Para tornar somente a documentação pública, publicar uma cópia em um repositório público dedicado ou decidir conscientemente sobre a visibilidade do repositório inteiro. Não alterar a visibilidade do projeto completo sem avaliar os dados e o histórico que seriam expostos.
