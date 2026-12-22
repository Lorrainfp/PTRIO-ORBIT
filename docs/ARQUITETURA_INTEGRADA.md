# PT-RIO ORBIT — contrato de integração operacional

**Objetivo:** uma única cadeia operacional, com interfaces distintas, mas dados, regras, versões e artefatos coerentes entre Termux, GitHub Actions, Telegram e IAs colaboradoras.

## Fonte oficial por camada

1. **Histórico e dados:** `data/raw_in/`, `data/store/data.db` e `data/lab/lab.db`. Originais são imutáveis para os consumidores; consultas analíticas usam conexão somente leitura. `data/store/data.db` guarda observações/resultados e `data/lab/lab.db` guarda previsões, avaliações e resultados associados.
2. **Motor central:** `runtime/` é responsável por coleta, parsers, normalização, calendário, hipóteses e laboratório. Não duplicar regras estatísticas em painéis ou bots.
3. **Apresentação:** `orbit/dashboard.py` coordena a renderização web e `orbit/painel_inst.py` é o renderer oficial. O `site/index.html` é a central institucional única, com navegação para crítica, forense, relatórios, gráficos, manifesto e pacote integral. `orbit/painel2.py` + `orbit/tela.py` são a interface textual/local do Termux, não um segundo painel web.
4. **Comunicação:** `orbit/poller_local.py` e `orbit/tg_comandos.py` são adaptadores de execução/recepção; `orbit/tg.py` envia mensagens e arquivos; `orbit/menu_telegram.py` publica o menu. `orbit/catalogo_comandos.py` é a fonte única das descrições, ajuda e botões. O Telegram publica somente `/orbit`; as funções são organizadas em submenus sem duplicidade. Os atalhos antigos seguem aceitos pelo dispatcher, mas não aparecem como comandos públicos independentes. `orbit/auditoria_dependencias.py` identifica arquivos sem referência textual para investigação manual, sem remover nada. Cada comando deve ter tratamento e saída definidos nos dois caminhos quando aplicável.
5. **Operação:** `orbit/orbit.sh` coordena a rotina local de execução da nuvem; `.github/workflows/` agenda e valida; Termux fornece execução e leitura local. A versão usada precisa ser identificável por commit.
6. **Governança:** `ESTADO.md`, `CHANGELOG.md`, `PENDENCIAS.md`, `DIARIO_OPERACIONAL.md`, `PROTOCOLO.md`, `PROTOCOLO_IA.md` e `PASSAGEM_IA.md` registram estado, alterações, pendências, decisões e contexto transferível.

## Organização e catálogo Telegram\n\n- `docs/CATALOGO_TELEGRAM.md` descreve o comando público, as categorias, as ações, os arquivos e os atalhos mantidos.\n- `docs/INVENTARIO_ESTRUTURA.md` registra a responsabilidade dos diretórios e a classificação dos módulos ativos.\n- Não mover documentos da raiz, bancos ou raws sem mapear todos os consumidores. `site/` é saída gerada; `data/raw_in/` e `data/store/raw/` são evidências que devem ser preservadas.\n- `painel2.py` permanece como ferramenta local do Termux; `painel_inst.py` é o renderer web oficial. `tg.py` envia; `tg_comandos.py` recebe e despacha. Não são duplicatas funcionais.\n\n## Regras obrigatórias de integração

- Nunca substituir silenciosamente o painel institucional por um renderer legado. Falha do renderer oficial deve interromper a publicação e gerar alerta.
- Não atualizar nem corrigir dados históricos automaticamente durante geração de painel, PDF, ZIP ou respostas do Telegram.
- Toda entrega de documentos deve partir de uma única geração e compartilhar o mesmo commit e manifesto SHA-256.
- O manifesto deve identificar dependências de código, workflows, bancos e artefatos; se qualquer dependência ou commit mudar, a verificação deve reprovar e pedir regeneração.
- O ZIP é o pacote integral de consulta e transferência. O PDF de sistema deve incluir os conteúdos legíveis do painel, crítica e auditoria forense, além do inventário e contexto de operação.
- Respostas rápidas no Telegram: consultas curtas devem responder diretamente; operações demoradas devem enviar confirmação imediata e só depois entregar os arquivos finais. Evitar regenerar o pacote inteiro para comandos de leitura simples.
- Os comandos do menu precisam corresponder aos handlers locais e da nuvem. Um comando não pode ser anunciado se não houver implementação operacional.\n- `setMyCommands` deve publicar somente `/orbit`; cada ação deve existir uma única vez nos submenus. Atalhos antigos podem continuar funcionais sem serem publicados como comandos separados.\n- O catálogo deve ser testado quanto a ações duplicadas e ao limite de 64 bytes dos `callback_data` do Telegram.
- Não apagar arquivos históricos ou candidatos a obsoletos apenas por não terem referências textuais. Exigir prova de não uso dinâmico, workflow, Termux, Telegram, documentação e dependências.
- Alterações de arquitetura devem ser entregues em branch/PR, com testes e evidências; não fazer merge automático.

