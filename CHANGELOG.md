# CHANGELOG

## 0052 — ChatGPT (GPT-6) — 2026-12-21
- Integração dos filtros de calendário no painel institucional: estratégia/alvo, modo LIVE/BACKTEST, horário, dia da semana, semana do mês e dia do mês, com indicadores, cortes exploratórios e lista filtrada.
- A página independente calendario.html deixa de ser utilizada; a análise passa a ser renderizada dentro de index.html pelo painel institucional. As demais seções do painel permanecem.
- Teste de regressão adicionado para a presença dos controles e áreas de análise integradas. Validação de execução completa pendente.


## 0051 — ChatGPT (GPT-6) — 2026-12-21
- orbit/menu_telegram.py: incluido /sistema em COMANDOS para que o Telegram apresente o PDF de passagem de servico no menu.
- Evidencia de base: /sistema ja era tratado por orbit/poller_local.py e orbit/tg_comandos.py; orbit/pdf_sistema.py inclui PASSAGEM_IA.md, ESTADO.md, inventario e conteudo dos demais arquivos textuais versionados.
- Teste: verificacao estatica da insercao e commit remoto ccbc90399de1a21b325d515fe671f92af5f47b73. Nao testado: setMyCommands autenticado, exibicao no Telegram, geracao/envio real do PDF.
- Estado: codigo corrigido; validacao em producao pendente. Nenhuma pendencia fechada sem teste real.

# CHANGELOG

## 0050 — ChatGPT (GPT-6) — 2026-12-21
- Criados DIARIO_OPERACIONAL.md e PROTOCOLO_IA.md para memoria compartilhada, rastreabilidade e governanca de trabalho multi-IA.
- PENDENCIAS.md recebeu os itens 12–16: automacao do registro multi-IA, menu /sistema ausente em setMyCommands, validacao ponta a ponta do PDF /sistema, falhas mascaradas no workflow e acompanhamento dos horarios/coleta da run 50832866961.
- Auditoria Telegram: /sistema existe em orbit/poller_local.py e orbit/tg_comandos.py, mas nao consta na lista COMANDOS de orbit/menu_telegram.py. Envio real do PDF e atualizacao do menu ainda nao comprovados.
- Evidencia da run 50832866961: coleta 4 salvos/2 bloqueados/0 erros; 118 sorteios completos; ultimo 11:00; pagina de horarios listou 09/11/14/16/18/21; ping Healthchecks falhou. Nenhum desses fatos foi declarado resolvido.
- Testes: inspecao de codigo e log remoto; nao executados testes de codigo nem chamada autenticada ao Telegram nesta rodada.
- Limites: nenhuma alteracao em runtime/, data/ ou segredos. Nenhum deploy ou envio de PDF foi alegado.

# CHANGELOG

## 0035 - Claude (rodada 0035) - 2026-12-21
- runtime/ptrio_parsers.py: parse_ojogodobicho agora exige len(r)==len(head), evitando que linhas da tabela 'Resultados anteriores' (7 celulas) vazem para a tabela principal (5 celulas). Simulacao local em raw_id 70 confirma o bloqueio das linhas PTN 19/12 em 20/12 18:00.
- orbit/tg_comandos.py: cmd_hoje substituido por SELECT DISTINCT (dedup na nuvem).
- Diagnostico: BANCA='PT-RIO' e intencional; duplicacao vem de varios raw_ids do mesmo HTML; PTN 19/12 gravado como 20/12 18:00 vinha do HTML unico /deu_no_poste.htm salvo em 19/12 e 20/12.

## 0034 - Claude (rodada 0034) - 2026-12-21
- Inspecao de runtime/ (somente leitura): parse_ojogodobicho, INSERT/quarantine em ptrio_data.py, SITES em ptrio_coletor.py.
- Diagnostico 0033 localizou origem dos problemas: parser/ingestor em runtime/, v_clean_results sem dedup, banca gravada como PT-RIO, PTN 19/12 gravado como 20/12 18:00.
- orbit/tg_comandos.py: tentativa de patch do cmd_hoje para deduplicar SQL na nuvem (se padrao casar).
- Saida de inspecao salva em ~/0034_inspect.txt para embasar correcao segura em runtime/ na proxima rodada.

## 0033 - Claude (rodada 0033) - 2026-12-21
- Diagnostico 0032: v_clean_results sem dedup; banca sempre 'PT-RIO'; 2026-12-19 com 395 linhas (15-18 copias de cada resultado); 2026-12-20 com 5 linhas vindas do PTN 19/12 da secao 'Resultados anteriores' do ojogodobicho (data/hora erradas). OJOGODOBICHO reingerido a cada run com o mesmo HTML (sha256 88654bc...); RESULTADO_FACIL pulado por robots.
- agent.py e tg_comandos.py: /hoje agora usa SELECT DISTINCT e agrupa por posicao para nao repetir duplicatas.
- Busca repo-wide por coletor/parser/ingestor (proximo passo: corrigir mapeamento de banca, data e dedup na origem).

## 0031 - Claude (rodada 0031) - 2026-12-21
- Corrige patch de agent.py que nao tinha entrado na 0030: saude() separa local/NUVEM/OPCIONAL e hoje() inclui banca.
- Diagnostico data.db: 2026-12-20 contem apenas 5 linhas as 18:00 (PTN de 19/12 gravado com data errada). 2026-12-19 tem 395 linhas. Coletor/parser precisa corrigir atribuicao de data.
- Poller local reiniciado com o agent.py novo; /saude e /hoje atualizados.

## 0030 - Claude (rodada 0030) - 2026-12-21
- Poller local validado: /versao /menu /status /hoje /saude /diagnostico /analisar respondem instantaneamente.
- orbit/agent.py: saude() separa arquivos locais de artefatos da nuvem (site/ = NUVEM; data/agenda.json = OPCIONAL). hoje() mostra ultimo dia disponivel no banco quando nao ha registros para a data atual.
- Diagnostico de data no data/store/data.db adicionado ao script 0030 (PTN 19/12 aparecendo em 20/12).

