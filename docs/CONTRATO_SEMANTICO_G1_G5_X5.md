# Reconstrução semântica G1–G5 / X5

## Contrato de alvos

- G1: primeiro prêmio.
- G2: segundo prêmio.
- G3: terceiro prêmio.
- G4: quarto prêmio.
- G5: quinto prêmio.
- X5: agregado dos cinco prêmios, cinco observações por sorteio.

O G5 de bases legadas significa agregado dos cinco prêmios. O valor original armazenado permanece intacto. Em leituras compatíveis, o alvo legado G5 deve ser apresentado como X5; não converter esse registro para o novo G5 posicional. O G5 posicional só pode ser calculado da posição 5 da fonte original.

## Reconstrução e integridade

1. Manter `data/`, bancos, raws e evidências originais somente leitura.
2. Criar artefatos derivados em diretório/banco versionado separado.
3. Comparar G1 reconstruído com a referência histórica antes de homologar G2–G5.
4. Validar cada posição contra milhar/grupo original e validar X5 com denominador `n × 5`; ocorrências repetidas em posições distintas contam como observações distintas.
5. Preservar fonte, captura, correção, hash, corte temporal, quarentena e divergência.
6. Separar integridade estrutural, consistência matemática e autenticidade na fonte publicada.

## Simulação histórica

O replay deve ser walk-forward: para cada evento-alvo, usar exclusivamente o prefixo cronológico anterior. Resultado do evento só pode ser consultado após gravar previsão e hash do prefixo. Eventos com múltiplos horários no mesmo dia são ordenados por data e hora; regras de calendário atuais não são retroaplicadas a períodos antigos sem política explícita.

## Tendência do gráfico azul

A seta descreve a inclinação da frequência móvel no histórico selecionado; não prevê que um grupo esteja “devendo” sair. Filtros de alvo, horário, dia da semana, dia do mês e percentil são aplicados antes do cálculo. Sem seleção de horário/dia, usa todos os eventos observados. Sem amostra suficiente, a seta é neutra com rótulo explícito. Atraso é exibido como descrição, não como aumento de probabilidade.

## Limitações de homologação

A geração deste módulo não autentica a base local do Termux nem arquivos XLSX/CSV fora do repositório. Antes de publicar painel real, executar auditoria local somente leitura, inventariar planilhas, comparar hashes antes/depois, validar origem oficial e gerar o HTML a partir da base efetiva. Nenhum número de amostra deve ser preenchido por estimativa.
