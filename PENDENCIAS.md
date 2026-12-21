# Pendencias (escolha UMA por rodada)

_Revisado em 2026-12-21 (rodada 0038): envio local de arquivos via curl+retry e fallback urllib/cloud. Corrige URLError no botao PDF._

_Revisado em 2026-12-21 (rodada 0037): poller local agora entrega PDF/HTML/PNG/ZIP diretamente no Telegram sem esperar Actions. Acoes mutaveis continuam na nuvem._

_Revisado em 2026-12-21 (rodada 0035): parser OJOGODOBICHO com guarda len(r)==len(head); cmd_hoje da nuvem deduplicado. Proximos passos: (a) corrigir atribuicao de data no coletor OJOGODOBICHO (URL sem data salva em 19/12 e 20/12), (b) reduzir duplicacao de raw_ids do mesmo HTML no ingestor, (c) opcionalmente criar view deduplicada para relatorios._

_Revisado em 2026-12-21 (rodada 0034): inspecao de runtime/ptrio_parsers.py, ptrio_data.py e ptrio_coletor.py para corrigir banca, data e duplicacao na origem. Saida em ~/0034_inspect.txt. tg_comandos.py cmd_hoje tentou dedup. Proxima rodada: patch seguro em runtime/ com backup/restore._

_Revisado em 2026-12-21 (rodada 0033): /hoje deduplicado em agent.py e tg_comandos.py. Achados 0032: banca sempre PT-RIO, duplicacao 15-18x em 19/12, PTN 19/12 gravado como 20/12 18:00, OJOGODOBICHO reingerido a cada run. Localizar/parser e ingestor para corrigir na origem._

_Revisado em 2026-12-21 (rodada 0031): agent.py corrigido (saude com NUVEM/OPCIONAL, hoje com banca e fallback). Diagnostico: 5 linhas em 2026-12-20 as 18:00 sao o PTN de 19/12 (erro de data do coletor). Corrigir parser/coleta em etapa propria._

_Revisado em 2026-12-21 (rodada 0029): TG_CMD/GH_TOKEN inseridos no env do job (indentacao correta). Aguardando confirmacao de tg_cmd=/versao no Telegram e teste do poller local com ~/.ptrio_tg.env._

_Revisado em 2026-12-21 (rodada 0027): YAML deduplicado (permissions, tg_cmd, TG_CMD). Workflow dispatchavel novamente. Aguardando confirmacao de tg_cmd=/versao e teste do poller local no Termux._

_Revisado em 2026-12-21 (rodada 0026): corrigido IndentationError da 0025; tres vertentes aplicadas (poller local, debounce, agente PR/agenda/deploy). Aguardando validacao da nuvem e teste do poller no Termux._

_Revisado em 2026-12-21 (rodada 0024): patch 0023 corrigido. Comandos seguros (/versao /logs /historico /saude /diagnostico /auditoria /testes /integridade /backup /comparar) + /menu ampliado + menu_telegram.py. Aguardando confirmacao no Telegram. GitHub Actions nao e polling 24h; para resposta instantanea, planejar poller local no Termux ou host continuo._

_Revisado em 2026-12-20 (rodada 0022): relatorio.py corrigido; tg_comandos ignora textos sem / e normaliza comandos. GitHub Actions nao e bot 24h: mensagens sao lidas no proximo run/dispatch. Aguardando teste de /ajuda e /menu._

_Revisado em 2026-12-20 (rodada 0021): menu interativo (/menu) com 9 botoes inline; graficos PNG via matplotlib (H1 2 eixos, estrategias, heatmap, draws/dia); PDF completo via fpdf2 na nuvem; pacote ZIP com tudo. Comandos: /grafico /estrategias /heatmap /pacote /relatorio. send_photo para enviar PNGs. Aguardando confirmacao visual no Telegram (mandar /menu)._

_Revisado em 2026-12-20 (rodada 0020): orbit/dashboard.py criado - substitui painel2.py como fonte de site/index.html na nuvem. Graficos de 2 eixos (H1), barras (sorteios/dia), heatmap (hora x dia), tabela visual de estrategias, KPI cards, alertas e perguntas. Autocontido, dark mode, responsivo._

_Revisado em 2026-12-20 (rodada 0019): orbit.yml ganhou step 'Gerar HTML' (site/index.html + site/critica.html) para /painel e /critica na nuvem; send_document agora loga falha. PENDENTE (decisao humana): 53/113 sorteios completos dependem de fonte unica (JB_PREMIADO=38). PENDENTE (investigacao): parser OJOGODOBICHO rejeita 30 linhas com 'grupo inconsistente (informado 0, derivado 25)' - aguardar amostra do proximo dispatch._

_Revisado em 2026-12-20 (rodada 0018): tg_comandos.py ganhou /baixar + /estado + /painel + /critica + /arquivo + /fontes; /status mostra botoes inline para baixar arquivos. Callback_query tratado. 0016b (menu_telegram.py) pode ser descartado ou ampliado._

_Revisado em 2026-12-20 (rodada 0016a): orbit/revisao.py instalado (auditoria+cronica); step Menu do Telegram guardado no orbit.yml. Falta 0016b: menu_telegram.py + remover step Comandos do Telegram._

_Revisado em 2026-12-20 (rodada 0014): cron do GitHub perdeu 10 disparos desde 00:10 UTC; orbit.yml ganha input backup=true para forcar backup semanal via dispatch; pendencia 1 (cron-job.org) virou prioridade._