## 0029 - Claude (rodada 0029) - 2026-12-21
- Corrige insercao de env da 0028: o orbit.yml ja tinha env: no nivel do job (indentacao 4), entao a busca por ^env: no nivel raiz falhou e a insercao no step quebrou o YAML (inseriu antes do \n).
- Agora localiza o env: de menor indentacao (job), insere TG_CMD e GH_TOKEN com indentacao correta e valida YAML antes de commitar.
- Dispatch com tg_cmd=/versao para confirmar execucao real na nuvem.

## 0027 - Claude (rodada 0027) - 2026-12-21
- Corrige erro de dispatch da 0026: 'permissions is already defined'. O orbit.yml tinha dois blocos permissions no nivel raiz (o script 0026 inseriu outro antes de on: porque a condicao so checava 'pull-requests: write').
- Deduplicacao automatica de permissions, tg_cmd e TG_CMD. permissions unico com contents: write + pull-requests: write.
- YAML validado com yaml.safe_load antes do commit.
- Reenvia dispatch com tg_cmd=/versao para validar na nuvem.

## 0026 - Claude (rodada 0026) - 2026-12-21
- Corrige IndentationError da rodada 0025: bloco tg_cmd/tg_mode/dedupe agora e inserido no nivel raiz ANTES do try: que antecede res = api_call("getUpdates").
- Corrige substituicao do branch /start /ajuda /help (tupla original tinha /menu).
- Reaplica: orbit/agent.py, orbit/poller_local.py, menu_telegram 28 comandos, orbit.yml (input tg_cmd, permissions, env, git add agenda/deploy), launchers no HOME.
- Testado: ast.parse + yaml.safe_load + dispatch com tg_cmd=/versao.

## 0024 - Claude (rodada 0024) - 2026-12-21
- Corrige script de patch da rodada 0023 (re.sub com \U causava PatternError; trap ERR agora sai com exit 1).
- orbit/tg_comandos.py: MAIN_MENU ampliado; funcoes cmd_versao, cmd_logs, cmd_historico, cmd_saude, cmd_integridade, cmd_diagnostico, cmd_auditoria, cmd_testes, cmd_backup, cmd_comparar; acoes extras em _do_action; novos elif no dispatch de comandos.
- orbit/menu_telegram.py (NOVO): setMyCommands com 21 comandos.
- Testado: ast.parse. NAO testado: execucao real na nuvem (proximo dispatch).

## 0022 - Claude (rodada 0022) - 2026-12-20
- orbit/relatorio.py: corrigido para API moderna do fpdf2 (new_x/new_y), larguras de tabela escaladas para pdf.epw e traceback completo em erro.
- orbit/tg_comandos.py: mensagens que nao comecam com / sao ignoradas (cmd vazio); cmd normalizado (remove @bot, minusculas); fallback 'Comando desconhecido' so responde quando cmd nao e vazio.
- Diagnostico adicionado no script para revisar getUpdates/offset e branches /ajuda /menu.

## 0021 - Claude (rodada 0021) - 2026-12-20
- orbit/plots.py (NOVO): gera PNGs via matplotlib (Agg) - H1 (2 eixos), estrategias (barh com acaso e marcador ★ para p ajustado<0.05), heatmap (hora x dia), sorteios por dia. Dark theme. Degrada silenciosamente se matplotlib faltar.
- orbit/relatorio.py (NOVO): gera site/relatorio.pdf (fpdf2) com capa, KPIs, grafico H1 embedado, tabela de estrategias, fontes, alertas e perguntas. ASCII-safe.
- orbit/tg_comandos.py: send_photo (multipart sendPhoto), MAIN_MENU (9 botoes inline), _do_action (despacha act:h1/strat/pdf/pacote/fontes/...), _pack_all (ZIP com estado + PDF + HTML + PNGs). Comandos novos: /menu (menu interativo), /grafico (/h1), /estrategias, /heatmap, /pacote (/zip, /tudo), /relatorio. /pdf agora envia PDF real se existir. handle_callback trata dl: e act:.
- orbit.yml: steps 'Instalar dependencias de graficos' (pip install matplotlib fpdf2) e 'Gerar graficos PNG + PDF' antes de 'Comandos do Telegram'. continue-on-error.
- Testado: ast.parse; yaml.safe_load. NAO testado: execucao real dos plots/PDF na nuvem (proximo dispatch confirma).
- Nao toquei em runtime/ nem data/.

## 0020 - Claude (rodada 0020) - 2026-12-20
- orbit/dashboard.py: NOVO painel visual completo. Gera site/index.html com:
  * 5 KPI cards no topo (amostra H1 com barra de progresso, acertos, sorteios completos, divergencias+quarentena, palpites pendentes).
  * Grafico de 2 eixos para H1: taxa acumulada (eixo esq) + -log10(p) (eixo dir). Linhas de referencia: acaso (0.12), meta (n=250) e significancia (p=0.05).
  * Tabela de estrategias com barra visual inline, p-valor ajustado por Bonferroni e tag de leitura (amostra pequena / acima do acaso / indistinguivel).
  * Grafico de barras de sorteios por dia (ultimos 30 dias).
  * Heatmap hora x dia (ultimos 14 dias) mostrando posicoes coletadas (1-5).
  * Tabela de fontes com coluna 'sozinha' (sorteios sem conferencia cruzada).
  * Alertas automaticos e perguntas para revisor.
  * Layout responsivo, dark mode por prefers-color-scheme, sem CDN (SVG inline).
- orbit.yml: step 'Gerar HTML' chama dashboard.py depois de painel2.py. site/index.html = novo dashboard; site/txt_*.txt do painel2 preservados.
- Testado: ast.parse + execucao local. NAO testado: render na nuvem (proximo dispatch valida).
- Nao toquei em runtime/ nem data/.

## 0019 - Claude (rodada 0019) - 2026-12-20
- orbit.yml: step 'Gerar HTML (painel + critica)' antes de 'Comandos do Telegram'. Gera site/index.html (painel2) e site/critica.html (revisao) para /painel e /critica funcionarem na nuvem. continue-on-error: true.
  Diagnostico inline: imprime PRAGMA table_info(rejected_rows) e amostra de linhas rejeitadas com reason contendo 'grupo' (para investigar bug do parser OJOGO).
