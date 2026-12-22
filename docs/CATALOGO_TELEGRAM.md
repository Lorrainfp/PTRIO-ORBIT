# Catálogo único do Telegram e Termux — PT-RIO ORBIT

Documento gerado automaticamente de orbit/catalogo_comandos.py.
O mesmo módulo alimenta o menu Telegram na nuvem, o poller local do Termux,
os botões, a ajuda, os downloads e a entrega completa. A ordem abaixo é a ordem operacional.

## Entrada pública

| Comando | Descrição |
|---|---|
| /orbit | Central PT-RIO ORBIT: operacao, painel, auditoria e administracao |

Alias de entrada: /menu, /start, /ajuda e /help abrem a mesma central.

## Árvore principal

/orbit

### PAINEL E DOCUMENTOS
- **PT-RIO painel (HTML)** — ação painel. Gerar, validar e enviar o painel institucional oficial.
- **Crítica técnica (HTML)** — ação critica. Enviar a crítica técnica individual.
- **Auditoria forense (HTML)** — ação forense. Enviar a auditoria forense individual.
- **Manual consolidado do sistema (PDF)** — ação sistema. Enviar o PDF técnico consolidado.
- **Enviar documentos individuais** — ação documentos. Enviar cada PDF, HTML, JSON, TXT, Markdown e PNG separadamente; sem ZIP.
- **Verificar arquivos e hashes** — ação verificar. Conferir manifesto, tamanhos, hashes e fontes.
- **Relatório estatístico (PDF)** — ação pdf. Enviar o relatório estatístico em PDF.
- **Gráfico H1 (PNG)** — ação h1. Enviar o gráfico H1 como foto.
- **Gráfico de estratégias (PNG)** — ação strat. Enviar o gráfico de estratégias como foto.
- **Mapa de cobertura (PNG)** — ação heatmap. Enviar o mapa de cobertura como foto.

### OPERAÇÃO E DADOS
- **Status operacional** — ação status. Estado operacional atual.
- **Resultados de hoje** — ação hoje. Resultados registrados hoje.
- **Estado do sistema** — ação estado. Enviar ESTADO.md.
- **Cobertura das fontes** — ação fontes. Resumo das fontes coletadas.
- **Próxima atualização automática** — ação refresh. Consultar o próximo ciclo; não força geração.
- **Baixar arquivo** — ação baixar_menu. Abrir a lista única de arquivos autorizados.
- **Definir proprietário** — ação owner. Uso: /owner local ou /owner cloud.

### AUDITORIA E CONFIABILIDADE
- **Diagnóstico integrado** — ação integracao. Diagnóstico de componentes e dependências.
- **Diagnóstico rápido** — ação diag. Saúde, integridade e versão.
- **Auditoria das fontes** — ação audit. Revisão da coleta e das fontes.
- **Árvore do sistema (MD)** — ação arvore. Enviar inventário dos diretórios, módulos ativos e candidatos a obsolescência.
- **Catálogo Telegram (MD)** — ação catalogo_doc. Enviar a árvore de comandos gerada pelo catálogo único.
- **Integridade SQLite** — ação integridade. PRAGMA integrity_check em modo somente leitura.
- **Testes de sintaxe** — ação testes. Verificação sintática dos módulos Python.
- **Saúde dos arquivos** — ação saude. Presença e tamanho dos arquivos principais.
- **Logs recentes** — ação logs. Últimos runs e commits.
- **Histórico Git** — ação historico. Histórico recente de commits.
- **Comparar alterações** — ação comparar. Resumo das alterações recentes.
- **Análise estatística** — ação analisar. Análise somente leitura.
- **Versão e commit** — ação versao. Branch, commit e versão Python.

### GESTÃO E AUTOMAÇÃO
- **Listar agenda** — ação agenda. Listar rotinas agendadas.
- **Agendar rotina** — ação agendar. Instruções para criar rotina agendada.
- **Cancelar rotina** — ação cancelar. Instruções para cancelar rotina agendada.
- **Preparar PR de correção** — ação corrigir. Preparar pull request; não faz merge.
- **Preparar PR de atualização** — ação atualizar. Preparar pull request; não faz merge.
- **Deploy** — ação deploy. Solicitar deploy com confirmação explícita.

## Arquivos autorizados — mesma ordem do botão Arquivos

