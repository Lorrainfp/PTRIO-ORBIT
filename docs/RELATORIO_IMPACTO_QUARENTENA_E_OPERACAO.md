# Auditoria de impacto operacional, quarentena, calendário e replay

Data da revisão: 22/12/2026. Este relatório separa evidência de repositório, simulação lógica e validação ainda não executada no Termux/base oficial.

## 1. Impacto por pendência

| Tema | Derruba o HTML? | Pode comprometer atualização/dados? | Situação e prova que falta |
|---|---|---|---|
| Actions/rotina | Não necessariamente; pode sobrar o último HTML. | Sim: coleta/ingestão/build param ou atrasam. | Workflow inspecionado; confirmar execução recente, variável ORBIT_ATIVO e atraso real. |
| Hospedagem pública | Sim: sem destino fixo não há painel público permanente. | Não altera o dataset, mas impede acesso remoto confiável. | Nenhum deploy Pages localizado no workflow; Pages desabilitado no estado de repositório consultado. |
| Coletor indisponível | Não derruba HTML já gerado. | Dataset envelhece e lacunas aumentam. | Falha controlada e alerta ponta a ponta pendentes. |
| Parser/ingestão | HTML antigo pode continuar abrindo. | Crítico: pode omitir, deslocar ou interpretar eventos errado. | Pipeline identificado; reconciliação integral de raws e resultados pendente. |
| Quarentena/divergências | Em regra não impede abrir o painel. | Sim, se linhas isoladas entrarem em views/contagens ou resolução estiver incompleta. | 170 divergências de 20/12 foram descritas historicamente como isoladas/anuladas; recontagem no snapshot atual e auditoria linha a linha faltam. |
| Duplicação lógica | Normalmente não. | Pode inflar frequências/denominadores e enviesar replay. | Reingestão com raw_id distinto documentada; política lógica e medição atual pendentes. |
| Brutos idênticos | Não. | Aumenta armazenamento/backup; não é por si só erro estatístico se banco deduplica conteúdo. | 74 arquivos/10 hashes em 20/12 medidos em commit anterior; não apagar snapshots antigos. |
| Calendário | Não costuma derrubar site. | Crítico: slots inexistentes criam palpites sem outcome e lacunas artificiais. | PR inclui estudo histórico; grade operacional e população histórica precisam reconciliação completa. |
| 0000 | Não. | Crítico se virar resultado/grupo confirmado. | No contexto OJOGODOBICHO documentado, significa extração ainda não apurada/sem extração naquela linha; não é grupo 25. Testes por fonte/parser faltam. |
| Replay | Não impede painel operacional. | Impede homologar estratégias e detectar vazamento temporal. | Código/testes sintéticos na PR #51; execução oficial Termux, estudos antigos e OOS faltam. |
| PDF/manifesto | Não necessariamente. | Pacote incompleto não pode ser declarado sucesso integral. | Validar todos os arquivos/links e falhas controladas. |

## 2. Regra de 0000

No contexto da captura OJOGODOBICHO descrita na issue #46, 0000 é marcador de extração ainda não apurada/sem extração naquela linha. Não é grupo 25 nem resultado confirmado. Registrar como estado de extração ausente/pendente com fonte, captura e instante. Não generalizar para toda fonte ou milhar sem prova. Cobrir placeholder, ausência, resultado parcial e eventual milhar válida em testes específicos por parser.

## 3. Calendário histórico

A unidade é data + horário + banca/grade + fonte + vigência. Feriado nacional/estadual/municipal ou ponto facultativo classifica o calendário civil, mas não determina ausência de sorteio.

Reconstruir o passado por data, horário e ano; comparar dias equivalentes entre anos; guardar rótulo/hora original além da chave normalizada; classificar realizado confirmado, fonte única, parcial, sem evidência, ausência confirmada, fonte indisponível ou conflito. Só chamar interrupção/feriado operacional quando evidência consistente e fonte/documento sustentarem. Regra de 2026 não deve ser aplicada retroativamente.

