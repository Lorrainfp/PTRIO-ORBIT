# PT-RIO ORBIT

**Central de investigação, coleta, auditoria e exploração estatística do PT-RIO.**

O ORBIT reúne coleta de resultados, livro de observações, laboratório de previsões, auditoria de fontes, painel institucional, relatórios e operação por Telegram/Termux.

> Repositório privado. O painel e os relatórios são ferramentas de leitura e análise histórica; não garantem resultados nem constituem recomendação de aposta.

## Comece por aqui

1. [Guia operacional humano](docs/GUIA_OPERACIONAL_HUMANO.md) — navegar, interpretar dados, logs e pendências.
2. [LEIAME.md](LEIAME.md) — uso rápido pelo Termux, Telegram e GitHub Actions.
3. [Estado atual](ESTADO.md) — fotografia da última execução.
4. [Pendências](PENDENCIAS.md) — trabalho aberto e critérios de encerramento.
5. [Arquitetura integrada](docs/ARQUITETURA_INTEGRADA.md) — responsabilidades e fluxo entre componentes.
6. [Inventário da estrutura](docs/INVENTARIO_ESTRUTURA.md) — o que é ativo, local, gerado ou histórico.
7. [Catálogo Telegram](docs/CATALOGO_TELEGRAM.md) — menus, ações e arquivos disponíveis.
8. [Changelog](CHANGELOG.md) e [diário operacional](DIARIO_OPERACIONAL.md) — histórico versionado e evidências.

## Mapa do programa

| Camada | Responsabilidade |
|---|---|
| runtime/ | Motor de coleta, parsers, calendário e laboratório |
| data/ | Capturas originais, observações, previsões e livro-raiz |
| orbit/ | Painel, relatórios, auditorias, Telegram, menus e testes |
| .github/workflows/ | Agenda, execução, CI e artefatos |
| docs/ | Arquitetura, inventário e guias |
| site/ | Saídas regeneráveis: HTML, PDF, gráficos, JSON e ZIP |

## Interfaces principais

- **Painel web:** site/index.html, gerado por orbit/dashboard.py com renderer institucional orbit/painel_inst.py.
- **Telegram:** comando público /orbit; menus e ações vêm de orbit/catalogo_comandos.py.
- **Termux:** bash orbit/menu.sh abre o menu local; python3 orbit/tela.py abre a leitura textual.
- **Documentos:** /documentos gera e entrega o pacote oficial; /verificar confere a última geração.

## Segurança operacional

- data/ é o livro de evidências e não deve ser editado por tarefas de apresentação.
- Painel, relatórios e auditorias devem abrir os bancos em modo somente leitura.
- runtime/SHA256SUMS protege os módulos do motor; mudanças em runtime/ exigem atualizar e validar o manifesto.
- Segredos permanecem nos Secrets/ambiente, nunca no Git, HTML, PDF ou logs.
- Nenhum arquivo é removido apenas por parecer antigo; imports, workflows, Termux e Telegram precisam ser verificados.
- Uma execução verde do GitHub Actions não substitui a conferência de cada artefato e de sua entrega.

## Estado e suporte

ESTADO.md é uma fotografia gerada pela última rotina, não uma confirmação em tempo real. Para o trabalho em andamento, consulte PENDENCIAS.md; para decisões e evidências, consulte DIARIO_OPERACIONAL.md.