- orbit/tg_comandos.py: send_document agora loga a excecao (antes: except silencioso retornando False). Proximo dispatch mostra no log por que /baixar falhou (se falhar).
- PENDENCIAS: registrado que 53/113 sorteios completos dependem de uma fonte so (JB_PREMIADO=38, PIXNOBICHO=6, RESULTADO_FACIL=6, OJOGODOBICHO=3); decisao humana pendente.
- PENDENCIAS: registrado bug OJOGODOBICHO 'grupo inconsistente (informado 0, derivado 25)' x30; investigar com a amostra do log do proximo dispatch.
- H1 nao foi tocada (n=25, ainda longe de 250).
- Nao toquei em runtime/ nem data/.

## 0018 - Claude (rodada 0018) - 2026-12-20
- orbit/tg_comandos.py: download via Telegram (sendDocument) + botoes inline no /status.
  Comandos novos: /baixar [nome] (alias /download), /estado, /painel, /critica, /arquivo <nome>, /fontes (auditoria texto), /ajuda. /pdf explica que PDF so no Termux.
  Botoes no /status: Baixar ESTADO.md (dl:estado), Painel HTML (dl:painel), Critica (dl:critica), PENDENCIAS (dl:pendencias). callback_query tratado no loop (answer + handle_callback).
  Whitelist ALLOWED_FILES evita path traversal. sendDocument multipart com Content-Type application/octet-stream, legenda com data/hora.
- Testado: ast.parse + sanity estatico. NAO testado: chamada real ao Telegram (proximo dispatch confirma com um /baixar da sua parte).
- Observacao: quando 0016b (menu_telegram.py) for aplicada, esses comandos devem ser portados para la (ou 0016b pode ser descartado em favor de ampliar tg_comandos).
- Nao toquei em runtime/ nem data/.

## 0016a - Claude (rodada 0016a) - 2026-12-20
- orbit/revisao.py: auditoria das fontes (fontes, alias, unica, divergencias, quarentena, rejeicoes) + painel de critica HTML (criticas automaticas, H1, estrategias com p ajustado, perguntas humanas). Leitura somente; try/except em tabelas opcionais (quarantine, rejected_rows).
- orbit.yml: step 'Menu do Telegram (botoes e perguntas)' antes de 'Salvar estado', guardado por [ -f orbit/menu_telegram.py ] (no-op enquanto o arquivo nao existir). continue-on-error: true. 'Comandos do Telegram' (tg_comandos.py) mantido ate 0016b.
- Testado: ast.parse + auditoria + critica local; yaml.safe_load.
- Proximo (0016b): menu_telegram.py + remover Comandos do Telegram.

## 0017 - Claude (rodada 0017) - 2026-12-20
- Fix R4-1 (alias): OJOGO PTN = 19:00 (era 18:00); parse_ojogodobicho usa caption date ('Sabado, 19 de Dezembro de 2026') em vez do title ('Hoje DD/MM') — em coleta noturna o title diz hoje mas a tabela mostra ontem.
- data/store/data.db: obs OJOGO 20/12 18:00 removidas; re-parse popula em 19/12 19:00 e 20/12 19:00 (quando o dia 20 tiver resultado proprio).
- Excecao ao PROTOCOLO: data/ editado localmente (uma vez so, registrado em DESVIOS.md).
- SHA256SUMS: ptrio_parsers.py atualizado.
- Testado: ast.parse + re-parse + verificacao de alias.
- LIMITACAO CONHECIDA: se a coleta rodar antes das 19:00 BRT (PTN do dia ainda nao saiu), PTN vai mostrar o valor de ontem sob a data de hoje. Corrige-se em 0018 se aparecer.

## 0015 - Claude (rodada 0015) - 2026-12-20
- Item 5 [PARCIAL, 5/6 slots]: fonte OJOGODOBICHO adicionada (ojogodobicho.com/deu_no_poste.htm). parser parse_ojogodobicho extrai PPT/PTM/PT/PTV/PTN -> 09:00/11:00/14:00/16:00/18:00 (FED=Loteria Federal ignorada; Coruja=21:00 fica em outra tabela, a localizar na 0016).
- runtime/ptrio_parsers.py v2, runtime/ptrio_coletor.py v2, runtime/ptrio_ciclo.py v2 + SHA256SUMS (3 linhas) + DESVIOS.md registrado.
- Coleta: 3 requests extras por execucao (1 por dia do range); dedupe por SHA-256 no store.
- Testado: ast.parse nos 3; parser sobre ~/ojogo_sample.html (19/12/2026) + validate_row.
- NAO testado: execucao no GitHub (dispatch no fim da rodada); 21:00.

## 0014-validacao - Claude (fechamento) - 2026-12-20
- Item 8 [VALIDADO em producao]: run 50581676752 (workflow_dispatch backup=true, modo=diagnostico, 04:37 UTC) fechou os 4 steps: backup semanal + testar_restore (lab.db e data.db integrity=ok), backup_raw.sh (89 arquivos compactados em 2.2M, restauracao byte-a-byte OK), upload de 2 artifacts (ptrio-backup-semanal 2.4MB, ptrio-raw-semanal 2.2MB, retencao 30 dias ate 2027-01-19). Step 9 (Salvar estado) skipped porque modo=diagnostico; state.json intacto (tg_offset=906930548). Nao houve commit do bot (diagnostico nao commita data/).
- Item 8 pode ser forcado a qualquer momento sem depender do cron: gh workflow run orbit.yml -f modo=diagnostico -f backup=true --ref main.

## 0014 - Claude (rodada 0014) - 2026-12-20
- Diagnostico: cron do GitHub parou de disparar. Ultimo schedule OK foi 50557835897 em 00:10:57Z (20/12). Desde entao 10 crons foram perdidos (00:30/00:50/01:10/01:30/01:50/02:30/03:10/03:30/03:50/04:10 UTC), ~90% de perda. O workflow esta valido (dispatch 50572746743 rodou 0005-0009 com sucesso; tg_offset=906930548 em state.json). Confirma a pendencia 1 (gatilho externo) como prioridade.
- Fix: orbit.yml ganha input backup (string true/false). As 4 etapas de backup semanal (tar+testar_restore, upload artifact, backup_raw.sh, upload brutos) agora rodam em schedule='0 5 * * 0' OU workflow_dispatch com backup=true. Permite testar item 8 sem depender do cron. Uso: gh workflow run orbit.yml -f modo=diagnostico -f backup=true (backup so, sem tocar dados) ou -f modo=auto -f backup=true (rotina + backup).
- Testado: yaml.safe_load + introspeccao dos inputs do workflow_dispatch.
- NAO testado: execucao real do dispatch (proximo passo).

