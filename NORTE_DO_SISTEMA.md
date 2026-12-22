# PT-RIO ORBIT — de onde viemos e para onde vamos

## 1. Origem

O PT-RIO ORBIT surgiu para organizar a coleta, preservação e análise de resultados publicados por três fontes do universo PT-RIO, reduzindo consultas manuais e mantendo rastreabilidade entre o que foi capturado, interpretado, armazenado e apresentado.

O projeto evoluiu de rotinas de coleta e relatórios para um sistema com histórico persistente, parsers, validação, laboratório de hipóteses, auditoria, painel institucional, automação e interfaces de operação.

A evolução deve ser reconstruída pelos registros versionados — especialmente `CHANGELOG.md`, `DIARIO_OPERACIONAL.md`, `PENDENCIAS.md` e commits — e não por memória informal de qualquer agente.

## 2. Problema que o sistema resolve

O sistema deve responder, com evidência verificável:
- O que cada fonte publicou?
- O que foi efetivamente capturado e em qual momento?
- O conteúdo passou por validação? Houve divergência, rejeição ou quarentena?
- Quais resultados e previsões estão registrados, com qual origem e versão?
- Como as análises se comportam em períodos e amostras definidos?
- O painel, o Telegram e o Termux estão mostrando a mesma geração e o mesmo estado?

O ORBIT organiza evidências e experimentos. Não transforma frequência histórica em garantia de resultado futuro.

## 3. Objetivos permanentes

1. Preservar as capturas originais e o histórico, sem correções silenciosas.
2. Manter uma cadeia auditável: fonte → captura → parser → validação → banco → análise → painel/relatório.
3. Distinguir observação, hipótese, previsão, avaliação e resultado.
4. Medir cobertura, qualidade, atraso, divergência e falhas de execução.
5. Evitar duplicidade de comandos, painéis, pollers, catálogos e regras estatísticas.
6. Permitir que pessoas e IAs diferentes continuem o trabalho a partir de contratos documentados.
7. Garantir rollback e restauração antes de migrações destrutivas.

## 4. Destino arquitetural

O destino é um único sistema operacional, com um motor central e duas interfaces humanas: Termux e Telegram.

- **Motor:** coleta, validação, persistência, análise, previsões, auditoria, geração do painel e documentos.
- **Painel oficial:** um único HTML institucional, `site/index.html`, gerado por `orbit/dashboard.py` e `orbit/painel_inst.py`. Calendário e filtros pertencem ao próprio painel.
- **Termux:** menu operacional que chama o motor e abre automaticamente o mesmo `site/index.html`; não mantém uma segunda tela de palpites como produto paralelo.
- **Telegram:** central `/orbit`, baseada no catálogo único, que entrega o mesmo painel e os mesmos documentos gerados pelo motor.
- **GitHub Actions:** infraestrutura de execução, agendamento, validação, backup e publicação de artefatos; não é uma terceira interface humana.
- **IAs colaboradoras:** ferramentas de leitura, análise, documentação, revisão e preparação de mudanças. Não são proprietárias do livro-razão nem devem criar motores paralelos.

## 5. Dados e propriedade

O estado atual mantém dois bancos:
- `data/store/data.db`: fontes, observações, resultados e ingestão.
- `data/lab/lab.db`: previsões, avaliações e outcomes.

A arquitetura desejada é um único arquivo SQLite canônico, planejado como `data/orbit.db`, com tabelas separadas por responsabilidade. Essa migração ainda não está concluída e só deve ocorrer após backup, integridade, contagens, relações, hashes, triggers, views e restauração de teste.

Enquanto a nuvem estiver ativa, ela é a proprietária do livro-razão. O Termux trabalha como cópia local somente leitura; não criar escritores concorrentes.

## 6. Princípios científicos e de integridade

- Registrar denominador, janela, população, alvo, método e versão em cada análise.
- Separar frequência observada de probabilidade teórica.
- Corrigir múltiplas comparações quando aplicável e explicitar limitações de amostra.
- Não declarar hipótese confirmada antes do critério amostral predefinido.
- Comparações entre grupos são sempre pareadas: exatamente dois grupos.
- Não preencher resultado ausente manualmente nem reescrever histórico para melhorar métricas.
- Uma previsão sem resultado deve ter estado explícito; política de expiração/void deve ser documentada.
- Um workflow verde não prova entrega real no Telegram nem atualização do celular.

