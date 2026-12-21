# Pendencias abertas (uma por rodada)

Atualizado em 21/12/2026 apos auditoria direta do branch main.
Historico e evidencias: CHANGELOG.md e commits referenciados abaixo.
Regra: nao editar data/; nao alterar a coorte H1; nenhuma pendencia e fechada sem evidencia verificavel.

## P0 — confiabilidade e integridade

1. Confirmar entrega do painel novo (0046/0047) no Telegram.
   - O repositório contém dashboard.py e o workflow chama o gerador novo.
   - A evidência local anterior mostrou divergência de hash entre painel.html e site/index.html; o poller não confirmou envio após a execução examinada.
   - Falta conferir o log da execução relevante ou confirmar recebimento pelo Telegram. Não reenviar nem declarar resolvido sem evidência.

2. Ativar healthchecks.io.
   - Criar o check PTRIO ORBIT e configurar o segredo HEALTHCHECKS_PING_URL conforme EXTERNO.md.
   - Confirmar ping de sucesso, ping de falha e alerta por ausência de ping.
   - Requer ação do titular em serviço externo; nunca colocar URL/segredo no repositório.

3. Configurar gatilho externo de workflow_dispatch.
   - Configurar agendador externo com PAT fine-grained, escopo somente PTRIO-ORBIT e Actions read/write, conforme EXTERNO.md.
   - Confirmar resposta HTTP 204 e execução visível no Actions.
   - Requer ação do titular no agendador e guarda segura do PAT.

4. Resolver 30 previsões LIVE antigas sem outcome, sem editar data/.
   - Slots envolvidos: 12/12 18:00, 16/12 18:00 e 19/12 21:00 (10 previsões por slot).
   - 12/12 18:00: o resultado PTN foi registrado às 19:00; a previsão às 18:00 antecede a formalização da H1 (13/12 22:04) e não pertence à coorte H1.
   - 16/12 18:00: quarta-feira sem sorteio nesse horário.
   - 19/12 21:00: sábado, sem resultado Corujinha nesse horário; PTN 19:00 existe.
   - Definir política explícita de void/invalidação ou associação de horário, preservar previsões e outcomes existentes e registrar desvio. Não preencher resultado manualmente.
   - Na H1, apenas 2 previsões continuam pendentes; o n=25 inclui 23 pontuadas + 2 pendentes.

## P1 — qualidade dos dados

5. Revisar cobertura por fonte e divergências.
   - A auditoria de 21/12 encontrou 47/116 sorteios completos com uma única fonte.
   - As 170 divergências OPEN observadas pertencem ao episódio de 20/12 e estavam em quarantine; o tratamento de linhas falsas foi registrado no commit 0036 via anuladas, sem apagar o histórico.
   - O status OPEN é limitado pelo CHECK atual do schema. Não migrar schema nem reescrever dados nesta rodada.
   - Investigar backfill possível de RESULTADO_FACIL em 16/12 e separar cobertura real de duplicação por reingestão.

6. Corrigir idempotência da ingestão (duplicação em observations).
   - Evidência: várias observações da mesma banca/horário/posição repetidas em diferentes raw_id.
   - Causa provável: unicidade atual inclui raw_id, permitindo reingestão do mesmo conteúdo em nova coleta.
   - Projetar chave/hash de conteúdo e testes de idempotência.
   - Antes de qualquer migração, definir reconciliação dos registros históricos sem apagar nem alterar data/ nesta rodada.

7. Verificar grade de sábado para PTN 19:00.
   - Commit 00d6014/9e02b9f bloqueia corretamente o slot nominal 18:00 no calendário aos sábados.
   - Risco ainda aberto: ptrio_horarios.py extrai horários da página do PixNoBicho; se a página listar apenas 18:00, o loop não tentará 19:00 e o PTN poderá ser perdido.
   - Conferir HTML bruto real de sábado e testar extração + geração de previsão para 19:00. Não assumir que o bloqueio de 18:00 resolve a coleta de 19:00.

## P2 — produto e governança

8. Decisão do titular: painel privado ou publicação por link público.
   - Manter privado até decisão explícita.

## Itens encerrados nesta auditoria (não reabrir sem nova evidência)

- Calendário: bloqueio do slot 18:00 na quarta e no sábado — commits 00d6014 e 9e02b9f; teste de 14 casos registrado em PENDENCIAS no commit 9e02b9f. Risco específico da extração de sábado 19:00 permanece no item 7.
- Workflow: removida chamada redundante a painel2.py da execução na nuvem — commit 8f8601d. painel2.py permanece no repositório para os callers locais.
- Contagem H1: diferença aparente de 3 para 2 pendentes explicada pelo cutoff de formalização da hipótese — commit dc0ab0a. Não é bug.
- Arquivo runtime/ptrio_painel.py: removido e SHA256SUMS atualizado — commits 6f93694 e df5ca0f.

## Restrições permanentes

- H1 gap_v1/G1/k=3: não decidir antes de 250 previsões pontuadas; não alterar a coorte, regra ou baseline durante o teste.
- Nunca editar data/ manualmente; nuvem é a única autoridade do livro-razão enquanto ativa.
- Nunca alterar runtime/ sem atualizar e verificar runtime/SHA256SUMS.
- Nunca declarar execução, teste ou entrega como concluídos sem evidência real.
- Segredos somente em GitHub Secrets/serviços externos, nunca no código ou chat.
