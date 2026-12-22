# PT-RIO ORBIT

Sistema de coleta, análise, previsões, auditoria e painel institucional. A operação do projeto fica concentrada em **Termux + GitHub Actions**; alterações e auditorias são conduzidas com apoio do ChatGPT.

## Acesso pelo Termux

Na pasta do repositório:

```bash
bash orbit/menu.sh
```

No menu, a opção **1** gera e abre o painel institucional oficial no navegador Android.

Comando direto:

```bash
python3 orbit/dashboard.py . site && termux-open "$PWD/site/index.html"
```

## Operação pelo GitHub

- `.github/workflows/orbit.yml`: agenda e executa a rotina.
- Variável `ORBIT_ATIVO`: habilita ou pausa a agenda.
- Diagnóstico manual: `gh workflow run orbit.yml -f modo=diagnostico`.
- Execução manual completa: `gh workflow run orbit.yml -f modo=auto`.
- `runtime/`: motor de coleta e laboratório, verificado por `runtime/SHA256SUMS`.
- `data/`: store, laboratório, evidências e estado; preservar os originais.

## Regras de segurança

- Não editar `data/` manualmente nem corrigir resultados históricos para fazer testes passarem.
- Não executar a rotina simultaneamente no celular e no GitHub: manter um único escritor do livro-razão.
- Atualizar o celular somente com fast-forward limpo; não sobrescrever alterações locais.
- Nenhuma alteração é integrada à `main` sem revisão e aprovação humana.
- Segredos e credenciais ficam fora do repositório e das conversas.
- A integração de mensageria foi retirada e permanece desativada; não configurar nem chamar bots ou serviços de chat.

## Referência de mensageria suspensa

Telegram está temporariamente suspenso. Os nomes dos segredos e endpoints de referência foram preservados em `docs/REFERENCIA_MENSAGERIA_SUSPENSA.md`; não remover nem reativar sem autorização. Os valores secretos permanecem fora do repositório.

## Documentos de governança

Leia `ESTADO.md`, `PROTOCOLO.md`, `PROTOCOLO_IA.md`, `PASSAGEM_IA.md`, `PENDENCIAS.md` e `CHANGELOG.md` antes de alterar a arquitetura.
