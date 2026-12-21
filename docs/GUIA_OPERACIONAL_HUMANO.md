# Guia operacional humano — PT-RIO ORBIT

## 1. Para que serve

O ORBIT organiza coleta, evidência, análise, previsão experimental e comunicação. O objetivo do painel é permitir que uma pessoa:
- entenda o que foi coletado e quando;
- veja resultados e palpites sem misturá-los;
- filtre e explore períodos, posições, bancas e grupos;
- confira a base estatística e os denominadores;
- identifique falhas, lacunas e pendências;
- recupere a história de uma alteração ou execução.

O sistema não transforma frequência em certeza, não garante acerto e não recomenda apostas.

## 2. Mapa de diretórios

| Caminho | Papel | Como tratar |
|---|---|---|
| data/raw_in/ | Capturas originais por fonte e data | Evidência bruta; preservar |
| data/store/ | Observações, fontes, parsers e raws por hash | Livro de resultados; consultas em somente leitura |
| data/lab/ | Previsões, outcomes, eventos e métricas | Livro do laboratório; consultas em somente leitura |
| runtime/ | Coleta, parser, calendário e regras do motor | Código central; conferir SHA-256 |
| orbit/ | Interfaces, painel, relatórios, Telegram, auditorias e testes | Adaptadores e ferramentas |
| .github/workflows/ | Agenda, execução, CI e publicação de artefatos | Validar YAML e permissões |
| docs/ | Arquitetura, inventário e manuais | Documentação institucional |
| site/ | HTML, PDF, PNG, JSON e ZIP gerados | Saída regenerável, não fonte histórica |

## 3. Caminho dos dados até a tela

1. O coletor em runtime/ obtém páginas e grava capturas em data/raw_in/.
2. Parsers e ingestão normalizam observações em data/store/data.db, preservando arquivos brutos e hashes.
3. O laboratório grava previsões e avaliações em data/lab/lab.db.
4. orbit/dashboard.py lê os bancos e prepara os indicadores.
5. orbit/painel_inst.py monta o HTML institucional em site/index.html.
6. orbit/artefatos_telegram.py gera, valida e empacota os documentos.
7. Telegram entrega os arquivos e GitHub Actions mantém a execução rastreável por commit e run.

O painel, o PDF e os relatórios são consumidores; não devem corrigir o histórico durante a renderização.

## 4. Como explorar o painel

### Hoje
- Resultados observados são exibidos separados dos palpites.
- Um resultado parcial mostra posições ausentes como “—”, nunca como zero.
- Palpite sem outcome permanece aguardando; não é erro.

### Top Shot e rankings
- Top Shot é uma classificação descritiva da janela selecionada.
- Rankings por posição usam denominador de sorteios completos daquela posição.
- G5 agregado conta as cinco posições e usa cinco vezes o número de sorteios como denominador.
- Empates devem ser estáveis e visíveis; não confundir ranking com previsão.

### Explorador de dados
- Selecione 20, 50, 107 ou todo o histórico.
- Escolha 1º a 5º prêmio ou G5 agregado.
- Pesquise pelo número ou nome do grupo e altere a ordenação.
- O painel informa quantidade de sorteios, observações e período usados.
- Alterar filtros só muda a visualização; não modifica bancos nem previsões.

### Resultados por banca
- Filtros de banca, data, dia da semana, dia do mês e prêmio são locais ao bloco de resultados.
- Eles não alteram automaticamente H1, Top Shot, propagação ou o livro de previsões.
- Uma fonte única é alerta de cobertura sem conferência independente, não prova de resultado errado.

### Comparador e propagação
- Comparações são estritamente pareadas: dois grupos por análise.
- G1 usa o primeiro prêmio como referência; G5 considera qualquer uma das cinco posições.
- O mapa de propagação é hipótese exploratória baseada no histórico; associação não prova causalidade.