## 7. Critérios de sucesso

O sistema só pode ser considerado operacionalmente integrado quando:
1. As três fontes têm coleta e validação rastreáveis, com falhas individuais visíveis.
2. Capturas e histórico podem ser restaurados e auditados.
3. Há uma única fonte de comandos e uma única regra de despacho para Termux e Telegram.
4. Termux gera e abre o painel oficial, sem painel alternativo.
5. Telegram entrega o mesmo HTML e registra confirmação real da API.
6. Calendário, filtros e análises estão dentro do painel oficial.
7. Cada geração informa commit, timestamp e manifesto/hash coerentes.
8. A migração para um SQLite foi validada sem perda nem duplicação de registros.
9. Pendências têm dono, evidência, próxima ação e critério de encerramento.
10. Uma IA nova consegue localizar a raiz, identificar configuração e portas de integração sem receber segredos.

## 8. Roadmap por etapas

### Etapa A — Consolidar interfaces
- Fechar a central Telegram e o catálogo único.
- Fazer o Termux abrir o painel institucional oficial.
- Remover opções duplicadas do menu; manter módulos legados somente até provar que não são usados.
- Confirmar que Telegram e Termux consomem a mesma geração do painel.

### Etapa B — Contratos e governança multi-IA
- Manter `PASSAGEM_IA.md` como ponto de entrada.
- Manter `docs/CONEXAO_IA_E_AMBIENTE.md` com caminhos, nomes de variáveis, credenciais, portas lógicas e contratos.
- Manter inventário, changelog, diário e pendências coerentes com o código.
- Publicar apenas documentação aprovada em destino público separado, sem expor o repositório privado nem credenciais.

### Etapa C — Integridade dos dados
- Implementar idempotência/deduplicação de observações sem apagar registros históricos.
- Formalizar divergências, quarentena, cobertura e status de fonte.
- Definir política auditável para previsões sem outcome e slots sem sorteio.

### Etapa D — SQLite único
- Fazer inventário de todos os consumidores e esquemas.
- Criar backup verificável e plano de retorno.
- Migrar tabelas preservando IDs, relações, triggers, views, contagens e hashes.
- Atualizar todos os leitores/escritores e remover caminhos antigos somente após teste de restauração.

### Etapa E — Operação confiável
- Validar envio real de painel/documentos e monitoramento externo.
- Fazer falhas essenciais encerrarem o workflow com alerta explícito.
- Validar comandos, callbacks, permissões e logs sem segredos.
- Auditar o uso externo antes de retirar módulos legados.

## 9. O que o ORBIT não deve se tornar

- Não deve ter dois painéis oficiais ou menus divergentes.
- Não deve manter múltiplos pollers concorrentes para o mesmo bot.
- Não deve copiar regras de negócio para bots, telas ou documentos.
- Não deve publicar tokens, IDs privados, credenciais ou dados operacionais sensíveis.
- Não deve apagar histórico, raws, quarentena ou pendências resolvidas para “limpar” o projeto.
- Não deve prometer acerto, lucro ou previsibilidade garantida.
- Não deve abrir portas TCP/HTTP sem necessidade, contrato, autenticação e aprovação.
- Não deve tratar uma IA como fonte de verdade sem evidência reproduzível.

## 10. Documentos de continuidade

- `PASSAGEM_IA.md`: entrada rápida e ordem de leitura para qualquer IA.
- `docs/CONEXAO_IA_E_AMBIENTE.md`: mapa de pastas, credenciais por nome, caminhos e contratos de integração.
- `docs/ARQUITETURA_INTEGRADA.md`: arquitetura técnica e regras entre camadas.
- `ESTADO.md`: fotografia operacional mais recente.
- `PENDENCIAS.md`: itens abertos e histórico de resolução.
- `CHANGELOG.md` e `DIARIO_OPERACIONAL.md`: histórico de alterações e execução.

Este documento descreve a direção aprovada. O estado implementado deve sempre ser confirmado por código, testes, commit, workflows e validação operacional.
