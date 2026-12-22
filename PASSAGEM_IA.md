# Passagem de serviço — PT-RIO ORBIT

**Leia antes de propor ou executar mudanças.** O contrato técnico está em [docs/ARQUITETURA_INTEGRADA.md](docs/ARQUITETURA_INTEGRADA.md).

## Objetivo operacional

Manter o sistema coerente entre GitHub, Termux, bancos históricos, painel, relatórios e documentos. O ChatGPT auxilia na análise, implementação e revisão; decisões e evidências ficam registradas no GitHub.

## Arquitetura ativa

1. **Dados:** `data/raw_in/`, `data/store/data.db` e `data/lab/lab.db`. Preservar os originais e usar consultas somente leitura para apresentação.
2. **Motor:** `runtime/` — coleta, parsers, normalização, calendário, hipóteses e laboratório. Qualquer mudança exige atualizar `runtime/SHA256SUMS`.
3. **Painel:** `orbit/dashboard.py` gera `site/index.html` com `orbit/painel_inst.py`, o renderer oficial.
4. **Termux:** `bash orbit/menu.sh`; opção 1 gera e abre o painel no navegador Android. Comando direto: `python3 orbit/dashboard.py . site && termux-open "$PWD/site/index.html"`.
5. **GitHub:** `.github/workflows/orbit.yml` executa a rotina e os workflows de CI validam sintaxe, testes e documentos.
6. **Documentos:** `python3 orbit/artefatos_documentos.py . build` gera o pacote; `python3 orbit/artefatos_documentos.py . check` valida hashes, dependências, commit e ZIP.
7. **Diagnóstico:** `python3 orbit/integracao.py` ou o comando equivalente documentado no menu.

## Integrações retiradas

A integração Telegram foi desativada e removida do caminho de execução: não há bot, poller, dispatcher, menu de comandos, envio de mensagens ou workflow de notificação. Não recriar nem configurar esses componentes durante esta fase. O histórico antigo permanece apenas para rastreabilidade.

## Regras imutáveis

- Nunca editar `data/` manualmente nem corrigir resultados históricos para fazer testes passarem.
- Não executar rotinas que escrevem nos bancos simultaneamente no celular e no GitHub.
- Não substituir silenciosamente o renderer oficial por um legado.
- Não declarar um painel atualizado sem conferir commit, manifesto, hash e conteúdo.
- Comparações entre grupos são estritamente pareadas: exatamente dois grupos.
- Contrato semântico: G1–G5 são posições individuais; X5 é o agregado dos cinco prêmios. No ledger V1 legado, target=G5 significa agregado e deve ser apresentado como X5; nunca reinterpretar como quinto prêmio.
- Não confundir frequência observada, probabilidade teórica, associação e previsão.
- Não expor tokens, senhas, IDs privados ou URLs secretas.
- Nenhum merge automático; aguardar aprovação humana.

## Antes de encerrar uma rodada

Rodar sintaxe, testes e geração/validação do painel e documentos; conferir diff, branch, commit e checks; atualizar CHANGELOG, PENDENCIAS, DIARIO_OPERACIONAL e esta passagem. Distinguir claramente o que foi testado do que não foi.


## Decisão vigente — Telegram suspenso temporariamente

O titular suspendeu a integração Telegram após falhas recorrentes. A operação atual é exclusivamente Termux, GitHub Actions e ChatGPT. Não recriar comandos, bot, poller, dispatcher, callbacks ou envio de arquivos durante esta fase. A reimplementação dependerá de autorização expressa, branch/PR próprio e homologação ponta a ponta.

Preservar as referências para a futura equipe/IA: API base `https://api.telegram.org`; variável de override `PTRIO_TG_API`; métodos/endpoints `sendMessage`, `sendDocument`, `sendPhoto`, `getUpdates`, `setMyCommands`, `answerCallbackQuery`, `editMessageMedia`; nomes históricos de segredos `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` e variáveis de ambiente `TG_TOKEN`, `TG_CHAT`, `TG_CMD`; caminhos locais históricos `~/.ptrio_tg.env` e `~/.ptrio_segredos/telegram.json`.

Os valores reais de credenciais não devem aparecer na passagem, no repositório, em logs ou no chat. Mantê-los no armazenamento seguro onde já estão; não apagar nem rotacionar nesta etapa. O documento `docs/REFERENCIA_MENSAGERIA_SUSPENSA.md` concentra os endereços, nomes e parâmetros de referência sem armazenar segredos.


