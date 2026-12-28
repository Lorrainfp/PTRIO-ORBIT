# PT-RIO ORBIT — Registro de correções pré-operacionais
**Referência:** 28/12/2026  
**Branch:** `redesign-central-hoje-motores-20261228`  
**Finalidade:** registrar o que foi corrigido antes de ativar o backend real e separar o que depende de funcionamento contínuo.

## Correções aplicadas nesta rodada
1. **Apuração e telemetria:** a etapa de scoring passa a conferir os vínculos HIT/MISS efetivamente persistidos para o evento ao registrar `records_out`. Foi acrescentada regressão SQL para o total de outcomes.
2. **Coletor PT-RIO:** resposta HTTP 200 sem resultado reconhecido passa a contar como erro/parcial; execução sem fonte habilitada não pode terminar como SUCCESS.
3. **Painel:** removido o identificador HTML duplicado do status do banco; os dois indicadores têm IDs próprios e exibem o mesmo estado.
4. **Integração:** o painel distingue integração completa de integração parcial e verifica respostas das consultas críticas de saúde, motores, previsões, desempenho e telemetria. Falha em consulta crítica não é apresentada como conexão completa.
5. **Janela histórica móvel:** adicionados recortes de 30, 60, 100, 116, 200 eventos e todo o histórico, com posição percentual de 0 a 100 dentro da população filtrada. O recorte usa eventos oficiais em ordem cronológica.
6. **Saúde operacional:** nova view separada (`orbit_service_health_complete`) acrescenta última execução de motor, data do último snapshot, eventos pendentes e eventos com evidência de fonte única, sem alterar a view anterior.
7. **Contrato de palpite:** teste SQL adicional rejeita novo pré-registro com mais de um grupo principal. Top-3 permanece auxiliar.
8. **Contrato dos motores:** a implementação da branch executa oito IDs de motor, cada um com um grupo principal por alvo/horário. O controle uniforme é o oitavo motor e deve ser avaliado como baseline; a camada sintético→real é transversal e não entra como motor de palpite.

## Correção de leitura da auditoria anterior
A auditoria anterior citou filtros PTI_REGULAR em views definidas na migration 0004. A migration 0006 posterior substitui essas views e remove o filtro fixo, expondo o universo da execução. Portanto, aquele achado não descreve o estado efetivo após aplicação sequencial de todas as migrations da branch. O Federal continua dependente de histórico confirmado e regra Federal VALIDATED para gerar palpites.

A auditoria também descreveu duas seleções principais. O contrato atual da branch já possui `selected_group`, `selected_groups` com uma única entrada e guarda no banco. Registros legados multi-pick permanecem preservados e excluídos do denominador oficial. O teste novo reforça a regra para novos registros.

## O que ainda precisa de validação em CI antes de considerar a parte de código aprovada
- Executar todas as migrations em banco descartável na ordem real.
- Passar no teste de apuração HIT/MISS/TODOS, telemetria e idempotência.
- Passar na regressão de coortes VALIDATED/PROVISIONAL e conjuntos 8/8.
- Passar no teste de palpite único e contrato da view `orbit_service_health_complete`.
- Passar nas verificações Deno/TypeScript e validação HTML/JavaScript.
- Confirmar que o pacote TXT de entrega é regenerado a partir do commit final, pois o pacote anterior não contém as alterações desta rodada.

## O que só pode ser concluído depois de iniciar a operação real
- Criar/conectar projeto Supabase, configurar secrets e aplicar migrations no projeto escolhido.
- Executar coleta PT-RIO real, reconciliar fontes e medir cobertura/atrasos.
- Federal: obter fonte autorizada, importar histórico, validar calendário independente e só então habilitar coleta/previsão. Até lá, mostrar indisponível, não simular disponibilidade.
- Executar backfills históricos e reproduzir exatamente os estudos anteriores (inclusive a amostra de 116 eventos) por horário e alvo.
- Executar walk-forward, bootstrap com sementes independentes, mundos artificiais comparáveis, intervalos, testes de hipótese e correção de múltiplas comparações.
- Validar agendamento, idempotência em repetição, retomada após falha, backup automático, restauração e monitoramento por período real.
- Confirmar estabilidade 24/7 e emitir relatório final com evidência de cada nível.