## 0013 - Claude (rodada 0013) - 2026-12-20
- Item 5 [PARCIAL]: 0012 revelou que a homepage de jogodobicho.com.br aponta para www.ojogodobicho.com (dominio real das paginas de resultado). 0013 adiciona orbit/probe_ojogo.py (sonda direta: robots.txt + 5 paginas candidatas + primeiros 1200 chars do <body>) e o passo 'Sonda ojogodobicho.com' no diagnostico-inicial.yml. Nao modifica runtime/ nem data/.
- Falta para fechar item 5: anexar runtime/ptrio_parsers.py (interface PARSERS) e o resultado desta sonda para escrever o parser + adicionar a fonte ao ptrio_coletor.py / ptrio_ciclo.py / SHA256SUMS / DESVIOS.md.

## 0012 - Claude (rodada 0012) - 2026-12-20
- Item 7 [VALIDADO em producao]: run 50573543798 (diagnostico, 03:03 UTC) confirmou o as-of_audit: n=28, hits=2, p=0.8656, backfill=0, sem_data=0. Nenhuma predicao LIVE (gap_v1 G1 k=3) da H1 foi criada depois do sorteio (margem +20min apos o slot). Livro-razao limpo; H1 em andamento.
- Item 5 [PARCIAL]: probe_sources rodou na nuvem; JOGODOBICHO-RJ e a unica candidata viavel (robots_ok=true, 200, is_html=true, 3000 bytes). PIXNOBICHO (controle ok) e RESULTADO_FACIL (controle bloqueado) confirmam a metodologia. JBPREMIADO/LOOKGOTEO inalcancaveis (URLError); DEUNOPOSTE retorna 200 mas 480 bytes = captcha; RESULTADO_FACIL 403. probe_sources.py estendido com probe_jogodobicho_results (busca links de resultado na homepage e sonda cada um).
- Falta para fechar item 5: anexar runtime/ptrio_parsers.py (interface PARSERS usada por ptrio_ciclo).
- Testado: ast.parse em probe_sources.py; numeros do item 7 vem do log da nuvem.
- Nao toquei runtime/ nem data/.

## 0011 - Claude (rodada 0011) - 2026-12-19
- Item 7 (as-of audit): orbit/asof_audit.py — le data/lab/lab.db em modo ro; detecta preds LIVE (gap_v1 G1 k=3) com created_at > draw_date+draw_slot+20min (backfill); reconstroi H1 com e sem backfill; binomial exato unilateral (p0=0.12); saida texto e --json. Detalhe: created_at e epoch (ptrio_painel usa time.localtime); draw_slot em America/Sao_Paulo; margem +20min porque o sorteio real costuma ser :20.
- Item 5 (parcial): orbit/probe_sources.py — HEAD/GET em 6 candidatas (pixnobicho + resultado facil como controles; jbpremiado, deunoposte, lookgoteo, jogodobicho-rj como candidatas). Checa robots.txt, content-type, tamanho, is_html. Rodado via diagnostico-inicial.yml (nuvem) para saber o que o GitHub alcanca; nao grava nada. Item 5 completo depende de ptrio_parsers.py (nao tenho) para adicionar parser da fonte vencedora.
- diagnostico-inicial.yml: agora faz checkout do repo (nao fazia antes) e inclui os dois passos acima. Continua sem write permissions — so leitura + HTTP de sondagem.
- Testado: ast.parse nos dois scripts; yaml.safe_load no diagnostico-inicial.yml; asof_audit executado localmente sobre data/lab/lab.db (leitura). NAO testado: execucao no GitHub, probe_sources sobre a rede do GitHub.
- Nao toquei runtime/ nem data/. Itens 3 e 4 seguem validados em producao (run 50572746743).