## Estado de implementação — PR #49

Branch: `fix/palpites-posicionais-filtros-cronologia-20261222`  
PR: https://github.com/Lorrainfp/PTRIO-ORBIT/pull/49  
Commit homologado pela CI: `a03a0f15a1a4b835c824cccccaad3a965f938cd2`.

PR Check, testes forenses e documentos CI passaram. O benchmark X5 em cópia somente leitura do banco oficial processou 125 sorteios e inseriu 3.390 previsões em 1,355 s; verificação OK. SHA-256 do banco oficial preservado: `f6ffea2fb6e7e7724eecd76c93cd047f5209a73bb8b2ad42ee21c9cff26a12d8`.

**Não fazer merge sem autorização do titular.** PR permanece draft. O Termux só deve atualizar para a versão nova depois da integração aprovada e da rotina automática ter gravado `data/lab/x5_replay.db` no branch principal. Depois, `git pull --ff-only origin main` e `bash orbit/menu.sh`.

Limites que continuam explícitos: a taxa usada para escolher as três estratégias é exploratória e calculada na própria amostra histórica; não equivale a desempenho fora da amostra. O verificador X5 confere cadeia/payload/corte/pontuação, mas ainda não reexecuta independentemente o algoritmo de cada previsão histórica. Telegram segue suspenso temporariamente; referências e nomes de segredos estão em `docs/REFERENCIA_MENSAGERIA_SUSPENSA.md`, sem valores secretos.


## Reconstrução semântica, gráfico e indicador duplo — branch atual

Branch atual: feat/calendario-historico-cobertura-premios-20261222; PR #51 aberta, sem merge. A PR #50 foi incorporada à branch da PR #49, não à main. Foram corrigidos os rótulos visíveis que ainda mostravam IDs internos; a interface usa somente 1º prêmio, 2º prêmio, 3º prêmio, 4º prêmio, 5º prêmio e 1º ao 5º.

O ranking estático foi substituído, no ponto do gráfico azul do painel, por barras azuis filtráveis. Cada grupo tem seta independente (↑/→/↓) calculada pela primeira e última quarta parte da curva móvel completa, com mínimo de 30 sorteios para direção. Ao lado aparece o indicador separado 🔴 ON / ⚪ OFF. Todos os filtros — prêmio, janela, horários, dias da semana, dias do mês e intervalo cronológico percentual 0–100 — recalculam barras, seta, atraso, sequência, momentum, aceleração, volatilidade e indicador no mesmo recorte.

O indicador de ocorrência foi implementado com walk-forward sem vazamento temporal. O modelo combinado usa 50% taxa cumulativa, 30% média de 50 e 20% janela recente. É comparado contra chance, cumulativa, média, recente, atraso, momentum, aceleração, volatilidade e persistência, com bootstrap em blocos de cinco sorteios. ON exige pelo menos 50 previsões fora da amostra, 8 ocorrências, 8 ausências, melhora estatística contra todas as referências e probabilidade atual acima da base em mais de 1 p.p. Atraso e demais fatores alternativos não acendem o sinal isoladamente. O código ainda depende de validação no banco real do Termux; não afirmar desempenho preditivo antes dessa execução.

O pacote 0048 calcula uniformidade separadamente para G1–G5 e X5. O banco V1 permanece intacto: o significado legado target=G5 é o agregado dos cinco prêmios, e os consumidores adaptam esse G5 legado para X5. Não reinterpretar registros históricos V1 como quinto prêmio.

## Calendário histórico e investigação de grupo zero — branch de revisão

Branch: `feat/calendario-historico-cobertura-premios-20261222`, criada sobre o HEAD da PR #49 depois da incorporação da PR #50 à branch de revisão. O módulo `orbit/calendario_historico.py` consulta o intervalo MIN/MAX de `observations`, baixa/cacheia páginas mensais e páginas diárias do arquivo histórico do Rio, identifica extrações pela presença do 1º prêmio na matriz mensal e, para grupo zero, consulta a página diária que contém as posições 1º a 5º. A cobertura lê todas as linhas de `observations` e detecta posições ausentes, inválidas, duplicadas (inclusive idênticas) e extras fora de 1º a 5º. `orbit/painel_calendario.py` apresenta JSON, hashes e referências no painel único; `orbit/painel_inst.py` integra a seção.

