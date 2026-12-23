# PT-RIO ORBIT

Centro de investigação, coleta, análise, auditoria e monitoramento. O painel público fica em:
[https://lorrainfp.github.io/PTRIO-ORBIT/](https://lorrainfp.github.io/PTRIO-ORBIT/).

## Executar pelo GitHub (celular ou computador)

1. Abra [Ações do PT-RIO ORBIT](https://github.com/Lorrainfp/PTRIO-ORBIT/actions/workflows/orbit.yml).
2. Entre em **PT-RIO ORBIT** e toque em **Run workflow**.
3. Em **Use workflow from**, selecione a branch `main`.
4. Escolha o modo:
   - `auto`: rotina completa de coleta, atualização do laboratório, análises e geração do painel.
   - `diagnostico`: teste curto de coleta e estado, sem executar a rotina completa nem publicar.
5. Deixe `backup=false), salvo quando quiser solicitar o backup semanal manualmente.
6. Toque em **Run workflow** e abra a execução criada para acompanhar os passos e o resultado.

## Como interpretar a execução

- **Success:** a rotina terminou sem falhas e cumpriu as etapas previstas.
- **Failure na homologação forense:** o sistema encontrou dados que ainda precisam de análise. Nesse caso, ele bloqueia a persistência do novo estado e a publicação do portal. Não tente contornar o bloqueio nem editar os históricos para fazer a execução passar.
- **Skipped em publicar:** a publicação não ocorreu porque uma etapa anterior não foi aprovada.
- **diagnostico:** serve para testar a coleta; não substitui a rotina `auto`.

A agenda automática só executa quando a variável de repositório `ORBIT_ATIVO` está definida como `true`. O horário do GitHub Actions pode variar alguns minutos.

## Regras de preservação

- Não editar manualmente arquivos em `data/`: ali ficam bancos, resultados, previsões e evidências originais.
- Não transformar ausência de coleta (`0000`) em grupo 25.
- Capturas com timestamp anterior ao sorteio ficam na visão de quarentena temporal e não entram em `v_clean_results`; os arquivos brutos e as observações originais permanecem preservados.
- G1, G2, G3, G4 e G5 são posições individuais; TODOS é o agregado das posições válidas disponíveis.
- O estudo antigo consolidava os cinco prêmios; esse universo histórico é identificado como TODOS, não como G5 individual.
- As comparações entre grupos são sempre pareadas: exatamente dois grupos por análise.
- O painel distingue dados históricos, backtest e previsões LIVE. Previsão não é resultado confirmado.
- Não executar duas rotinas escritoras simultaneamente. O GitHub Actions é o executor central do livro-razão.
- Não inserir credenciais, tokens ou segredos no repositório.

## Documentação

- [Guia operacional detalhado](LEIAME.md)
- [Estado do sistema](ESTADO.md)
- [Pendências e validações](PENDENCIAS.md)
- [Workflow do GitHub Actions](.github/workflows/orbit.yml)