_Revisado em 2026-12-19 (rodada 0011): item 7 implementado (orbit/asof_audit.py); item 5 sondado via diagnostico (orbit/probe_sources.py). Itens 1 e 2 seguem dependendo de acao externa (healthchecks.io e cron-job.org)._

_Revisado em 2026-12-19 (rodada 0010): pr-check.yml consertado (YAML quebrado em 0006 bloqueava schedule); 0005-0009 nunca rodaram em producao por isso. Itens 3 e 4 seguem como codigo pronto — aguardando verificacao em producao (dispatch feito apos o push desta rodada)._

_Revisado em 2026-12-19 (rodada 0009): polish — G5 Acaso, runlog do exit 3, warmup em laco, alerta H1 n=250. Pendencias da lista inalteradas._

_Revisado em 2026-12-19 (rodada 0006): endurecimento de CI; nenhuma pendencia da lista fechada._

Atualizado em 2026-12-19 (rodada 0005). Itens 1, 2 e 8 tem codigo/instrucoes; 3, 4, 5, 6 e 7 aguardam arquivos ou decisao.

1. [instrucoes prontas - acao externa] Gatilho externo (agendador gratuito ou celular) para nao depender so da agenda do GitHub, que perde disparos. Ver EXTERNO.md (cron-job.org + PAT fine-grained) e orbit/trigger_remoto.sh.
2. [codigo pronto - falta configurar] Vigia externo de verdade: avisar quando a nuvem para. orbit.yml pinga HEALTHCHECKS_PING_URL (sucesso) e .../fail (falha); criar check no healthchecks.io e segredo (ver EXTERNO.md). Pausar o check quando ORBIT_ATIVO=false.
3. [RESOLVIDO 0007-0008] Comandos /status e /hoje no Telegram: tg_comandos.py v2 com offset em data/state.json (chave tg_offset) e passo 'Comandos do Telegram' no orbit.yml; warmup evita replay.
4. [RESOLVIDO 0007-0008] Painel: tabela dos palpites de hoje por estrategia e placar ao vivo com comparacao ao acaso (painel_melhoria.py v2; Acaso so para G1 k=3 = 12% — G5 pendente documentar runtime/ptrio_lab_core.chance).
5. [PARCIAL 0011+0015] Segunda fonte: OJOGODOBICHO adicionada — 5/6 slots (PPT=09:00..PTN=18:00), FED ignorada; falta localizar Coruja=21:00 na outra tabela. coletor+ciclo+parser + SHA256SUMS + DESVIOS.md atualizados.
6. [decisao do titular] Painel com link publico: decidir hospedagem (repositorio publico so do painel ou outro servico). Precisa do caminho do HTML gerado e de token de publicacao.
7. [RESOLVIDO 0011+validado 0012] Auditoria do livro-razao as-of: orbit/asof_audit.py (ro); verificado em nuvem (run 50573543798): n=28 hits=2 p=0.8656, backfill=0, sem_data=0. Nenhuma predicao LIVE da H1 criada apos o sorteio. Consistente com ESTADO.md.
8. [RESOLVIDO 0005 + validado 0014] Backup de brutos validado em producao (run 50581676752, 04:37 UTC): backup_raw.sh compactou 89 arquivos em 2.2M, restauracao byte-a-byte com cmp OK; testar_restore.py restaurou lab.db + data.db com integrity_check=ok. 2 artifacts criados (ptrio-backup-semanal 2.4MB, ptrio-raw-semanal 2.2MB, retencao 30 dias). Rodavel em schedule='0 5 * * 0' OU workflow_dispatch -f backup=true.

## Rodada 0004 - painel, tela e menu (20/12/2026)
Entregue (verificado pelas saidas do Termux, commit d081d8d):
- [CONCLUIDA] orbit/painel2.py: painel HTML novo e palpites em texto (gera arquivos; ainda NAO ligado a rotina da nuvem).
- [CONCLUIDA] orbit/tela.py: tela de palpites no Termux.
- [CONCLUIDA] orbit/menu.sh: menu interativo do Termux (alias ptrio).
- [CONCLUIDA] .github/workflows/aviso-alteracoes.yml: aviso no Telegram a cada commit de codigo.
Abertas:
- [R4-1 CONCLUIDA 0017] Alias 1593 0108 1588 6905 6797 (19/12 19:00 PIX vs 20/12 18:00 OJOGO): PTN=19:00 + caption date; cleanup e re-parse aplicados. Conferir: na base antes da hora: possivel resultado repetido de outro dia/horario (alias).
- [R4-2 ALTA] Escolher UM leitor do bot do Telegram (tg_comandos.py ou menu_telegram.py); dois juntos perdem mensagens.
- [R4-3 MEDIA] Ligar painel2 e palpites em texto ao orbit.sh 1.1 (o orbit.sh mudou; envio via tg.py).
- [R4-4 MEDIA] Agenda do GitHub pula rodadas (7 em ~26 h, esperado ~16/dia); com palpites na hora, isso custa palpites. Decidir gatilho externo.
- [R4-5 MEDIA] Painel online com link: decidir publico ou privado.
- [R4-6 BAIXA] Revisar o visual do painel no celular; tela deve mostrar quando abre o proximo palpite (janela de 60 min).
- [R4-7 BAIXA] Documento de passagem unico e regra de um mantenedor por vez.

## Manuais abertas (0038)
1. Conferir run da nuvem. 2. Leitor do bot (/owner local|cloud). 3. healthchecks.io. 4. Gatilho externo 1x/hora (atencao aos minutos do Actions). 5. Painel: privado ou publico. 6. Sorteios de fonte unica.
