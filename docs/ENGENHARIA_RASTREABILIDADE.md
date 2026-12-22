# Engenharia e rastreabilidade — vista explodida do PT-RIO ORBIT

## Objetivo
Cada peça deve ter ID, versão, arquivos, hashes, origem, entradas, saídas, consumidores, testes, riscos e evidências. Uma falha deve ser rastreável até todos os componentes afetados.

## Bíblia
data/store/data.db e data/lab/lab.db permanecem fonte oficial. Mapa e simulações são somente leitura. Testes não alteram data/. Replay usa bancos derivados separados e prefixo temporal permitido.

## Peças e conexões
Fontes/raws → coletor → parsers → ingestão → Database. Database → calendário, motor e replay. Motor + calendário + replay → painel único. Painel → PDF/ZIP/manifesto. Actions orquestra; Termux é entrada local; publicação é etapa separada.

O módulo orbit/mapa_engenharia.py inventaria componentes e contratos; o painel incorpora a vista explodida e simulador; site/engenharia.json registra o inventário e hashes de código, sem copiar bancos nem raws.

## Simulação de falhas
Dependência obrigatória bloqueia o consumidor; conexão opcional degrada apenas o recurso dependente. Cenários: coletor, parser, Database, motor, replay, painel, documentos e publicação. A simulação é lógica/sintética: não afirma que fonte real caiu, SQLite foi corrompido, Android foi testado ou URL respondeu.

## Estados de validação
Não testado; sintético aprovado; integração aprovada; homologado no Termux; publicação verificada. Presença de arquivo não equivale a teste. CI verde não equivale a homologação local ou disponibilidade pública.

## Segurança
1. Usar fixtures, temporários ou cópias somente leitura.
2. Nunca editar/apagar raws, resultados ou banco oficial para fazer teste passar.
3. Nunca publicar banco bruto, tokens, URLs autenticadas, logs privados ou dados pessoais.
4. Falha de build/deploy não substitui última versão válida.
5. Nenhum merge/deploy automático substitui revisão humana.