Execução Termux na raiz: `python3 orbit/calendario_historico.py --root .` e depois `python3 orbit/dashboard.py . site`. Para rebaixar todas as páginas mensais: acrescentar `--refresh`. Relatórios: `site/calendario_historico.json` e `.csv`; cache: `reports/calendario_referencia/`. Tudo fora de `data/`.

Estados: `COMPLETE_5_PRIZES`, `INCOMPLETE_OR_CONFLICT`, `MISSING_DRAW`, `UNEXPECTED_OBSERVED`, `NO_DRAW_IN_REFERENCE`, `UNVERIFIED_REFERENCE`. Dia sem extração na referência não é contado como sorteio perdido; não se infere feriado sem comunicado. A Federal só informa exceção de calendário e permanece fora das extrações próprias PT-RIO. PTN de sábado normaliza para `19:00`.

O relatório de grupo zero consulta observações inválidas e `rejected_rows`, deriva o grupo a partir da milhar e cruza cada linha com a página diária do mesmo horário/posição. A milhar `0000` é válida e deriva para o grupo 25 (Vaca). A própria página diária também é validada: o grupo publicado precisa corresponder à milhar. Um registro `0000-0` só vira placeholder_candidate se a página diária reconhecer a apuração, mas não publicar resultado naquela posição; se a página mostrar `0000/25`, classifica divergência confirmada. Se a página não puder ser consultada ou não confirmar o horário, fica ambíguo/não verificado, nunca presumido placeholder. Não preencher, corrigir ou apagar dados automaticamente. A fonte externa é referência independente, não confirmação oficial da banca.

Ainda pendente: executar no banco real do Termux, revisar warnings/meses sem referência, validar as 30 linhas antigas e fechar causa de cada zero; não declarar homologado antes disso. Nenhum arquivo em `data/` foi alterado nesta branch.


## Revisão adicional de rótulos e indicadores — 22/12/2026

A auditoria visual estática identificou rótulos remanescentes com IDs internos G1–G5/X5 em algumas tabelas/seletores da PR #50. Foram corrigidos em `orbit/painel_inst.py` e `orbit/pacote_0048.py`: os nomes visíveis agora seguem exclusivamente a convenção ordinal aprovada (1º prêmio, 2º prêmio, 3º prêmio, 4º prêmio, 5º prêmio, 1º ao 5º). Os IDs continuam apenas internos.

Especificação do titular para a análise dupla:
1. Seta da curva: ↑, → ou ↓; descreve a direção da curva de frequência no histórico selecionado.
2. Indicador de ocorrência separado: ligado/desligado, visualizado por bolinha vermelha quando a evidência temporal demonstrar vantagem contra referências. Não usar atraso isolado como sinal. Uma curva pode ficar estável e o indicador de ocorrência ser ligado, se os testes sustentarem essa conclusão.

Os dois sinais estão implementados na interface e na lógica de validação, mas ainda não foram homologados com o histórico real local. Até a execução do Termux e a análise dos relatórios, o indicador deve permanecer OFF quando não cumprir os critérios. Não declarar desempenho preditivo antes da validação temporal real.


## Correção estatística complementar — indicador de ocorrência

O walk-forward compara o modelo combinado (50% taxa cumulativa, 30% média de 50, 20% janela recente) contra nove referências: chance uniforme, cumulativa, média de 50, recente, atraso, momentum, aceleração, volatilidade e persistência. Usa bootstrap em blocos contíguos de cinco sorteios (800 reamostragens) e correção Benjamini–Hochberg FDR de 5% entre todos os 25 grupos do alvo/recorte selecionado. Grupos sem amostra suficiente entram como p=1 na correção, não são retirados do conjunto. O ON exige também 50 previsões OOS, 8 hits, 8 misses e aumento estimado acima da base em mais de 1 p.p. O código do painel executa a correção conjunta; a função Python de referência não devolve ON sem receber q-values FDR.

A correção FDR é por alvo e recorte atualmente selecionados. Ela não corrige a exploração repetida de muitos intervalos/filtros; resultados de recortes escolhidos após inspeção continuam exploratórios. O painel exibe q máximo por grupo para transparência. O teste de CI também verifica sintaxe JavaScript do gráfico quando Node está disponível.


## Continuidade de todas as frentes

Consultar `docs/CONTINUIDADE_ORBIT.md` antes de alterar qualquer módulo: ele consolida o estado das PRs #23, #27, #28, #32, #35, #36 e #49–#51, separa o que foi portado do que permanece pendente e registra a suspensão do Telegram. A issue #46 é o backlog canônico P0/P1.
