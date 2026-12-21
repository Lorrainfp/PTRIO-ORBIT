# PT-RIO ORBIT — guia rápido

Este arquivo é o atalho operacional. Para entender o programa inteiro, comece por [docs/GUIA_OPERACIONAL_HUMANO.md](docs/GUIA_OPERACIONAL_HUMANO.md).

## Abrir pelo Termux

Na pasta do repositório, execute:

    bash orbit/menu.sh

Opções úteis do menu:
- **Ver estado agora:** atualiza o checkout e mostra o resumo operacional.
- **Tela de palpites:** leitura textual local, somente leitura.
- **Tela ao vivo:** redesenha a tela local periodicamente.
- **Painel no navegador:** gera o painel local alternativo em Downloads.
- **Teste rápido:** dispara diagnóstico na nuvem.
- **Atualizar este celular:** sincroniza o código com main.

O painel web institucional oficial é gerado na nuvem por orbit/dashboard.py + orbit/painel_inst.py. A tela local do Termux não substitui esse painel.

## Telegram

- Use /orbit para abrir a central.
- Entre em **Painel e documentos** para abrir painel, crítica, auditoria, PDF e pacote.
- Entre em **Operação e dados** para resultados, estado e cobertura.
- Entre em **Auditoria e confiabilidade** para logs, integridade e diagnóstico.
- /menu permanece como alias de compatibilidade quando aceito pelo dispatcher.

## GitHub Actions

- orbit.yml é a rotina principal. A agenda está definida no próprio workflow e pode atrasar ou ser pulada pelo GitHub.
- ORBIT_ATIVO controla as execuções agendadas; workflow_dispatch permite uma execução manual conforme as opções publicadas.
- O modo diagnostico é destinado a verificações sem coleta; o modo telegram executa uma ação solicitada sem rodar a rotina completa.
- Consulte as execuções e os passos individuais: sucesso do job não prova, sozinho, que o Telegram recebeu cada arquivo.

## Dono do livro de dados

A nuvem é a escritora oficial do livro-raiz quando está ativa. O Termux deve ser usado para leitura e operação de interface; não execute uma segunda rotina de coleta/gravação local em paralelo. Dois escritores podem criar históricos divergentes.

## Arquivos que explicam o sistema

- ESTADO.md: fotografia da última execução.
- PENDENCIAS.md: tarefas abertas; investigada não significa resolvida.
- CHANGELOG.md: mudanças versionadas.
- DIARIO_OPERACIONAL.md: evidências e decisões cronológicas.
- PASSAGEM_IA.md e PROTOCOLO_IA.md: continuidade entre pessoas e IAs.
- runtime/SHA256SUMS: integridade dos módulos do motor.
- data/runs.jsonl: resultado e duração das rotinas.
- data/raw_in/COLETA_AUTOMATICA/COLETA_LOG.jsonl: tentativas de coleta por fonte.

## Regras de segurança

- Não editar data/ para corrigir visualização ou fazer testes passarem.
- Não colocar tokens, senhas, IDs privados ou URLs secretas em arquivos.
- Não apagar logs, capturas brutas ou bancos para “limpar” o painel.
- Antes de remover código, verificar chamadas, imports, workflows, Termux, Telegram e documentação.
- Não considerar previsão pendente como erro.
- Não interpretar frequência histórica como garantia de maior chance futura.
