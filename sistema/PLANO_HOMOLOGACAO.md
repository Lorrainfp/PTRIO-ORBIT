# Estado de homologação PT-RIO ORBIT

Atualizado em 29/12/2026, após a integração da PR #105.

## Estado operacional comprovado

- Backend Supabase central implantado; 26 migrações aplicadas e três Edge Functions publicadas.
- Verificação read-only do banco real aprovada: 11/11 critérios.
- Histórico legado preservado e reconciliado tecnicamente; 4.497 eventos PT-RIO no banco.
- 4.135 observações do banco legado e 355 observações HTML únicas persistidas; 10.560 linhas HTML deduplicadas; 24.475 registros de arquivo preservados.
- Quarentena mantida separada; conflitos e evidências incompletas não são promovidos automaticamente.
- PT-RIO regular e Federal permanecem universos isolados.
- GitHub Pages publicado; interface PWA mobile-first.
- CI valida migrações, segurança, parsers, motores, temporalidade, fluxo de previsões e testes estatísticos.

## Operação contínua — observar diariamente

- Coletor PT-RIO agendado no Supabase Cron a cada cinco minutos.
- O coletor registra execução, capturas, observações, deduplicações, falhas por fonte e reconciliações.
- Motores agendados diariamente às 03:15 UTC. Só consomem eventos oficialmente confirmados e disponíveis no corte temporal.
- Limpeza de execuções travadas agendada diariamente às 04:20 UTC.
- A ativação dos agendamentos foi confirmada; a primeira execução real bem-sucedida e a regularidade precisam ser acompanhadas no histórico operacional.
- No momento da última verificação: 0 eventos oficialmente confirmados, 89 com consenso secundário e 4.390 pendentes. Portanto, os motores devem registrar ausência de histórico oficial elegível, sem fabricar previsões.
- O Federal Oficial ainda tem 0 eventos. Não importar nem misturar resultados de outras loterias.

## Backup e restauração

- Backup pré-implantação criptografado e validado foi armazenado como artefato.
- O workflow de backup diário foi corrigido para autenticar com as credenciais Supabase já usadas no deploy, sem depender de uma variável extra de conexão `SUPABASE_DB_URL`.
- Cada backup diário terá nome UTC próprio, criptografia AES-256, checksum, cópia no bucket privado `orbit-backups` e artefato GitHub com retenção de 30 dias. A retenção de 30 dias aplica-se ao artefato GitHub; uma política automática de expiração dos objetos no bucket ainda não foi configurada.
- O CI foi ampliado para restaurar schema e dados em um banco temporário isolado. A aprovação desse teste ainda depende da execução do CI desta alteração.
- A primeira execução do backup diário e um exercício de restauração de um backup real de produção ainda precisam ser observados. Não declarar recuperação de desastre homologada antes disso.

## Validação estatística — depende de amostra prospectiva

- Oito motores e controle uniforme estão implementados; os testes de integração verificam execução, pré-registro, corte temporal e apuração.
- A rotina estatística calcula comparações pareadas, bootstrap em blocos, correção de Holm, intervalos e diagnósticos sintéticos.
- Diagnósticos sintéticos são apenas referência; não calibram probabilidades nem comprovam vantagem.
- Ainda não há probabilidades calibradas aceitas nem amostra prospectiva suficiente de previsões e resultados confirmados para homologar vantagem preditiva.
- Essa parte evolui com a coleta diária, previsões pré-registradas e resultados posteriormente confirmados. Não declarar motor vencedor antes de teste fora da amostra.

## Pendências que não se resolvem apenas aguardando o dia a dia

1. Validar documentalmente o calendário e suas exceções por fonte e período, antes de marcar horários como VALIDATED.
2. Obter evidência independente/oficial para confirmar resultados históricos pendentes; os 4.390 pendentes não podem ser automaticamente promovidos.
3. Homologar o universo Federal somente após estabelecer uma fonte oficial compatível e importar evidências isoladamente.
4. Executar e documentar restauração real de backup de produção em ambiente descartável, além do teste automatizado do CI.
5. Fazer revisão externa independente das regras de negócio, parser e metodologia estatística antes de qualquer declaração institucional de homologação.

## Critério de status

O sistema está implantado e com validação técnica de CI e banco aprovada. A homologação operacional contínua e a homologação estatística permanecem em observação. Não confundir disponibilidade do sistema, cobertura arquivística, consenso secundário, confirmação oficial e vantagem estatística.
