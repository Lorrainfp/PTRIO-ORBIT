# Passagem de serviço — PT-RIO ORBIT

**Leia antes de propor ou executar mudanças.** O contrato técnico está em [docs/ARQUITETURA_INTEGRADA.md](docs/ARQUITETURA_INTEGRADA.md).

## Objetivo operacional

Manter o sistema coerente entre GitHub, Termux, bancos históricos, painel, relatórios e documentos. O ChatGPT auxilia na análise, implementação e revisão; decisões e evidências ficam registradas no GitHub.

## Arquitetura ativa

1. **Dados:** `data/raw_in/`, `data/store/data.db` e `data/lab/lab.db`. Preservar os originais e usar consultas somente leitura para apresentação.
2. **Motor:** `runtime/` — coleta, parsers, normalização, calendário, hipóteses e laboratório. Qualquer mudança exige atualizar `runtime/SHA256SUMS`.
3. **Painel:** `orbit/dashboard.py` gera `site/index.html` com `orbit/painel_inst.py`, o renderer oficial.
4. **Termux:** `bash orbit/menu.sh`; opção 1 gera e abre o painel no navegador Android. Comando direto: `python3 orbit/dashboard.py . site && termux-open "$PWD/site/index.html"`.
5. **GitHub:** `.github/workflows/orbit.yml` executa a rotina e os workflows de CI validam sintaxe, testes e documentos.
6. **Documentos:** `python3 orbit/artefatos_documentos.py . build` gera o pacote; `python3 orbit/artefatos_documentos.py . check` valida hashes, dependências, commit e ZIP.
7. **Diagnóstico:** `python3 orbit/integracao.py` ou o comando equivalente documentado no menu.

## Integrações retiradas

A integração Telegram foi desativada e removida do caminho de execução: não há bot, poller, dispatcher, menu de comandos, envio de mensagens ou workflow de notificação. Não recriar nem configurar esses componentes durante esta fase. O histórico antigo permanece apenas para rastreabilidade.

## Regras imutáveis

- Nunca editar `data/` manualmente nem corrigir resultados históricos para fazer testes passarem.
- Não executar rotinas que escrevem nos bancos simultaneamente no celular e no GitHub.
- Não substituir silenciosamente o renderer oficial por um legado.
- Não declarar um painel atualizado sem conferir commit, manifesto, hash e conteúdo.
- Comparações entre grupos são estritamente pareadas: exatamente dois grupos.
- G1, G2, G3, G4 e G5 são posições individuais do 1º ao 5º prêmio; TODOS é o agregado dos cinco.
- Não confundir frequência observada, probabilidade teórica, associação e previsão.
- Não expor tokens, senhas, IDs privados ou URLs secretas.
- Nenhum merge automático; aguardar aprovação humana.

## Antes de encerrar uma rodada

Rodar sintaxe, testes e geração/validação do painel e documentos; conferir diff, branch, commit e checks; atualizar CHANGELOG, PENDENCIAS, DIARIO_OPERACIONAL e esta passagem. Distinguir claramente o que foi testado do que não foi.