## 0010 - Claude (rodada 0010) - 2026-12-19
- Diagnostico: 3 push failures entre 00:17-00:36 UTC (19/12) = GitHub reportando workflow invalido. PyYAML instalado no Termux mostrou: .github/workflows/pr-check.yml tinha YAML quebrado desde 0006 (linha 50: dentro do bloco run, o heredoc python3 -B -c ' ... ' com linhas em coluna 0 fecha o bloco escalar do run e o YAML acusa ScannerError). Isso bloqueou o schedule do orbit.yml: ultima execucao agendada bem-sucedida foi 50557835897 (00:10 UTC, ainda em 0004). 0005, 0006, 0007-0008 e 0009 nunca rodaram em producao; data/state.json continua sem tg_offset.
- Fix 1: orbit/ci_check.py (novo, em orbit/ — nao entra em runtime/SHA256SUMS): bash -n em todo .sh, ast.parse em orbit/*.py e runtime/*.py, yaml.safe_load em .github/workflows/*.yml (best-effort, instala PyYAML se ausente), tabs em workflows, e SHA256SUMS de runtime/. Sai 1 em qualquer falha.
- Fix 2: .github/workflows/pr-check.yml reescrito — o passo de sintaxe agora so chama 'python3 orbit/ci_check.py .' sem heredoc inline. Mantem concurrency/permissions/submodules:false/diff-filter=ACMRD. orbit.yml e diagnostico-inicial.yml nao foram tocados (passaram no PyYAML).
- Testado: python3 orbit/ci_check.py . localmente apos a gravacao; PyYAML 6.0.5 no Termux. NAO testado: dispatch (feito em seguida) e schedule (proximo ciclo).
- Nao toquei runtime/ nem data/. Depois deste fix: dispatch de orbit.yml para validar 0005-0009.

## 0009 - Claude (rodada 0009) - 2026-12-19
- orbit/orbit.sh: registra falha de SHA256SUMS em data/runs.jsonl antes do exit 3 (antes, exit 3 saia sem runlog e a falha de codigo adulterado/inconsistente ficava invisivel no historico).
- orbit/painel_melhoria.py v2.1: usa chance() de runtime/ptrio_lab_core para TODAS as combinacoes. Agora a coluna Acaso preenche G5 k=3 = 47,2% (1-(1-3/25)^5) e qualquer outra combinacao que apareca no banco; fallback ACASO_DOC mantido se ptrio_lab_core nao importar.
- orbit/tg_comandos.py v2.1: warmup em laco (a Bot API devolve no max 100 updates por getUpdates; a v2 descartava so os 100 primeiros e deixava o resto para o ciclo seguinte). Teto de 10 lotes.
- orbit/h1_relatorio.py: alerta de n=250 chama orbit/tg.py msg (era runtime/ptrio_telegram.py enviar, arquivo inexistente — o aviso nunca saia). Corrigido caminho e subcomando.
- Testado: ast.parse em orbit/*.py e runtime/*.py, bash -n em orbit/*.sh, sha256sum -c runtime/SHA256SUMS (nao alterado), grep de marcadores. NAO testado: getUpdates real, execucao no GitHub, cron.
- Nao toquei em runtime/ nem em data/. orbit/orbit.sh nao chama tg_comandos.py — o unico caminho continua sendo o passo 'Comandos do Telegram' do orbit.yml (0007-0008).

## 0007-0008 - Claude (rodada unica) - 2026-12-19
- Item 4 (painel): orbit/painel_melhoria.py v2 — secao 'Palpites de Hoje - Todas as Estrategias' (LIVE, 5 estrategias x G1/G5, deduplicado por (slot, estrategia, alvo), ordenado por slot); tabela de evidencia ganha colunas 'Acaso' e 'vs Acaso' (12,0% para G1 k=3; '—' para as demais).
- Item 3 (Telegram): orbit/tg_comandos.py v2 — offset em data/state.json (chave tg_offset, preservando painel_msg/painel_dia/pred_id/out_rowid); le TG_TOKEN/TG_CHAT do ambiente; responde so a chats da lista; warmup na 1a execucao descarta updates antigos sem responder (evita o replay da 0002). Passo novo no orbit.yml: 'Comandos do Telegram' rodando depois de Rotina e antes de Salvar estado (always(), continue-on-error).
- Correcao de cron: '10,40 3 * * *' -> '10,30,50 3 * * *' (BRT 00:10, 00:30, 00:50; '10 4' = 01:10).
- runtime/SHA256SUMS NAO foi alterado (os scripts editados ficam em orbit/, nao em runtime/).
- Testado: ast.parse em orbit/*.py e runtime/*.py, sha256sum -c runtime/SHA256SUMS, YAML parse de orbit.yml, grep de marcadores (palpites-hoje-todos, tg_offset, 10,30,50 3, Comandos do Telegram). NAO testado: execucao real no GitHub, getUpdates real, cron disparando 00:10/00:30/00:50.
- Nao toquei em data/ nem em orbit/orbit.sh. Chamada a tg_comandos vem do orbit.yml.

## 0006 - Claude (rodada 0006) - 2026-12-19
- Endurecimento de CI (anomalias apontadas na verificacao dos workflows):
  - pr-check.yml: concurrency (cancela execucoes antigas), submodules:false explicito, persist-credentials:false, diff-filter=ACMRD em data/, recusa alteracao de .gitmodules, bash -n em todos os .sh do repo, ast.parse em orbit/*.py e runtime/*.py (sem __pycache__), validacao YAML dos workflows (PyYAML; instala se faltar), tab check, SHA256SUMS.
  - orbit.yml: set -euo pipefail nos run; checkout submodules:false; retention-days 30 nos artifacts; PRAGMA integrity_check em todo *.db sob data/ antes de commitar (nao commita banco corrompido); mantem always() para salvar coleta parcial; pings healthchecks com success()/failure().
  - diagnostico-inicial.yml: set -euo pipefail, timeout-minutes 3, permissions contents: read.
- Correcoes a analise recebida: 0 5 * * 0 e domingo 02:00 em Sao Paulo (nao sabado); py_compile com glob vazio falha e gera __pycache__ (trocado por ast.parse); cobrir runtime/*.py, nao so ptrio_*.py; capturar git diff antes do grep.
- Testado: bash -n, ast.parse, YAML parse (quando PyYAML disponivel), grep de tabs e de marcadores; NAO testado no GitHub real (PR e execucao agendada).
- Nao toquei runtime/ nem data/. Nenhuma pendencia da lista fechada.

## 0005 - Claude (rodada 0005) - 2026-12-19
- Item 1: EXTERNO.md com o passo a passo do gatilho externo (PAT fine-grained + cron-job.org; alternativa no celular); orbit/trigger_remoto.sh para disparo manual/agendado.
- Item 2: orbit.yml pinga healthchecks.io no fim da execucao auto (sucesso: HEALTHCHECKS_PING_URL; falha: .../fail). Silencioso se o segredo nao existir. Vigia externo de verdade (ve a ausencia).
- Item 8: orbit/backup_raw.sh compacta data/raw_in e data/store/raw em tar.gz SEM apagar originais, restaura em diretorio temporario e compara byte a byte (cmp); passo dominical no orbit.yml e artifact ptrio-raw-semanal. git gc nao se aplica ao runner efemero.
- Testado: bash -n em orbit.sh, backup_raw.sh e trigger_remoto.sh; ast.parse em runtime/*.py; YAML validado (PyYAML, se presente) e checagem de tabs; backup_raw.sh executado localmente sobre data/ quando tar/cmp disponiveis (saida no log da rodada).
- NAO testado: execucao real no GitHub, cron-job.org, healthchecks.io, upload de artifact.
- Nao mexi em runtime/ nem data/. Itens 3, 4, 5, 6 e 7 seguem abertos (precisam de arquivos ou decisao do titular).

## 0004 - Claude (rodada 0004) - 2026-12-19
- LEIAME.md atualizado para a agenda real da 0003: a cada 20 min das 07:10 as 22:50, mais 23:30 e 00:10-01:10 (horario de Sao Paulo); menciona ORBIT_ATIVO.
- Testado: conferencia visual do diff; SHA-256 impresso para comparacao; bash -n em orbit/orbit.sh e ast.parse em runtime/*.py (sem alteracao nesta rodada).
- NAO testado: nada em producao (mudanca apenas de documentacao).
- Nao mexi em runtime/ nem data/. Nenhuma pendencia fechada; PENDENCIAS.md so ganhou nota de revisao.

## 0003 - Claude (titular) - 2026-12-19
- Agenda a cada 20 min (07h10-22h50), mais 23h30 e 00h10-01h10: o GitHub entrega so parte dos disparos (nas ultimas ~8 h chegaram 3 de ~8).
- Palpites gerados na hora (ate 60 min antes do sorteio; variavel PTRIO_JANELA_MIN, 1440 volta ao modo de vespera). Os anteriores eram de vespera.
- Telegram: um aviso por execucao com novidade (palpites com horario de geracao e resultados conferidos); painel como UMA mensagem editada; aviso de lacuna da agenda (>100 min) e de cota; convite de destinatarios (modo convite; TELEGRAM_CHAT_ID aceita varios IDs).
- Correcoes da 0002: desativados tg_comandos.py (repetia respostas), vigia.py (nunca via atraso) e compactar_raw.py (nao agia e apagaria originais); h1_relatorio.py usa o relatorio como marca; diagnostico aceita 1 fonte.
- data/state.json e data/runs.jsonl; PASSAGEM.md.
- Testado: simulacao completa (sites e Telegram falsos). NAO testado: GitHub real, novas agendas, edicao real de mensagem no Telegram.

## 0002 - Assistente - 2026-12-18
- Implementadas todas as 8 pendencias: pr-check.yml, vigia.py, painel_melhoria.py, tg_comandos.py, backup semanal + testar_restore.py, horarios_20.py, compactar_raw.py e h1_relatorio.py.
- Testado localmente: bash -n, ast.parse e sha256sum -c em runtime/SHA256SUMS.
- Nao testado ao vivo no GitHub Actions ate o proximo ciclo agendado/manual.

## 0001 - Claude (conta 1) - 2026-12-16
- Nuvem 24/7 (GitHub Actions): orbit/orbit.sh, orbit.yml, tg_arquivo.py; painel e resumos no Telegram.
- Controle no celular: ptrio_nuvem.sh iniciar | ativar | voltar | status | estado (celular fica somente leitura quando a nuvem esta ativa).
- ESTADO.md gerado a cada rotina; PROTOCOLO.md, PENDENCIAS.md e este CHANGELOG para o revezamento.
- Testado: simulacao de ponta a ponta (celular, repositorio e GitHub simulados). NAO testado no GitHub real.

## 0036 - Claude - 2026-12-21
- data.db: anuladas as linhas OJOGODOBICHO de 19/12 gravadas como 20/12 (tabela anuladas, nada apagado); v_clean_results ignora divergencia com linha anulada.
- Palpites ja pontuados contra sorteio falso permanecem no livro-razao (append-only): registrar como desvio.

## 0037 - Claude - 2026-12-21
- OJOGODOBICHO religado: data lida do caption de cada tabela; testado na pagina real 88654bc4. 0035 havia travado a nuvem (SHA256SUMS).

## 0038 - Claude - 2026-12-21
- orbit/sentinela.py (alerta de resultado repetido) no orbit.sh; orbit/teste_parser.py; hook pre-push no Termux.

## 0039 - Claude - 2026-12-21
- dashboard: acaso G5 corrigido de 40% para 47,2%. calendario.py evita palpite em sorteio inexistente (quarta 18:00 e grade de Natal). acertos.py.

## 0040 - Claude - 2026-12-21
- orbit/documento.py: documento atual (estado, curvas, acertos, pendencias, codigo), enviado no run manual.

## 0041 - Claude - 2026-12-21
- orbit/painel_inst.py: painel institucional (com fallback para o antigo); comando painel no Termux.

## 0042 - Claude - 2026-12-21
- painel: cobertura por hora corrigida. orbit/pdf_sistema.py e comando 'sistema' no Termux.

## 0044 - Claude - 2026-12-21
- poller_local: /sistema e botao Sistema PDF; token fora do log do curl.

## 0045 - Claude - 2026-12-21
- pdf_sistema.py: passagem de servico completa (todos os arquivos versionados, dados, esquema, historico); PASSAGEM_IA.md.

## 0046 - Claude - 2026-12-21
- orbit.sh envia o painel novo (antes: o antigo). Painel: secoes recolhiveis e pendencias antigas separadas. PDF sem perder simbolos; /sistema tambem na nuvem. Removidos: documento.py, painel_melhoria.py, compactar_raw.py, vigia.py, horarios_20.py, tg_arquivo.py, PASSAGEM.md, 'arq orbit'. PENDENCIAS.md enxuto.

## 0047 - Claude - 2026-12-21
- painel: PDF/impressao com cabecalho legivel, secoes abertas e tabela sem corte; rotulo da meta do grafico H1.
- 2026-12-21: pendencias: corrige numeracao (commit anterior so tocou 4,5); novos itens 9 (duplicacao) e 10 (ESTADO.md H1 2 vs 3).
- 2026-12-21: limpeza: remove orbit/painel2.py e runtime/ptrio_painel.py (obsoletos pos-0046); SHA256SUMS atualizado; workflow linha 97 ainda referencia painel2 (permissao 'workflow').

## 0049 - ChatGPT - 2026-12-21
- orbit/painel_inst.py: novo comparador estatistico de grupos 01-25, com grupo fixo selecionavel (08 Camelo por padrao; 24 Veado disponivel), comparacao contra todos inclusive autocontrole, ranking decrescente de frequencia, coocorrencia, taxas condicionais, saldo em pontos percentuais e coeficiente phi.
- Comparador usa presenca/ausencia por sorteio completo; deduplica observacoes identicas de fontes diferentes e exclui sorteios com posicao conflitante ou incompleta. Nao altera data/ nem runtime/.
- Painel de palpites sem resultado agora classifica cada slot com orbit/calendario.py: bloqueado, resultado parcial, resultado completo sem outcome, ou slot permitido sem resultado observado. Nao realoca nem pontua palpites automaticamente.
- Pendente: executar CI/validacao do PR e conferir o HTML gerado com os bancos reais. Itens de resolucao de outcomes/horarios permanecem sem alteracao nos bancos.


## 0049 — GPT-6 — 2026-12-21
- orbit/painel_inst.py: mapa de propagacao agora acompanha exatamente dois grupos; removidos seletor, grafico e transicao do terceiro grupo. Mantidos quatro perfis, ranking geral e comparacao pareada.
- runtime/ptrio_horarios.py: aos sabados, o rotulo nominal 18:00 do PTN e normalizado para slot operacional 19:00.
- runtime/ptrio_parsers.py: PTN do OJOGODOBICHO passa a 19:00 aos sabados e permanece 18:00 nos demais dias.
- runtime/SHA256SUMS: recalculados os hashes dos dois arquivos de runtime alterados.
- orbit/teste_pares_horarios.py: testes de regressao para comparacao em pares, parser PTN sabado/domingo e extracao do horario PixNoBicho.
- orbit/ci_check.py: inclui a execucao dos testes de regressao no CI.
- PENDENCIAS.md: separa correcoes comprovadas de riscos ainda abertos; historico preservado.
- Nao alterados: data/, bancos, previsoes, outcomes, coorte H1, workflows, segredos ou dados historicos.
- Validacao local do CI ainda depende da execucao do workflow; nao declarar entrega Telegram, healthchecks ou gatilho externo como resolvidos.

- Complemento 0049: revisao.py/dashboard.py distinguem divergencias ativas de pares historicos totalmente isolados em quarentena; quarentena permanece contabilizada, sem falso alerta de erro ativo. Teste de regressao cobre ambos os estados.


## 2026-12-21 — Integração operacional v1
- Painel web passa a falhar de forma explícita quando `painel_inst` falha; removido fallback silencioso para renderer legado.
- HTML oficial identifica renderer e commit de origem.
- Manifesto passa a rastrear motores, adaptadores, workflows, bancos, documentação e testes; validação reprova quando commit ou dependências mudam.
- PDF de sistema incorpora conteúdo legível do painel, crítica e auditoria forense.
- Entrega documental do Telegram reduzida a pacote ZIP, PDF consolidado e painel HTML; poller local confirma recebimento e executa a geração em worker.
- Adicionado diagnóstico somente leitura `/integracao` aos caminhos local e nuvem e contrato de arquitetura/colaboração entre IAs.
- Dados históricos não foram alterados e nenhum arquivo foi removido. CI e validação operacional ainda são critérios de aceite.

- Complemento: comandos, descrições, ajuda e botões Telegram passam a usar `orbit/catalogo_comandos.py`; foi incluído mapa estático de dependências que lista candidatos para investigação sem excluir arquivos.


### Complemento do estudo do painel — 0049
- `orbit/painel_estudo.py`: selos separados de resultados e previsões LIVE, projeção descritiva da H1, cobertura, estabilidade e sobreposição Jaccard.
- `orbit/test_painel_estudo.py`: testes com SQLite temporário; CI executa a suíte dedicada.
- Integrado ao renderer institucional depois do pacote 0048. Nenhuma alteração em `data/`, `runtime/`, outcomes, cron, credenciais ou envio Telegram.
- Os números do dossiê reconstruído a partir do PDF são referência histórica, não validação independente dos bancos atuais. O painel recalcula métricas com os bancos disponíveis em cada execução.


## 0049 — padronização visual e pacote documental
- Criado `orbit/painel_tema.py` para compartilhar a identidade visual entre overview, crítica e auditoria forense.
- Os três HTMLs passam a compartilhar largura, cabeçalho, paleta, cartões, tabelas e ajustes móveis; conteúdo e função de cada relatório permanecem distintos.
- `DOSSIE_PAINEL.md` e `orbit/painel_tema.py` adicionados às fontes rastreadas pelo manifesto; o dossiê passa a integrar o ZIP.
- Teste de integração cobre os três renderers e a inclusão do dossiê.

## 0045 - Claude - 2026-12-21
- orbit/calendario_filtros.py: pagina de filtros por horario, dia da semana e semana do mes, com ajuste de multiplicidade.


## 0050 — ChatGPT (GPT-6) — 2026-12-22
- Retirada da integração Telegram: removidos bot, poller, dispatcher, catálogo/menu, remetente, scripts auxiliares de envio e workflows de notificação.
- Menu Termux reorganizado para abrir o painel institucional localmente e operar apenas com Termux/GitHub Actions.
- Workflow principal deixou de receber modos/comandos Telegram e não carrega segredos de mensageria.
- Empacotador documental renomeado para `orbit/artefatos_documentos.py`; CI documental preservada com nome neutro.
- Atualizados arquitetura, inventário, passagem, protocolo, estado e pendências.
- Preservados bancos, previsões, resultados, raws e histórico de auditoria.
- CI do PR #48: PR Check, documentos CI e testes forenses aprovados no commit a3b3dbd03bb463373d73c744a9f3256995f9507a. PR #48 integrado à main em 22/12/2026 (merge commit 62a4570). A abertura local no Termux ainda precisa de validação.


## 0053 — ChatGPT (GPT-6) — 2026-12-22
- Integração dos alvos posicionais G1–G5 e agregado X5 no painel institucional, com replay walk-forward e previsões LIVE de G2–G5.
- Palpites diários agrupados por horário/apuração, com até três estratégias não aleatórias por alvo e status de resultado.
- Concorrência estritamente pareada, filtros por posição dos prêmios, horários com dados, dias da semana e dias do mês.
- Intervalo de histórico cronológico com início e fim percentuais independentes; removidos os filtros por banca e por sorteio/data final.
- Registrada a suspensão temporária do Telegram; preservados nomes de credenciais e endpoints em documento de referência, sem valores secretos.
- Incluída referência de mensageria suspensa no pacote documental e manifesto.
- PR #49 (`fix/palpites-posicionais-filtros-cronologia-20261222`): PR Check, auditoria forense e documentos CI aprovados no commit `a03a0f15a1a4b835c824cccccaad3a965f938cd2`. Benchmark em cópia somente leitura do banco oficial: 125 sorteios, 3.390 previsões posicionais, 1,355 s, verificação OK; SHA-256 do banco original preservado (`f6ffea2fb6e7e7724eecd76c93cd047f5209a73bb8b2ad42ee21c9cff26a12d8`). PR permanece draft e não foi integrado; nenhum arquivo em `data/` foi alterado.
- Correção de histórico: PR #48 foi integrado à `main` em 22/12/2026; as credenciais antigas de Telegram não foram apagadas.

- Verificador X5 reforçado: confere payload de cada linha contra a cadeia, sequência/snapshot, corte temporal, hash do prefixo e consistência de resultado/acerto; teste de adulteração detectada aprovado. A reexecução algorítmica de todas as escolhas históricas e a validação temporal fora da amostra permanecem como auditorias adicionais.


## 2026-12-22 — Reconstrução semântica G1–G5/X5 e tendência
- Adicionada seção de tendência da frequência ao renderer institucional, com filtros de alvo, horário, dia da semana, dia do mês e intervalo percentual cronológico 0–100.
- Setas ↑/→/↓ descrevem a direção da frequência móvel; atraso não é tratado como probabilidade de evento devido.
- Uniformidade agora é calculada separadamente para cada posição G1–G5 e para X5 agregado, com denominadores posicionais n e agregado n×5.
- Registrado no código que o G5 do ledger V1 é legado agregado; dados antigos não são convertidos nem sobrescritos.
- Testes de unidade e validação CI ainda precisam executar nesta branch; base Termux e planilhas locais aguardam auditoria somente leitura.


## 0053 — Auditoria de reconstrução semântica e tendência — 2026-12-22
- Confirmada a distinção: G1–G5 representam posições individuais; X5 representa o agregado. O alvo G5 legado do laboratório V1 permanece agregado e não pode ser reinterpretado como 5º prêmio.
- Nomenclatura visível aprovada: 1º prêmio, 2º prêmio, 3º prêmio, 4º prêmio, 5º prêmio e 1º ao 5º.
- Revisão estática identificou que o módulo inicial de tendência ainda é apenas descritivo: seta em tabela separada, sem integração ao gráfico azul existente e sem backtest walk-forward. Não homologar nem anunciar como previsão validada.
- A documentação de passagem foi corrigida para não afirmar que o cabeçalho do módulo V1 contém uma nota semântica que não está presente.
- Nenhuma alteração em data/, bancos, raws ou credenciais; sem merge, deploy ou reativação do Telegram.

## 2026-12-22 — Calendário histórico e auditoria de cobertura
- Adicionado `orbit/calendario_historico.py`: reconstrói, para o intervalo real do banco, as extrações publicadas em cada data a partir do arquivo mensal externo; confere as posições 1º–5º e classifica sorteios completos, incompletos, ausentes, inesperados e dias sem extração de referência.
- O calendário usa a matriz diária, não aplica a grade atual retroativamente; a Federal é tratada como referência de calendário, não como apuração própria PT-RIO.
- Incluída investigação somente leitura de grupo zero: `0000` deriva para o grupo 25; cada linha zero é cruzada com a página diária, horário e posição. `0000-0` só vira placeholder candidato quando a página diária não publica resultado naquela posição; sem página, fica ambíguo. Mostra fonte/arquivo/posição e resultado de referência.
- Relatórios JSON/CSV e cache ficam fora de `data/`; nenhuma observação, previsão, captura bruta ou banco foi alterado.
- Integrado resumo e calendário detalhado ao painel institucional; CI inclui testes de parser, calendário e grupo zero.
- A auditoria real do banco Termux ainda precisa ser executada; até então não declarar resolvida a causa dos grupos zero nem a cobertura histórica.

- Revisão complementar da PR #50: corrigidos rótulos ainda visíveis com IDs internos G1–G5/X5 nos rankings, seletores, uniformidade e cartões de previsões; a interface usa apenas 1º prêmio, 2º prêmio, 3º prêmio, 4º prêmio, 5º prêmio e 1º ao 5º.
- A PR #50 foi incorporada à branch da PR #49, não à main. A PR #49 foi atualizada para usar a main atual como base; permanece aberta, draft e sem merge.
- Registradas como pendências separadas a integração das setas ao gráfico azul e o indicador binário de ocorrência, que exige validação temporal independente.

- O ranking estático foi substituído no ponto do gráfico azul por barras filtráveis com seta da curva completa (↑/→/↓) e indicador de ocorrência separado (🔴 ON / ⚪ OFF).
- Todos os filtros, inclusive o intervalo cronológico 0–100%, recalculam o mesmo recorte para frequência, direção, atraso, sequência, momentum, aceleração, volatilidade e ocorrência.
- Implementado modelo walk-forward sem vazamento temporal; o modelo combinado é comparado contra chance, cumulativa, média, recente, atraso, momentum, aceleração, volatilidade e persistência. ON exige amostra mínima e melhora bootstrap em blocos contra todas as referências; atraso não é usado isoladamente.
- O indicador ainda não foi validado no banco real do Termux. Até homologação, OFF significa ausência de vantagem demonstrada, não impossibilidade de ocorrência.

- Endurecida a validação do indicador: inclui comparadores de momentum, aceleração, volatilidade e persistência; bootstrap em blocos de 5 com 800 reamostragens e correção Benjamini–Hochberg FDR de 5% entre os 25 grupos. Grupos sem evidência entram como p=1; não podem ser removidos da correção.
- O ON fica bloqueado se a amostra não cumprir os mínimos, se qualquer baseline não for superado ou se a correção FDR não for aprovada. A função Python de referência também exige q-values FDR explícitos antes de devolver ON.

- A auditoria do calendário passou a ler observations diretamente para não ocultar linhas inválidas e detectar duplicatas idênticas; grupo zero é cruzado com a página diária, que também tem seu próprio grupo validado contra a milhar. A milhar 0000 deriva para o grupo 25.
- Placeholder candidato só é atribuído quando a página diária reconhece a apuração, mas não publica aquela posição. Página indisponível ou seção não reconhecida permanece não verificada.
- A cobertura agora também sinaliza posições extras fora do intervalo obrigatório 1º–5º, além de ausências, grupos inválidos e duplicatas idênticas.
- O relatório agora gera calendário JSON/CSV e CSV forense separado de grupo zero, incluindo URL e SHA-256 da página diária de referência por achado.
