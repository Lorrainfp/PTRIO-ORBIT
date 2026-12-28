# Instruções para a próxima IA — autoria do painel PT-RIO ORBIT

Você está assumindo a autoria de uma revisão de interface que já tem uma proposta parcial em uma branch, mas ainda não foi homologada nem publicada.

## Primeira regra: não recomece no escuro

Leia nesta ordem:
1. `README.md`
2. `PASSAGEM_IA.md`
3. `DOSSIE_PAINEL.md`
4. `PENDENCIAS.md`
5. `docs/REVISAO_ARQUITETURA_INTERFACE_2026-12-23.md`
6. `orbit/dashboard.py`
7. `orbit/painel_inst.py`
8. `orbit/painel_ux.py`
9. `orbit/painel_tema.py`
10. `orbit/plots.py`
11. `.github/workflows/orbit.yml` e `.github/workflows/pr-check.yml`

## Objetivo central do titular

O utilizador acompanha o painel principalmente em celular Android. O layout deve ser realmente responsivo para telas estreitas e retangulares, não uma versão desktop espremida.

A prioridade número um é a tabela principal **Palpites de hoje**. Deve mostrar em um quadro sempre visível:
- horários do dia já passados;
- horários passados aguardando resultado;
- horários futuros;
- resultados confirmados;
- estratégia, alvo e grupos previstos;
- estado claro por texto e cor.

A tabela não deve sumir quando o utilizador abre uma aba de análise. A área de histórico/conferência fica abaixo e em área própria, podendo ser expandida/recolhida por `+` / `−`. Não esconder os palpites de hoje em um acordeão.

## Janela histórica de frequência

Uma janela única com duas alças na mesma barra:
- escala 0–100%;
- limite inicial e final;
- as duas alças podem mover-se para esquerda/direita;
- não permitir cruzamento;
- datas e quantidade de eventos efetivamente selecionados visíveis;
- os filtros categóricos definem o universo cronológico antes da janela.

Não confundir com o outro módulo de coocorrência, que ainda tem controles temporais próprios e precisa de uma decisão de unificação cuidadosamente testada.

## Princípios de filtros

Não criar um filtro global artificial. Cada módulo tem um universo diferente:
- Frequência: alvo, apuração, modalidade, origem, dia da semana, dia do mês e janela temporal.
- Coocorrência: grupo A/B pareado, apuração, modalidade, origem, dia da semana, dia do mês e recorte temporal.
- Previsões: LIVE/BACKTEST, apuração, dia do mês, dia da semana, prêmio/alvo e estratégia.
- Calendário: estratégia/alvo, modo, apuração, dia da semana, semana do mês e dia do mês.
- Comparador: universo G1–G5/TODOS e exatamente dois grupos A/B.

Sempre mostrar quais filtros estão ativos, qual universo está sendo contado, o intervalo efetivo, o denominador e o tamanho da amostra. "Vazio = todos" precisa estar escrito onde for aplicável. Não assumir que PT-RIO, banca, site coletor, modalidade e apuração sejam sinônimos.

## Estados e ícones

Usar texto além de cor:
- verde = resultado confirmado e acerto;
- vermelho = resultado confirmado e erro;
- âmbar = horário passou, mas resultado ainda não está vinculado;
- azul = horário futuro;
- cinza = indisponível/sem amostra.

Setas indicam somente a tendência de posição no ranking: para cima é melhora de posição, para baixo é piora, quadrado é estabilidade, ponto neutro é amostra insuficiente. Não usar setas para sugerir chance de ganhar.

## Layout e tipografia

### Celular
- viewport 360–430 px;
- sem overflow horizontal do body;
- rolagem horizontal limitada às tabelas que realmente precisarem;
- cards 2 colunas quando legível, 1 coluna em 360px se necessário;
- filtros em uma coluna, labels sempre visíveis;
- botões e alvos de toque com pelo menos 40–44 px;
- gráficos limitados ao contêiner;
- fonte principal confortável (idealmente 14–16 px); metadados menores sem perder legibilidade;
- tabela principal com estados curtos e colunas prioritárias, evitando texto espremido;
- navegação horizontal curta, sem duplicar menu.

### Desktop
- leitura centralizada e largura controlada;
- filtros agrupados em linhas/colunas;
- tabelas com alinhamento consistente;
- não desperdiçar espaço com cartões redundantes;
- não duplicar navegação.

### Impressão/PDF
- imprimir todas as abas e seções recolhidas;
- não imprimir menus, busca e controles;
- repetir cabeçalhos de tabelas;
- evitar dividir linhas;
- evitar títulos órfãos;
- permitir tabelas longas continuarem em outra página;
- tratar iframe forense: atualmente pode ser escondido no print;
- validar A4 retrato e paisagem em navegador real.

## Arquitetura e preservação

- `orbit/dashboard.py` chama o renderer institucional e depois `painel_ux.enhance()`.
- `orbit/painel_inst.py` é o renderer oficial.
- `orbit/painel_ux.py` move blocos do DOM, cria as abas, busca e CSS de impressão.
- `site/index.html` é artefato gerado; não editar diretamente.
- bancos `data/lab/lab.db` e `data/store/data.db` devem ser lidos em modo somente leitura.
- Não alterar `data/` sem autorização expressa.
- Não restaurar Telegram nem criar integrações externas por conta própria.
- Não criar novo renderer substituto; corrigir o oficial.
- Não misturar LIVE e BACKTEST.
- Comparações de bichos sempre exatamente dois por análise.
- Não afirmar que publicou ou verificou visualmente sem evidência.

## Estado da proposta atual

Branch: `fix/arquitetura-palpites-janela-dupla-20261223`.

Alterações tentadas:
- uma janela percentual 0–100 com duas alças;
- tabela de palpites do dia separada do bloco de resultados;
- cabeçalho/KPIs e quadro de hoje fora das abas;
- CSS mobile para navegação, filtros, cards, tabelas e gráficos;
- testes estáticos para estes requisitos.

Ainda falta:
- executar PR Check e resolver eventuais falhas;
- gerar HTML com bancos reais e verificar a tabela;
- testar interações no navegador em celular e desktop;
- testar impressão A4;
- revisar se os ícones/estados são compreensíveis;
- revisar coocorrência e calendários;
- obter aprovação do titular antes de merge/publicação.

A branch é uma proposta de revisão, não uma publicação. O link público atual não recebe estas mudanças até merge e deploy bem-sucedidos.

## Entrega esperada da próxima IA

Não envie só recomendações. Primeiro apresente um diagnóstico conciso do que encontrou; depois implemente no renderer oficial, adicione testes, gere o painel real, faça screenshots em tamanhos de celular e desktop e teste a impressão. Entregue:
1. PR revisável;
2. relatório de testes;
3. screenshots mobile e desktop;
4. PDF de revisão;
5. lista de pendências reais;
6. nenhuma mudança nos dados históricos.

Se não conseguir fazer renderização real e inspeção visual, diga explicitamente. Não simule screenshot nem declare o layout aprovado por inspeção de código.
