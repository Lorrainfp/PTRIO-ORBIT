# Redesign da Central — PT-RIO ORBIT + Motor

**Data:** 23/12/2026  
**Escopo desta branch:** primeira etapa de UX; nenhuma alteração em bancos, fontes, resultados, algoritmos ou critérios de apuração.

## Princípio de produto

Uma única experiência para públicos diferentes. O ORBIT é a central de acompanhamento; o Motor é a camada de investigação e cálculo acessada dentro da mesma central. Não criar dois painéis concorrentes nem duplicar a navegação, os filtros ou os indicadores.

O essencial permanece claro no primeiro olhar. Os detalhes estatísticos e forenses aparecem sob demanda.

## Integração dos dois componentes

- **PT-RIO ORBIT:** página institucional única, gerada por `orbit/dashboard.py` e `orbit/painel_inst.py`.
- **Motor:** permanece como módulo integrado do painel (relações A×B, janela temporal, recortes, calendário e estratégias). O painel explica o resultado e oferece acesso aos detalhes do Motor.
- **Termux:** continua sendo uma entrada operacional para gerar/abrir a mesma página oficial (`bash orbit/menu.sh`, opção 1); não deve criar uma versão visual paralela.
- **Contrato comum:** origem, horário, apuração, universo, amostra e estado devem ter a mesma nomenclatura no painel e nas saídas operacionais. Não reativar integrações antigas de mensageria nem criar um segundo painel de chat.

## Etapa 1 implementada nesta branch

1. **Linha do tempo de atualização (primeira melhoria compartilhada)**
   - Mostra tentativa de coleta, retorno/captura da fonte, último resultado completo no banco, cálculo estatístico, geração do HTML e publicação externa em linhas separadas.
   - Usa timestamps do log operacional quando disponíveis; ausência de registro aparece como “não registrado”.
   - O banco legado não possui timestamp confiável de persistência do resultado; a interface mostra data/hora do evento e explica essa limitação.
   - Publicação externa permanece “não verificada” porque a geração do HTML não comprova deploy.
   - A captura de uma página não é tratada como confirmação do sorteio.
2. **Estados independentes na primeira tela**
   - Dados observados: último resultado completo encontrado no banco, idade disponível e integridade dos arquivos do Motor.
   - Painel: horário em que o HTML foi gerado; publicação externa explicitamente indicada como não verificada por esta execução.
   - Estatísticas: H1 em avaliação e tamanho da amostra; cálculo gerado nesta execução não é apresentado como desempenho validado.
2. **Leitura confortável (A+)**
   - Preferência persistida no navegador via localStorage.
   - Amplia tipografia, espaçamento e controles sem ocultar recursos.
   - Estado acessível por `aria-pressed`; botão identificado por texto.
3. **Alvos de interação**
   - Controles principais com altura mínima de 44 CSS px.
   - Respeito a `prefers-reduced-motion`.
4. **Preservação**
   - Nenhum arquivo em `data/` alterado.
   - Nenhuma consulta, cálculo, janela temporal ou regra do Motor alterada.

## Melhorias recomendadas para as próximas etapas

### Etapa 2 — navegação de quatro áreas + Mais
- Início: estado do sistema, resultado recente, agenda e palpites do dia.
- Resultados: histórico por data, horário, apuração e origem.
- Análises: frequências, relações pareadas, tendências e desempenho.
- Inteligência: estratégias, modelos e avaliações do Motor.
- Mais: sistema, auditoria, integridade, documentos e configurações.
- Manter a área operacional diária sempre acessível; não esconder palpites de hoje em uma gaveta.

### Etapa 3 — filtros claros
- Período, universo e horário primeiro; filtros especializados recolhidos.
- Mostrar filtros ativos como etiquetas removíveis e oferecer “Limpar filtros”.
- Aplicar filtros somente após ação explícita; manter botão “Aplicar”.
- Filtros de um módulo não devem alterar silenciosamente outro módulo.
- Regular e Federal podem aparecer numa visão operacional conjunta, mas comparações e estatísticas permanecem identificadas e isoladas por universo.

### Etapa 4 — estatística explicável
- Cartões de acertos, erros, amostra e taxa, sempre com período e universo.
- Sem amostra mínima ou sem avaliação concluída: “— Dados insuficientes”.
- Exibir taxa, baseline de acaso, intervalo de confiança e método de avaliação em conjunto.
- Comparações entre estratégias devem ser pareadas e mostrar o tamanho da amostra.
- Separar LIVE, BACKTEST, observação histórica e resultado confirmado.
- Não transformar frequência ou associação em promessa de previsão.

### Etapa 5 — identidade visual e leitura
- Paleta neutra; verde/âmbar/vermelho sempre acompanhados de texto.
- Modo escuro respeitando preferência do sistema e alternância manual.
- Contraste WCAG 2.2, foco de teclado visível, rótulos textuais e tabelas acessíveis.
- Alvos gerais nunca abaixo de 24×24 CSS px; controles principais de 44×44 CSS px.
- Animações discretas e desativadas/reduzidas quando o sistema pedir.

### Melhorias adicionais de produto
- **Linha do tempo de atualização:** mostrar tentativa de coleta, retorno da fonte, resultado persistido e publicação em momentos separados.
- **Cartão de proveniência:** cada resultado abre fonte, data/hora da captura, SHA-256 e situação de validação.
- **Agenda contextual:** próximo horário derivado do calendário aplicável ao universo; exceções e horários conflitantes ficam explícitos.
- **Explicação ao lado do gráfico:** cada visualização deve responder “o que estou vendo?” e “qual é o tamanho da amostra?”.
- **Busca universal:** localizar data, horário, grupo, apuração, estratégia ou fonte sem navegar por várias telas.
- **Compartilhamento seguro:** exportar uma visão com filtros e carimbo de geração, preservando a origem e sem transformar previsão em resultado.
- **Estados vazios úteis:** dizer o que falta (amostra, horário, fonte ou homologação) e como consultar a evidência, em vez de exibir gráfico vazio.
- **Teste de usabilidade:** medir conclusão sem ajuda, tempo por tarefa, erros de interpretação e legibilidade em tela de 360–430 CSS px.

## Travas de integridade

- O painel só informa “publicado” quando houver evidência de publicação obtida do processo de deploy; gerar HTML não comprova deploy.
- A coleta só é chamada de atualizada quando a tentativa e o dado persistido tiverem timestamps verificáveis.
- A estatística só é chamada de atualizada quando o cálculo identificar a versão dos dados e os parâmetros usados.
- Nenhum status pode ser inferido apenas pela cor.
- O Motor continua sendo a fonte dos cálculos; a camada visual não reimplementa métricas.
- Não editar históricos ou capturas para facilitar a apresentação.
- Nenhum merge automático: a branch e o PR devem ser revisados antes da integração.

## Verificação pendente

Esta branch contém a implementação de UX da primeira etapa. O resultado ainda depende de CI, testes de renderização e inspeção visual do HTML gerado em celular e desktop. Até a publicação ser verificada por um deploy, a interface deve continuar exibindo “Publicação externa: não verificada”.