## Contrato para colaboração com outras IAs

Toda passagem deve incluir:
- commit/base exatos e branch;
- objetivo e escopo da tarefa;
- arquivos autorizados a alterar;
- arquivos e bancos que devem permanecer somente leitura;
- regras funcionais que não podem ser alteradas;
- testes executados e resultados;
- dúvidas, riscos e decisões ainda abertas;
- diff/PR e hashes dos artefatos relevantes.

**Formato de resposta entre IAs:** diagnóstico → evidência (arquivo/linha/teste) → proposta → impacto → teste → risco → decisão necessária. Não aceitar recomendações sem referência concreta ao código ou aos dados.

## Critérios de aceite

- Painel web gerado por `painel_inst`, identificado no HTML e validado.
- Central institucional apresenta links verificáveis para crítica, forense, PDFs, ZIP, manifesto e gráficos da mesma execução.
- Interface local do Termux permanece separada e identificada como terminal; não é confundida com um painel web adicional.
- PDF contém painel, crítica e auditoria forense.
- ZIP íntegro inclui HTMLs, PDFs, PNGs, JSONs, manifestos e documentos de governança.
- Manifesto reprova se mudar o commit, qualquer dependência declarada ou qualquer artefato.
- Comandos Telegram e botões possuem correspondência verificável entre menu, handlers e saída.\n- Telegram publica um único comando público (`/orbit`) e os menus categorizados não repetem ações.\n- Inventário de diretórios e classificação dos módulos estão documentados.
- Banco histórico não é alterado por tarefas de apresentação ou governança.
- CI executa sintaxe, testes funcionais, build e verificação dos artefatos.


## Consistência visual e pacote documental

O overview `site/index.html` é a única apresentação web institucional. `site/critica.html` e `site/forense.html` são relatórios complementares, gerados a partir da mesma execução e com tema compartilhado em `orbit/painel_tema.py`. O estudo 0049 e as ferramentas 0048 pertencem ao overview. O PDF de sistema reúne os três HTMLs; o ZIP inclui os documentos de governança, incluindo `DOSSIE_PAINEL.md`, `PASSAGEM_IA.md` e `CHANGELOG.md`.


## Painel único no Termux e Telegram

A apresentação web oficial é exclusivamente `site/index.html`, gerada por `orbit/dashboard.py` e `orbit/painel_inst.py`. O menu Termux deve executar o gerador oficial e abrir esse arquivo automaticamente com `termux-open`. O Telegram deve entregar o mesmo HTML. Não oferecer `orbit/painel2.py` ou `orbit/tela.py` como painéis alternativos no menu operacional; manter os módulos antigos somente até concluir auditoria de dependências e uso externo. Calendário e filtros fazem parte do painel oficial.

## Contrato de conexão multi-IA

O mapa de pastas, os caminhos locais e de CI, nomes de variáveis/Secrets, arquivos de configuração, adaptadores e portas lógicas estão em [docs/CONEXAO_IA_E_AMBIENTE.md](CONEXAO_IA_E_AMBIENTE.md). A direção do projeto está em [NORTE_DO_SISTEMA.md](../NORTE_DO_SISTEMA.md). Estes documentos não contêm valores secretos. O repositório atual é privado; não torná-lo público apenas para publicar documentação sem revisar a exposição de dados, histórico e arquivos operacionais.

A migração para um SQLite único ainda não está concluída. Até sua execução auditada, os bancos `data/store/data.db` e `data/lab/lab.db` continuam separados. As “portas” documentadas são contratos lógicos de extensão, não listeners TCP/HTTP ativos.