| Rótulo | Chave /baixar | Tipo Telegram | Caminho |
|---|---|---|---|
| Estado | estado | documento | ESTADO.md |
| Leia-me | leiame | documento | LEIAME.md |
| Changelog | changelog | documento | CHANGELOG.md |
| Pendências | pendencias | documento | PENDENCIAS.md |
| Protocolo | protocolo | documento | PROTOCOLO.md |
| Passagem IA | passagem | documento | PASSAGEM_IA.md |
| Dossiê do painel | dossie | documento | DOSSIE_PAINEL.md |
| Arquitetura integrada | arquitetura | documento | docs/ARQUITETURA_INTEGRADA.md |
| Catálogo Telegram | catalogo | documento | docs/CATALOGO_TELEGRAM.md |
| Árvore do sistema | inventario | documento | docs/INVENTARIO_ESTRUTURA.md |
| Externo | externo | documento | EXTERNO.md |
| Desvios | desvios | documento | DESVIOS.md |
| Painel HTML | painel | documento | site/index.html |
| Crítica HTML | critica | documento | site/critica.html |
| Forense HTML | forense | documento | site/forense.html |
| Forense JSON | forense_json | documento | site/forense.json |
| Resumo forense | resumo_forense | documento | site/forense_resumo.txt |
| PDF sistema | sistema | documento | site/ptrio_sistema.pdf |
| Relatório PDF | relatorio_pdf | documento | site/relatorio.pdf |
| Manifesto TXT | manifesto | documento | site/manifesto_artefatos.txt |
| Manifesto JSON | manifesto_json | documento | site/manifesto_artefatos.json |
| Estado JSON | state | documento | data/state.json |
| Gráfico H1 | h1 | foto | site/plots/h1.png |
| Gráfico estratégias | estrategias | foto | site/plots/strategies.png |
| Mapa de cobertura | cobertura | foto | site/plots/heatmap.png |
| Gráfico de sorteios | sorteios | foto | site/plots/draws.png |

## Ordem da entrega completa

01. sistema — site/ptrio_sistema.pdf (documento)
02. relatorio_pdf — site/relatorio.pdf (documento)
03. painel — site/index.html (documento)
04. critica — site/critica.html (documento)
05. forense — site/forense.html (documento)
06. forense_json — site/forense.json (documento)
07. resumo_forense — site/forense_resumo.txt (documento)
08. manifesto — site/manifesto_artefatos.txt (documento)
09. manifesto_json — site/manifesto_artefatos.json (documento)
10. estado — ESTADO.md (documento)
11. leiame — LEIAME.md (documento)
12. changelog — CHANGELOG.md (documento)
13. pendencias — PENDENCIAS.md (documento)
14. protocolo — PROTOCOLO.md (documento)
15. passagem — PASSAGEM_IA.md (documento)
16. dossie — DOSSIE_PAINEL.md (documento)
17. arquitetura — docs/ARQUITETURA_INTEGRADA.md (documento)
18. catalogo — docs/CATALOGO_TELEGRAM.md (documento)
19. inventario — docs/INVENTARIO_ESTRUTURA.md (documento)
20. externo — EXTERNO.md (documento)
21. desvios — DESVIOS.md (documento)
22. state — data/state.json (documento)
23. h1 — site/plots/h1.png (foto)
24. estrategias — site/plots/strategies.png (foto)
25. cobertura — site/plots/heatmap.png (foto)
26. sorteios — site/plots/draws.png (foto)

## Entrega completa

A ação Enviar documentos individuais usa ENTREGAS_INDIVIDUAIS no catálogo.
Cada PDF, HTML, JSON, TXT, Markdown e PNG é enviado em mensagem própria.
PDF/HTML/JSON/TXT/Markdown usam sendDocument; PNG usa sendPhoto.
Nenhum ZIP é criado, anexado ou enviado por este fluxo.

## Termux — executar no repositório

python3 orbit/telegram_termux.py . tree
python3 orbit/telegram_termux.py . build
python3 orbit/telegram_termux.py . send
python3 orbit/telegram_termux.py . all

O modo all gera, valida e envia. As credenciais são lidas de ~/.ptrio_tg.env
ou ~/.ptrio_segredos/telegram.json; também aceita TG_TOKEN e TG_CHAT no ambiente.
O token nunca deve ser escrito no comando, no código ou em documentos.

## Compatibilidade

Atalhos antigos continuam aceitos como aliases, mas não aparecem como opções duplicadas.
/pacote, /zip e /tudo encaminham para a entrega individual sem compactação.
/backup envia os documentos selecionados separadamente. /baixar CHAVE envia somente o arquivo correspondente.

## Regra de sincronização

Não editar esta árvore manualmente. Alterações de menu, ordem, nome ou caminho devem ser feitas
em orbit/catalogo_comandos.py e depois exportadas por orbit/exportar_catalogo_telegram.py.
