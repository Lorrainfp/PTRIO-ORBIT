# Dossiê do estudo do painel PT-RIO ORBIT — complemento 0049

> **Estado operacional atual (22/12/2026):** referências a Telegram neste dossiê são registros históricos. A integração foi retirada; o fluxo ativo é Termux + GitHub Actions. Bancos e evidências históricas foram preservados.

**Data de referência do material reconstruído: 21/12/2026.** Painel em teste, não homologado. Uso em pesquisa; não é recomendação de aposta.

## 1. Escopo e limite da evidência

Este dossiê consolida o estudo reconstruído a partir do PDF e descreve as cinco ferramentas incorporadas ao painel institucional. Os números históricos abaixo são transcrição/recálculo sobre a cópia reconstruída do PDF, não uma auditoria independente dos bancos atuais. Divergências, backtest e dados brutos não estavam integralmente disponíveis nessa cópia. O painel agora recalcula cobertura, rastreabilidade, estabilidade e sobreposição diretamente dos bancos presentes em cada execução.

## 2. Evolução resumida

| Rodada | Alteração registrada |
|---|---|
| 0039 | Acaso do G5 corrigido para 47,2% sob hipótese de cinco resultados independentes: 1 − (22/25)^5. |
| 0040 | Documento HTML do sistema; posteriormente substituído pelo PDF do comando sistema. |
| 0041 | Painel institucional com KPIs, IC de Wilson, comparação com acaso, curvas, resultados, palpites e integridade do código. |
| 0042 | Cobertura por hora corrigida e PDF do sistema. |
| 0044 | /sistema no Telegram; corrigida a leitura local de configuração do bot. |
| 0045 | PDF de passagem de serviço e conferência de hashes. |
| 0046 | Nuvem passou a gerar o painel institucional atual; seções recolhíveis e limpeza documentada. |
| 0047 | Melhorias de impressão/PDF. |
| 0048 | Saúde da rotina, frescor das fontes, lacunas candidatas, uniformidade e CSV. |
| 0049 | Comparação pareada, reconciliação de horários/estados e este complemento de estudo do painel. |

## 3. Inventário das cinco ferramentas novas

1. **Rastreabilidade:** versão Git e dois selos SHA-256 curtos, um para resultados limpos e outro para previsões LIVE com outcomes.
2. **Projeção da H1:** estima datas para a meta usando o ritmo de avaliações observadas e um teto baseado nos sorteios completos por dia com coleta. São cenários descritivos, não prazos garantidos.
3. **Qualidade/cobertura:** período com sorteios completos, dias cobertos, lacunas candidatas, idade do último dia, fonte única, divergências ativas e quarentena.
4. **Estabilidade:** quantos conjuntos distintos cada estratégia produziu e quantas mudanças ocorreram entre previsões consecutivas.
5. **Sobreposição:** índice Jaccard médio entre pares de estratégias no mesmo slot/alvo. Cada linha é uma comparação de exatamente duas estratégias.

Todas as consultas aos bancos são abertas em modo somente leitura. Nenhuma rotina deste complemento altera data/, runtime/, previsões, outcomes, cron, tokens ou entrega Telegram.

## 4. Achados reportados na reconstrução do PDF

Os seguintes valores vieram da cópia reconstruída e precisam ser conferidos contra os bancos atuais antes de serem tratados como estado de produção:

- H1 (gap_v1, G1): 2 acertos em 25 avaliações (8,0%), contra referência de acaso de 12%; p reportado 0,820.
- Cobertura: 116 sorteios completos em 50 dias de período (01/11 a 20/12); 23 dias com algum sorteio completo.
- Lacunas candidatas: 02/11 a 14/11 e 26/11 a 09/12.
- Fonte JB_PREMIADO: registros reportados entre 16/11 e 25/11; situação descrita como parada há 26 dias na data do relatório.
- Uniformidade reportada: G1 p=0,66 (n=116); G5 agregado p=0,27 (n=580). Compatibilidade com uniformidade não prova aleatoriedade nem capacidade de previsão.
- Palpites LIVE reportados: 280 previsões, 28 slots x 10 combinações; 25 avaliados e 30 pendentes em três slots. A coorte H1 é definida pela formalização da hipótese; previsões anteriores ao registro não entram no n confirmatório.
- Estabilidade reportada: freq_all G1 manteve um conjunto em 28 slots; gap_v1 G1 variou em 4 conjuntos; repeat_prev em 6; random em 28.
- Sobreposição reportada: freq_all × repeat_prev (G1) 59%; freq_all × freq_recent20 (G5) 49%.
- Maior taxa reportada em G5: 60%; p bruto 0,140 e ajustado 1. Nenhuma combinação foi distinguida do acaso no material reconstruído.
- Projeção reportada para n=250: 12/03/2027 no ritmo observado de 2,8 avaliações/dia; 04/02/2027 no teto de 5,0/dia.
- Custo estimado no relatório: aproximadamente 53 execuções/dia e 1.600 minutos/mês em um limite gratuito de 2.000 minutos. Não é medição de faturamento; deve ser validado pelo histórico de uso do Actions.

## 5. Interpretação estatística

- Para G1 com três grupos, a referência nominal é 3/25 = 12%.
- Para G5, 47,2% corresponde a cinco prêmios tratados como eventos independentes. Se os cinco grupos forem sempre distintos, a probabilidade de ao menos um acerto é 50,4%. A referência deve acompanhar a regra real do sorteio.
- IC, p-valores e correções não eliminam dependência temporal nem estratégias que repetem os mesmos grupos.
- A sobreposição Jaccard descreve semelhança entre palpites; não mede vantagem preditiva.
- A projeção da H1 depende da taxa de avaliações concluídas. O teto supõe que todo sorteio completo seja avaliado; não deve ser apresentado como previsão de calendário.