### H1
- A curva azul mostra a taxa acumulada de acertos.
- A curva vermelha tracejada mostra -log10(p) no segundo eixo.
- Linha de acaso e limiar estatístico são referências, não metas de aposta.
- A decisão formal da hipótese só deve ocorrer no tamanho amostral pré-registrado.

## 5. Logs e evidências

| Arquivo/sistema | O que registra | Como interpretar |
|---|---|---|
| data/runs.jsonl | Modo, timestamp, código de retorno e duração de cada rotina | rc=0 indica que o script terminou sem erro global |
| data/raw_in/COLETA_AUTOMATICA/COLETA_LOG.jsonl | Tentativa por fonte, data consultada, resultado, bytes e SHA-256 | salvo é sucesso daquela fonte; robots.txt indisponível ou pulado não é sucesso |
| GitHub Actions | Execução, passos, logs e artefatos | Conferir passos individuais; um job verde pode tolerar falhas não críticas |
| runtime/SHA256SUMS | Hash esperado dos módulos do motor | Divergência exige investigar antes de executar |
| site/manifesto_artefatos.json | Commit, hashes de fontes e artefatos | check reprova se código, bancos ou artefatos mudaram |

Os JSONL são registros append-only. Não apagar nem reescrever linhas antigas para “limpar” alertas. Corrigir por nova entrada e manter a trilha de auditoria.

## 6. Dossiês e documentos de governança

- README.md: apresentação e mapa de entrada do projeto.
- LEIAME.md: instruções rápidas de uso.
- ESTADO.md: fotografia da última rotina; pode ficar desatualizado entre execuções.
- PENDENCIAS.md: fila de trabalho, evidências e critérios de encerramento.
- CHANGELOG.md: mudanças versionadas por rodada.
- DIARIO_OPERACIONAL.md: observações, decisões, testes e evidências cronológicas.
- PROTOCOLO.md: revezamento operacional.
- PROTOCOLO_IA.md: regras de colaboração e auditoria entre IAs.
- PASSAGEM_IA.md: arquitetura e contexto para continuidade.
- docs/ARQUITETURA_INTEGRADA.md: contrato técnico entre as camadas.
- docs/INVENTARIO_ESTRUTURA.md: responsabilidade dos diretórios e módulos.

Uma investigação não encerra uma pendência. O estado só deve ser RESOLVIDA quando a correção tiver teste reproduzível e evidência.

## 7. Comandos e ferramentas

- Termux: bash orbit/menu.sh
- Leitura textual: python3 orbit/tela.py
- Central Telegram: /orbit
- Diagnóstico integrado: /integracao
- Verificação de artefatos: /verificar
- Regeneração de documentos: /documentos
- Lista de pendências: python3 orbit/pendencias.py listar
- Checagem estática e regressões: python3 orbit/ci_check.py .

O catálogo oficial de ações do Telegram está em orbit/catalogo_comandos.py e docs/CATALOGO_TELEGRAM.md.

## 8. Segurança e continuidade

1. Manter um único escritor do livro de dados: a nuvem quando ORBIT_ATIVO está ligado.
2. Usar Termux para leitura, menus e comandos compatíveis; não executar coleta/gravação paralela.
3. Nunca colocar tokens, senhas, IDs privados ou URLs secretas em código, logs, HTML, PDF ou commits.
4. Preservar data/, raws, bancos, logs e histórico de governança.
5. Não remover arquivo sem pesquisar imports, subprocessos, workflows, comandos Telegram, Termux e documentação.
6. Alterar runtime/ exige atualizar e conferir runtime/SHA256SUMS.
7. Toda mudança deve ser feita em branch/PR, com testes; não fazer merge automático.
8. Depois do merge, verificar uma execução real, os artefatos publicados e a confirmação de entrega no Telegram.

## 9. O que ainda depende de confirmação

Consulte sempre os itens atuais de PENDENCIAS.md. Não copie contagens ou horários antigos deste guia para decidir se a operação está saudável. A agenda oficial está em .github/workflows/orbit.yml; o GitHub pode atrasar ou pular execuções agendadas.
