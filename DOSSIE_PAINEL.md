# Dossiê do estudo do painel PT-RIO ORBIT — complemento 0049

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

A arquitetura mantém um único painel web oficial em `site/index.html`. A crítica técnica (`site/critica.html`) e a auditoria forense (`site/forense.html`) são relatórios complementares, não cópias concorrentes do overview. Os três usam agora o tema compartilhado de `orbit/painel_tema.py`: largura máxima, cabeçalho, cores claras/escuras, cartões, tabelas, espaçamento e comportamento móvel. O estudo 0049 e as ferramentas 0048 continuam dentro do overview institucional. O PDF do sistema incorpora o conteúdo dos três HTMLs. Dossiê, passagem IA e changelog são entregues como documentos separados; o fluxo Telegram não cria nem envia ZIP.

A consistência visual é verificada por teste estrutural automatizado; recomenda-se ainda abrir os três HTMLs no celular após gerar para revisão visual humana, pois teste de CSS não substitui inspeção de renderização.


## 9. Entrega Telegram sem compactação

A árvore pública é /orbit e as categorias/arquivos são gerados a partir de orbit/catalogo_comandos.py. O mesmo catálogo é consumido pelo bot na nuvem e pelo poller do Termux. A ação de entrega completa envia cada PDF, HTML, JSON, TXT, Markdown e PNG individualmente. PNGs usam envio de foto; os demais formatos seguem como documento. O script orbit/telegram_termux.py permite gerar, validar, listar a árvore e enviar os arquivos localmente. /pacote, /zip e /tudo ficam apenas como aliases antigos para a entrega individual; nenhum ZIP é gerado pelo fluxo documental.