## Limites e governança
- Nenhuma alteração foi aplicada à `main`.
- Nenhuma migration foi aplicada em produção.
- Nenhum deploy, backfill ou coleta em produção foi executado nesta rodada.
- PR #100 permanece aberto e não mesclado.
- Não declarar vantagem preditiva, probabilidade calibrada ou H5 sem resultados reproduzíveis e CI verde no SHA final.
- A divergência branch/main deve ser resolvida em revisão de integração controlada; não fazer reset, limpeza, rebase destrutivo ou force-push.

## Significado dos níveis
- **H1:** código e testes básicos.
- **H2:** integração entre banco, coleta, motores, apuração e painel.
- **H3:** validação estatística e temporal sem vazamento.
- **H4:** operação, disponibilidade, recuperação e backup.
- **H5:** homologação final do conjunto, com evidências de H1 a H4.

## Complementos da reauditoria
9. **Corte temporal dos motores:** a execução diária agora consulta somente eventos cuja data/horário já passou e cuja confirmação foi registrada até o instante do processamento. A regra foi extraída para `engine-temporal.ts` e tem testes para evento futuro, mesmo dia, confirmação posterior e timestamp ausente.
10. **Catálogo dos motores:** os oito identificadores foram centralizados em `engine-catalog.ts`, com teste de quantidade, unicidade e separação da camada `synthetic_to_real_v1`. Os oito outputs são: frequência, trajetória, equilíbrio, dependência condicional, entropia, tendências, validação preditiva e controle uniforme. O controle uniforme é baseline, não uma estratégia aprendida; sintético→real é diagnóstico transversal, não um nono motor.
11. **Auditoria estatística reprodutível:** criado `sistema/scripts/statistical_homologation.py`, com taxa e intervalo de Wilson, comparação pareada dos motores contra o controle uniforme, bootstrap em blocos com sementes independentes, ajuste de Holm para múltiplas comparações e quatro famílias de mundos sintéticos (uniforme IID, marginal empírico IID, Markov empírico e bootstrap circular em blocos). O relatório suprime log-loss/Brier se a previsão não estiver marcada como CALIBRATED. Testes unitários foram incluídos no CI.
12. **Fonte única:** o indicador agora conta somente eventos com cinco posições atuais e todas sustentadas por exatamente uma fonte; não conta um evento apenas porque uma posição isolada teve uma fonte.

## Correção expressa de três afirmações do parecer externo
- O filtro fixo PTI das views na migration 0004 é substituído pela migration 0006, que recria as views expondo `universe`; portanto, o painel pode consultar PT-RIO e Federal sem filtro embutido. Federal ainda não tem coletor independente.
- A implementação atual gera `selected_group` único e `selected_groups=[selected]`; o Top-3 fica em `rationale` como alternativa. A migration 0006 guarda a regra para novos pré-registros. Os palpites legados múltiplos permanecem preservados e excluídos da avaliação oficial.
- A lista de oito motores não inclui o módulo sintético. O motor 7 é `predictive_validation_v1` e emite palpite; o motor 8 é `uniform_control_v1`, baseline aleatório reproduzível. A camada sintético→real é transversal. Assim, são oito saídas operacionais, sendo sete métodos candidatos e um controle uniforme.


13. **TODOS sem sequência artificial:** a auditoria estatística não gera mundos de transição para a chave TODOS; compara HIT/MISS por evento e reserva transições para séries G1–G5 individuais.
14. **Documentação reconciliada:** `sistema/README.md`, `sistema/ARQUITETURA.md` e `sistema/DATABOOK_E_OPERACAO.md` foram atualizados para o contrato vigente de oito saídas, palpite único e camada sintética transversal; as descrições antigas de dois grupos e motor sintético como motor 7 foram retiradas desses documentos operacionais.