A página preservada descreve seg–sex PPT 09:30, PTM 11:30, PT 14:30, PTV 16:30, PTN 18:20 e Corujinha 21:30; sábado PTN 19:30; quarta sem PTN; domingo somente PT 14:30 e PTV 16:30. Isso é uma captura, não prova de grade invariável em todos os anos. Confrontar com histórico completo e fontes independentes. “Não encontrado” não significa “não houve jogo”.

## 4. Replay e estudos anteriores

A PR #51 contém vault, ledger de previsões congeladas e ledger de revelações, auditor independente e testes sintéticos. Isso é implementação, não homologação. Faltam: prepare/freeze-next/reveal-next/verify no snapshot oficial somente leitura do Termux; reexecução independente de cada previsão; validação de prefixo/cutoff; preservar e reproduzir estudos/gráficos/parâmetros históricos; separar treino/seleção/validação/OOS; comparar horários históricos com a população real de cada época; medir tempo/memória do backfill completo e incremental.

Falha no replay deve degradar a homologação estatística, não derrubar a leitura operacional. Enquanto pendente, painel deve dizer não homologado.

## 5. Operação e disponibilidade

orbit.yml agenda execuções periódicas e chama orbit/orbit.sh auto; o script coleta, atualiza, pontua, executa backtest e gera painel/gráficos/estado. Cron GitHub não é relógio em tempo real nem garantia de processo contínuo 24/7. ORBIT_ATIVO precisa estar habilitada para schedule. Etapa obrigatória com erro deve impedir sucesso integral.

Gerar HTML não é publicar. URL fixa exige destino público, lista explícita de arquivos sanitizados, deploy após validação, preservação do último deploy válido e verificação HTTP/commit/data/hash. Não tornar o repositório privado público como atalho; não publicar bancos, raws, logs sensíveis, tokens ou identificadores privados.

## 6. Fechamento da quarentena

Cada registro precisa de ID, raw/observação de origem, data/hora, posição, milhar/grupo, fontes concorrentes, motivo, regra de decisão, estado, decisão humana se necessária e evidência. Estados mínimos: aberto, confirmado, rejeitado, duplicata lógica, placeholder/sem extração, corrigido por nova evidência e inconclusivo. Resolução é novo evento append-only; não apagar estado original.

## 7. Ordem de homologação

1. Snapshot somente leitura e hashes da base oficial.
2. Recontar e reconciliar cada registro da quarentena, duplicatas e cobertura por fonte.
3. Testar 0000 por parser/fonte.
4. Reconstruir calendário por ano/dia/horário e preservar hora original.
5. Classificar LIVE sem resultado: atrasado, parcial, horário inválido, ausência confirmada ou void; nunca preencher outcome manualmente.
6. Executar replay cego/auditor no snapshot oficial.
7. Reproduzir estudos históricos e OOS.
8. Executar simulações de falha e depois testes reais no Termux.
9. Homologar publicação sanitizada e verificar HTTP ponta a ponta.

Nenhum banco, resultado, previsão ou arquivo bruto foi alterado por este relatório.


## 8. Auditoria reproduzível da base oficial

Foi acrescentado orbit/auditoria_quarentena.py. Execução local: python3 orbit/auditoria_quarentena.py --root . --db data/store/data.db. O script abre SQLite em mode=ro, registra SHA-256 antes/depois, integrity_check, foreign_key_check, observações isoladas, pares totalmente isolados/ativos, duplicatas da mesma fonte com raw_id distinto, conflitos por evento/posição, cobertura por fonte, dias/horários observados, registros 0000, raws ausentes, triggers append-only e presença do campo de horário original. JSON/CSV são gravados em reports/auditoria_quarentena/, fora de data/. O teste sintético não substitui a execução sobre o banco oficial do Termux; até essa execução, contagens reais permanecem não comprovadas.
