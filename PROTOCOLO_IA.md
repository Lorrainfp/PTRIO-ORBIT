# Protocolo de trabalho multi-IA — PT-RIO ORBIT

## Objetivo
Manter uma unica memoria operacional verificavel entre todas as IAs, pessoas e automacoes que trabalham no repositorio.

## Antes de qualquer alteracao
1. Ler ESTADO.md, PROTOCOLO.md, PROTOCOLO_IA.md, DIARIO_OPERACIONAL.md, PENDENCIAS.md e o inicio de CHANGELOG.md.
2. Conferir branch, HEAD, estado limpo/sujo, PRs e execucoes recentes do GitHub Actions.
3. Identificar a proxima rodada livre no CHANGELOG. Nao reutilizar numero.
4. Selecionar uma pendencia real ou registrar uma nova. Nao reabrir item resolvido sem nova evidencia.
5. Verificar dependencias e impacto antes de editar. Nao assumir que outra IA deixou a main atualizada.

## Durante o trabalho
- Uma alteracao logica por PR/rodada, sempre que possivel.
- Nao editar data/ manualmente: e o livro-razao escrito pela nuvem.
- Nao alterar runtime/ sem atualizar e validar runtime/SHA256SUMS.
- Nunca incluir tokens, senhas, IDs privados ou URLs secretas em arquivos, logs ou mensagens.
- Nao remover historico do diario ou changelog.
- Diferenciar claramente: NAO VERIFICADA, VERIFICADA, ANALISADA, CORRIGIDA, TESTADA e RESOLVIDA.
- Nao dizer atualizado so porque o workflow ficou verde. Conferir arquivos, timestamps, hashes e logs.
- Evitar continue-on-error em etapas essenciais; se a falha for tolerada, emitir resultado estruturado e alerta visivel.
- Nunca fazer merge automatico de PR criado por agente sem revisao humana.

## Antes de encerrar
1. Rodar testes de sintaxe, testes unitarios/regressao e validacoes pertinentes.
2. Registrar no CHANGELOG.md: numero, agente, data, arquivos, motivo, mudanca, testes, limitacoes e commit/PR.
3. Atualizar PENDENCIAS.md: marcar resolvida somente com evidencia reproduzivel; manter responsavel e proxima acao nos itens abertos.
4. Acrescentar entrada em DIARIO_OPERACIONAL.md com evidencia e resultados.
5. Atualizar PASSAGEM_IA.md se arquitetura, comandos ou operacao mudarem.
6. Conferir diff, branch, commit e checks do PR.
7. Depois do merge, verificar execucao real e estado publicado.

## Politica de pendencias
- Toda pendencia deve ter ID estavel, descricao, impacto, evidencia, responsavel/proxima acao e criterio de encerramento.
- Revisar PENDENCIAS em toda rodada.
- Nao deixar alerta sem classificacao: falso positivo, historico/quarentena, ativo, bloqueado por terceiro ou aguardando decisao do titular.
- Matar pendencia significa resolver a causa e provar por teste; nao esconder, apagar ou renomear o alerta.
- Pendencia bloqueada deve registrar explicitamente o bloqueio e a pessoa/acao necessaria.
- Ao concluir uma pendencia, preservar o historico da resolucao no proprio item e no CHANGELOG.

## Registro minimo por rodada
ID/rodada; data/hora (Brasilia); agente/IA; branch/commit base; pendencia(s); arquivos alterados; causa; correcao; testes e saidas; nao testado/risco; PR/commit; estado final.

## Telegram e PDF de passagem
- Conferir que comandos presentes em orbit/poller_local.py, orbit/tg_comandos.py e orbit/menu_telegram.py estao alinhados.
- O comando /sistema deve constar no menu Telegram, ser tratado no caminho local e no caminho da nuvem, gerar o PDF com os documentos operacionais atuais e confirmar envio.
- Nao considerar o PDF atualizado apenas porque o script existe: verificar timestamp/hash e conteudo do arquivo gerado em execucao real.
