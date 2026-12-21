# Catálogo único do Telegram e Termux — PT-RIO ORBIT

Documento gerado automaticamente de orbit/catalogo_comandos.py. A mesma fonte alimenta o menu Telegram na nuvem, o poller local do Termux, os botões, a ajuda, os downloads e a entrega completa.

## Entrada pública

| Comando | Descrição |
|---|---|
| /orbit | Central PT-RIO ORBIT: operação, painel, auditoria e administração |

Alias de entrada: /menu, /start, /ajuda e /help abrem a mesma central.

## Árvore principal

/orbit

### PAINEL E DOCUMENTOS
- PT-RIO painel (HTML) — painel institucional oficial.
- Crítica técnica (HTML) — relatório complementar.
- Auditoria forense (HTML) — relatório complementar.
- Manual consolidado do sistema (PDF).
- Enviar documentos individuais — cada arquivo é enviado separadamente, sem ZIP.
- Verificar arquivos e hashes.
- Relatório estatístico (PDF).
- Gráfico H1 (PNG) — enviado como foto.
- Gráfico de estratégias (PNG) — enviado como foto.
- Mapa de cobertura (PNG) — enviado como foto.

### OPERAÇÃO E DADOS
- Status operacional.
- Resultados de hoje.
- Estado do sistema.
- Cobertura das fontes.
- Próxima atualização automática.
- Baixar arquivo.
- Definir proprietário.

### AUDITORIA E CONFIABILIDADE
- Diagnóstico integrado.
- Diagnóstico rápido.
- Auditoria das fontes.
- Árvore do sistema (MD) — inventário dos diretórios, módulos ativos e candidatos a obsolescência.
- Catálogo Telegram (MD) — árvore de comandos gerada a partir do catálogo único.
- Integridade SQLite.
- Testes de sintaxe.
- Saúde dos arquivos.
- Logs recentes.
- Histórico Git.
- Comparar alterações.
- Análise estatística.
- Versão e commit.

### GESTÃO E AUTOMAÇÃO
- Listar agenda.
- Agendar rotina.
- Cancelar rotina.
- Preparar PR de correção.
- Preparar PR de atualização.
- Deploy com confirmação explícita.

## Arquivos autorizados — mesma ordem do botão Arquivos

| Rótulo | Chave /baixar | Tipo | Caminho |
|---|---|---|---|
| Estado | estado | Documento | ESTADO.md |
| Leia-me | leiame | Documento | LEIAME.md |
| Changelog | changelog | Documento | CHANGELOG.md |
| Pendências | pendencias | Documento | PENDENCIAS.md |
| Protocolo | protocolo | Documento | PROTOCOLO.md |
| Passagem IA | passagem | Documento | PASSAGEM_IA.md |
| Dossiê do painel | dossie | Documento | DOSSIE_PAINEL.md |
| Arquitetura integrada | arquitetura | Documento | docs/ARQUITETURA_INTEGRADA.md |
| Catálogo Telegram | catalogo | Documento | docs/CATALOGO_TELEGRAM.md |
| Árvore do sistema | inventario | Documento | docs/INVENTARIO_ESTRUTURA.md |
| Externo | externo | Documento | EXTERNO.md |
| Desvios | desvios | Documento | DESVIOS.md |
| Relatório H1 | relatorio | Documento | RELATORIO_H1_N250.md |
| Painel HTML | painel | Documento HTML | site/index.html |
| Crítica HTML | critica | Documento HTML | site/critica.html |
| Forense HTML | forense | Documento HTML | site/forense.html |
| Forense JSON | forense_json | Documento JSON | site/forense.json |
| Resumo forense | resumo_forense | Documento TXT | site/forense_resumo.txt |
| PDF sistema | sistema | PDF | site/ptrio_sistema.pdf |
| Relatório PDF | relatorio_pdf | PDF | site/relatorio.pdf |
| Manifesto TXT | manifesto | Documento TXT | site/manifesto_artefatos.txt |
| Manifesto JSON | manifesto_json | Documento JSON | site/manifesto_artefatos.json |
| Estado JSON | state | Documento JSON | data/state.json |
| Gráfico H1 | h1 | Foto PNG | site/plots/h1.png |
| Gráfico estratégias | estrategias | Foto PNG | site/plots/strategies.png |
| Mapa de cobertura | cobertura | Foto PNG | site/plots/heatmap.png |
| Gráfico de sorteios | sorteios | Foto PNG | site/plots/draws.png |

## Execução local no Termux

No diretório do repositório:

- python3 orbit/telegram_termux.py . tree — exibe a árvore que será usada.
- python3 orbit/telegram_termux.py . build — gera e valida os arquivos localmente.
- python3 orbit/telegram_termux.py . send — valida e envia arquivos já gerados.
- python3 orbit/telegram_termux.py . all — gera, valida e envia tudo individualmente.

As credenciais são lidas de ~/.ptrio_tg.env ou ~/.ptrio_segredos/telegram.json; também são aceitos TG_TOKEN e TG_CHAT no ambiente. O token nunca deve ser digitado diretamente no comando nem incluído em documentos.

## Entrega completa

A ação Enviar documentos individuais usa ENTREGAS_INDIVIDUAIS no catálogo. Cada PDF, HTML, JSON, TXT, Markdown e PNG é enviado em mensagem própria. PDF/HTML/JSON/TXT/Markdown usam sendDocument; PNG usa sendPhoto. Nenhum ZIP é criado, anexado ou enviado por este fluxo.

## Compatibilidade

Atalhos antigos continuam aceitos como aliases, mas não aparecem como opções duplicadas. /pacote, /zip e /tudo encaminham para a entrega individual sem compactação. /backup envia documentos selecionados separadamente. /baixar CHAVE envia somente o arquivo correspondente.

## Regra de sincronização

Não editar esta árvore manualmente. Alterações de menu, ordem, nome ou caminho devem ser feitas em orbit/catalogo_comandos.py e depois exportadas por orbit/exportar_catalogo_telegram.py.
