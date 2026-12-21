# Protocolo de revezamento (varias pessoas / contas do Claude)

Cada rodada: UMA pessoa, UM Claude, UMA evolucao pequena, testada e registrada.

1. Entregar ao Claude o PDF do comando sistema, ou: ESTADO.md, PROTOCOLO.md, PENDENCIAS.md e CHANGELOG.md (anexar pelo + > Add from GitHub, ou colar).
2. VERIFICAR: o Claude confere o ESTADO.md (rotina OK? codigo OK? bancos OK? dados em dia? H1?) e diz o que esta anormal.
3. EVOLUIR: fazer uma evolucao da lista PENDENCIAS.md (ou consertar o que a verificacao achou) e entregar UM bloco unico para colar no Termux.
   O bloco: confere SHA-256 do que cola; grava os arquivos em ~/PTRIO-ORBIT; atualiza CHANGELOG.md e PENDENCIAS.md;
   atualiza runtime/SHA256SUMS se mexer em runtime/; roda bash -n e checagem de sintaxe; git pull --rebase; commit; push.
4. A nuvem usa o codigo novo na proxima execucao. Conferir o ESTADO.md depois (bash ptrio_nuvem.sh estado).
5. Registrar no CHANGELOG.md: numero, quem (conta), data, o que mudou, como foi testado, o que NAO foi testado.

Regras inviolaveis
- Nunca alterar arquivo original do laboratorio: runtime/ so recebe arquivos NOVOS ou versoes novas com hash registrado.
- Nunca mexer em data/: so a nuvem escreve. Um unico livro-razao (nuvem OU celular, nunca os dois).
- Nunca colocar token ou senha no codigo, no chat ou no repositorio (segredos ficam em Settings > Secrets).
- Nao declarar nada pronto sem saida real de teste; dizer o que foi so simulado.
- Nenhuma promessa de acerto: a H1 so decide com n=250 palpites pontuados; resultado exploratorio nao e descoberta.
- Nunca rodar 'ptrio_nuvem.sh iniciar' com a nuvem ativa: sobrescreve runtime/ (perde desvios) e regenera o SHA256SUMS.
- Um Claude por vez: avise as outras pessoas antes de pedir uma rodada; confira o numero da ultima rodada no CHANGELOG.

## Complemento multi-IA
Ler tambem DIARIO_OPERACIONAL.md e PROTOCOLO_IA.md antes de cada rodada. Toda investigacao deve deixar evidencia no diario; toda alteracao deve atualizar CHANGELOG.md e PENDENCIAS.md. O comando Telegram /sistema e seu PDF devem ser conferidos ponta a ponta, nao apenas por existencia do codigo.
