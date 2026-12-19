# Passagem de responsabilidade (pode imprimir)

Projeto PT-RIO ORBIT: laboratorio estatistico (TESTE, nao homologado) que mede se estrategias simples superam o acaso nos sorteios do Rio. Ate hoje: nenhuma superou. NAO e recomendacao de aposta.

## 1. Acesso (o titular faz no celular dele)
- GitHub: repositorio PTRIO-ORBIT > Settings > Collaborators > Add people > usuario GitHub dela (permissao Write). Ela aceita o convite. Ativar verificacao em duas etapas na conta dela.
- Telegram: ela envia /start ao bot. Titular: Actions > PT-RIO ORBIT > Run workflow > modo convite; o ID dela aparece no log e na conversa dela. Acrescentar o ID ao segredo TELEGRAM_CHAT_ID (varios IDs separados por virgula) em Settings > Secrets and variables > Actions.
- Nunca enviar token ou senha em conversa; segredos so em Settings > Secrets.

## 2. Leitura inicial (nesta ordem)
ESTADO.md (verdade atual), PROTOCOLO.md (regras), PENDENCIAS.md (proximos passos), CHANGELOG.md (historico), DESVIOS.md (excecoes).

## 3. Rotina de 2 minutos
Telegram: chegaram avisos hoje? ESTADO.md diz "rotina: OK" e "Codigo: OK"? Dados em dia (ultimo sorteio recente)? H1 sem pressa: so decide com n=250.

## 4. Se travar
1. Actions > PT-RIO ORBIT: a ultima execucao esta verde? Intervalos longos sao do GitHub (agenda atrasa); toque Run workflow (auto).
2. Vermelha: abra o log e mande ao Claude as ultimas 15 linhas. Codigo 3 = codigo alterado (SHA256SUMS). 2 = fonte inacessivel.
3. Sem avisos no Telegram: conferir os segredos; sem minutos: Settings > Billing.
4. Parar tudo: variavel ORBIT_ATIVO = false. Voltar ao celular: bash ~/ptrio_nuvem.sh voltar.

## 5. Qualidade
- Um Claude por vez; uma evolucao pequena por rodada; entregue em um bloco com SHA-256; registre no CHANGELOG (quem, quando, o que, como testou, o que NAO testou).
- runtime/ nunca e editado: so versoes novas com hash e registro em DESVIOS.md. data/ so a nuvem escreve. Um unico livro-razao.
- Nao rodar "ptrio_nuvem.sh iniciar" com a nuvem ativa. Nao mudar as estrategias durante a H1.
- Nao declarar "pronto" sem saida real de teste.

## 6. Para iniciar o Claude dela
Entregar ESTADO.md + PROTOCOLO.md + PENDENCIAS.md + CHANGELOG.md e dizer: "Verifique o estado, aponte anomalias e faca UMA evolucao pequena, seguindo o PROTOCOLO."