## 6. Pendências e verificações necessárias

1. Conferir nos bancos atuais a cobertura e as lacunas históricas.
2. Investigar cobertura por fonte e divergências; não confundir linhas históricas isoladas em quarentena com divergências ainda ativas.
3. Reconciliar palpites sem outcome segundo o calendário e a coorte da H1; não preencher resultados manualmente.
4. Validar os horários especiais e a coleta após cada execução.
5. Confirmar envio real do painel/PDF no Telegram; um artefato de GitHub Actions não comprova recebimento no chat.
6. Medir minutos faturáveis pelo histórico do Actions antes de reduzir cron.
7. Revogar credenciais que tenham sido expostas e manter tokens fora de conversas, arquivos e logs.

## 7. Como testar o complemento

Comando de teste: python3 -m unittest orbit.test_painel_estudo -v

A CI também executa os testes existentes do pacote 0048 e as regressões do repositório. Para gerar o painel institucional:

python3 orbit/dashboard.py . site

O painel deve ser gerado sobre os bancos reais da cópia de trabalho. A geração HTML não comprova envio pelo Telegram nem homologação de produção.


## 8. Integração visual e três documentos

A arquitetura mantém um único painel web oficial em `site/index.html`. A crítica técnica (`site/critica.html`) e a auditoria forense (`site/forense.html`) são relatórios complementares, não cópias concorrentes do overview. Os três usam agora o tema compartilhado de `orbit/painel_tema.py`: largura máxima, cabeçalho, cores claras/escuras, cartões, tabelas, espaçamento e comportamento móvel. O estudo 0049 e as ferramentas 0048 continuam dentro do overview institucional. O PDF do sistema incorpora o conteúdo dos três HTMLs; o ZIP integral inclui também este dossiê, a passagem IA e o changelog.

A consistência visual é verificada por teste estrutural automatizado; recomenda-se ainda abrir os três HTMLs no celular após gerar para revisão visual humana, pois teste de CSS não substitui inspeção de renderização.


## Complemento 0050 — prêmios posicionais, palpites diários e filtros de cronologia

A evolução atual deve ser lida junto da passagem `PASSAGEM_IA.md` e do contrato `docs/ARQUITETURA_INTEGRADA.md`.

- Alvos posicionais independentes: G1 (1º prêmio), G2 (2º), G3 (3º), G4 (4º), G5 (5º). X5 é o agregado de qualquer grupo nos cinco prêmios; não confundir G5 posicional com X5 agregado.
- Na seção de palpites de hoje, cada horário apresenta até três estratégias não aleatórias para cada alvo disponível. G1 e X5 preservam o ledger LIVE legado; G2–G5 são produzidos pelo replay walk-forward integrado. Só exibir previsões registradas; ausência de previsão deve permanecer explícita.
- A seção de concorrência entre bichos é estritamente pareada: um grupo A contra um único grupo B por linha/análise.
- Filtros da concorrência: posições dos prêmios (1º a 5º), horários/apurações com dados reais, dias da semana e dias do mês.
- “Bancas” não é dimensão válida do filtro: o que o usuário chama de bancas são os horários/apurações. Não exibir opções vazias como “PT-RIO”.
- Remover “Até o sorteio (data, horário e banca)”. O histórico passa a ter dois limites percentuais cronológicos (início e fim), ambos de 0% a 100%; exemplo 20%–100% representa a série filtrada do ponto de 20% até o registro mais recente.
- Limite de até três horários selecionados simultaneamente. Dias da semana devem aparecer por extenso; dias do mês em grade 01–31 com ações Todos/Limpar.
- Os filtros são aplicados primeiro; o intervalo percentual é calculado sobre a série cronológica que sobrou. 0%–100% significa todo o histórico filtrado.
- Nenhuma alteração em `data/` deve ocorrer neste PR; painel e replay leem dados em modo somente leitura, exceto a rotina de atualização própria do sistema.

## Estado da mensageria

Telegram está suspenso temporariamente. A referência de endereços, nomes de credenciais e parâmetros fica em `docs/REFERENCIA_MENSAGERIA_SUSPENSA.md`; nenhum valor secreto deve ser copiado para o dossiê. Não reativar sem nova autorização.


## Homologação técnica — PR #49 (22/12/2026)

- CI PR Check, testes forenses e documentos CI passaram no commit `a03a0f15a1a4b835c824cccccaad3a965f938cd2`.
- Testes de painel cobrem G1–G5/X5, exatamente três estratégias por alvo/horário quando disponíveis, filtros de posição/horário/semana/dia do mês, intervalo percentual cronológico e ausência de banca/corte por data.
- Replay X5 em snapshot somente leitura do banco oficial: 125 sorteios completos, 3.390 previsões posicionais, 1,355 s, verificação OK.
- SHA-256 do banco original antes/depois: `f6ffea2fb6e7e7724eecd76c93cd047f5209a73bb8b2ad42ee21c9cff26a12d8`. Nenhum arquivo em `data/` foi alterado.
- O verificador agora confere os payloads persistidos com a cadeia, o snapshot, os prefixos temporais, o corte e o resultado/acerto. Um teste altera o payload sem atualizar a cadeia e comprova que a verificação detecta.
- Limites: o replay histórico considera sorteios completos e inequívocos, sem política retroativa de calendário por apuração; a reexecução independente de cada algoritmo de previsão e a seleção temporal fora da amostra ainda exigem avaliação.
- PR #49 permanece aberto em draft; não houve merge. O painel só aparecerá na `main` após aprovação e integração.
