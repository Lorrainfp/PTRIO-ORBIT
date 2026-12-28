# Inventário e organização de diretórios — PT-RIO ORBIT

## Estado observado nesta alteração

Inventário da arquitetura operacional Termux + GitHub Actions. Os módulos de mensageria foram retirados da árvore ativa. Registros antigos no changelog, diário e dossiê permanecem como histórico, não como instruções de uso.

- `.github/`: workflows de rotina, CI e validação.
- `data/raw_in/`: capturas brutas por fonte e data; preservar evidências.
- `data/store/`: observações e raws endereçados por conteúdo/hash.
- `data/lab/`: previsões, avaliações e logs do laboratório.
- `runtime/`: motor de coleta, parsers, calendário e processamento.
- `orbit/`: painel, menu Termux, relatórios, auditorias e automação.
- `docs/`: arquitetura e documentação institucional.
- `site/`: saída gerada e regenerável, não fonte histórica.

## Responsabilidade dos diretórios

| Caminho | Responsabilidade | Regra |
|---|---|---|
| `.github/workflows/` | Agendamento, CI e validação | Workflows versionados e auditáveis |
| `data/raw_in/` | Capturas originais | Preservar evidência; não editar como dado normalizado |
| `data/store/` | Store de observações e raws por hash | Consultas analíticas somente leitura |
| `data/lab/` | Previsões, avaliações e logs | Não misturar com o store |
| `runtime/` | Motor central | Regras de domínio ficam aqui; hashes obrigatórios |
| `orbit/` | Interfaces locais, relatórios e auditorias | Não duplicar regras do motor |
| `docs/` | Contratos e arquitetura | Documentação institucional |
| `site/` | HTML, PDF, PNG, JSON e ZIP | Saída regenerável |
| raiz | Estado, protocolo, changelog e governança | Preservar histórico |

## Módulos ativos

| Módulo | Uso | Classificação |
|---|---|---|
| `orbit/dashboard.py` | Coordena geração do painel | Ativo |
| `orbit/painel_inst.py` | Renderer web oficial | Ativo |
| `orbit/painel2.py` | Ferramenta textual/relatório local | Ativo |
| `orbit/tela.py` | Interface textual no Termux | Ativo |
| `orbit/menu.sh` | Menu de operação Termux e abertura do painel | Ativo |
| `orbit/orbit.sh` | Rotina de coleta, pontuação e geração | Ativo |
| `orbit/artefatos_documentos.py` | Build, validação, manifesto e ZIP documental | Ativo |
| `orbit/integracao.py` | Diagnóstico integrado somente leitura | Ativo |
| `orbit/auditoria_dependencias.py` | Mapa estático de referências | Ativo |

## Preservação

- Nenhum banco, resultado histórico ou arquivo bruto foi removido nesta alteração.
- O código e workflows de mensageria foram retirados; o histórico de decisões antigas permanece nos documentos históricos.
- Não remover outros arquivos apenas por falta de referência textual. Exigir auditoria de imports, workflows, Termux e histórico Git.
