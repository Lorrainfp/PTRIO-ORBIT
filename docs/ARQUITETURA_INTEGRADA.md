# PT-RIO ORBIT — contrato de operação

**Objetivo:** manter uma cadeia única e verificável entre dados históricos, motor analítico, painel institucional, Termux, GitHub Actions e governança. O ChatGPT apoia auditorias, desenvolvimento e revisão; não substitui os registros do repositório.

## Fonte oficial por camada

1. **Histórico e dados:** `data/raw_in/`, `data/store/data.db` e `data/lab/lab.db`. Preservar os originais. Painel, auditoria e PDF consultam os bancos em modo somente leitura.
2. **Motor central:** `runtime/` contém coleta, parsers, normalização, calendário, hipóteses e laboratório. Alterações exigem atualizar e validar `runtime/SHA256SUMS`.
3. **Apresentação:** `orbit/dashboard.py` coordena o HTML; `orbit/painel_inst.py` é o renderer web oficial. `site/index.html` é o único painel institucional. `orbit/tela.py` e `orbit/painel2.py` são utilitários textuais locais, não painéis web concorrentes.
4. **Operação:** `orbit/menu.sh` é a entrada do Termux. `orbit/orbit.sh` e `.github/workflows/` executam e validam as rotinas do GitHub Actions. Toda saída deve permitir identificar o commit de origem.
5. **Documentos:** `orbit/artefatos_documentos.py` gera, valida e empacota HTML, PDF, PNG, CSV, JSON, manifesto e governança. Não envia mensagens nem depende de serviço de chat.
6. **Governança:** `ESTADO.md`, `CHANGELOG.md`, `PENDENCIAS.md`, `DIARIO_OPERACIONAL.md`, `PROTOCOLO.md`, `PROTOCOLO_IA.md` e `PASSAGEM_IA.md`.

## Acesso ao painel

- Menu Termux: `bash orbit/menu.sh`, opção 1.
- Execução direta: `python3 orbit/dashboard.py . site`.
- Abertura no Android: `termux-open "$PWD/site/index.html"`.
- O painel só deve ser considerado atualizado depois de conferir commit, horário, manifesto e hashes.

## Regras obrigatórias

- Não editar `data/` manualmente nem alterar resultados históricos durante geração de painel, PDF ou ZIP.
- Nunca substituir silenciosamente o renderer oficial por um legado. Falha do renderer oficial deve reprovar a geração.
- O manifesto deve identificar dependências de código, workflows, bancos e artefatos; se qualquer dependência ou commit mudar, a verificação deve exigir regeneração.
- O ZIP é pacote de consulta e transferência, não backup dos bancos.
- Comparações entre grupos são estritamente pareadas: exatamente dois grupos por análise.
- G1, G2, G3, G4 e G5 representam individualmente o 1º, 2º, 3º, 4º e 5º prêmio; TODOS representa o agregado dos cinco.
- Distinguir frequência observada, probabilidade teórica, associação e previsão.
- Preservar o histórico documental de integrações antigas, mas não reativar código, comandos, credenciais ou workflows de mensageria.
- Nenhum merge automático. Entregar branch/PR e aguardar aprovação humana.

## Critérios de aceite

- Painel oficial gerado localmente e aberto pelo Termux.
- CI de sintaxe, testes, geração e validação documental concluída.
- Bancos íntegros e sem alterações não autorizadas.
- Manifesto com commit e hashes correspondentes à geração.
- Estado, changelog, pendências e passagem atualizados.


## Apresentação e filtros — contrato atualizado

O painel deve ter uma única navegação principal. A barra lateral antiga não pode coexistir com as abas de áreas de trabalho. A busca contextual deve revelar o bloco encontrado sem criar uma segunda navegação. Na impressão, os controles de navegação desaparecem e todas as áreas de conteúdo são expandidas em ordem de leitura.

Dimensões que precisam permanecer distintas:
- origem/sistema: PT-RIO quando registrado em raw_sources.source_name; não confundir com observations.banca, que pode estar vazio;
- apuração: PPT, PTM, PT, PTV, PTN, COR/Corujinha; FED quando o calendário excepcional exigir;
- horário operacional: horário normalizado pelo parser;
- modalidade: classificação PT/PTN;
- fonte: site que forneceu a captura.

A classificação de apuração no painel é derivada de data e horário, não altera o banco. Quando o mapeamento não for seguro, exibir NÃO IDENTIFICADA. Não inferir uma apuração a partir do nome do site coletor.

## Atualização e tentativas

A página inicial deve separar:
1. horário publicado/previsto pela fonte;
2. última captura da página e timestamp;
3. estado do retorno da fonte (capturada, bloqueada, erro, sem tentativa);
4. resultado no banco (ausente, parcial, completo).

Capturar uma página não comprova que a apuração aconteceu. A ausência de resultado deve continuar visível como aguardando ou não identificado. O painel nunca cria resultado nem pontua previsão sem outcome confirmado. Respeitar robots.txt.

## Transferência para outra IA

- Dossiê: docs/DOSSIE_TRANSFERENCIA_IA.md.
- Passagem: PASSAGEM_IA.md.
- Baixar PDF + ZIP de código/dados no Termux: bash orbit/baixar_passagem_ia.sh.
- O script compara o commit do artefato de documentos com origin/main e falha se o PDF publicado não corresponder ao código atual.
- Nenhuma IA deve sobrescrever uma cópia local divergente do Termux; primeiro comparar status, branches, commits e alterações não versionadas.
