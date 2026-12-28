# Backend central — instalação e ativação

O backend usa Supabase PostgreSQL + Edge Function + pg_cron. O painel continua no GitHub Pages. O banco central não é o IndexedDB do navegador.

## Por que esta infraestrutura

GitHub Pages é apenas hospedagem estática. GitHub Actions agendado não é um serviço contínuo confiável: o próprio GitHub avisa que os horários agendados podem atrasar e execuções podem ser descartadas sob carga; em repositórios públicos, agendamentos podem ser desativados após 60 dias sem atividade. Por isso, o agendador de produção será o pg_cron do banco.

Para operação 24/7 sem pausa automática, use projeto Supabase em plano pago. Projetos Free podem ser pausados por inatividade e não têm backup automático diário. O plano pago oferece backups diários conforme o plano contratado.

## Recursos já preparados no repositório

- `supabase/migrations/202612280001_orbit_core.sql`: banco central, evidências, observações por fonte, eventos, G1–G5, quarentena, calendário, referências sintéticas, oito motores, previsões, snapshots e auditoria.
- `supabase/functions/collect-pt-rio/index.ts`: coletor PTI regular (O Jogo do Bicho, Resultado Fácil e PixNoBicho), respeitando robots.txt, guardando HTML/hash e reconciliando por consenso de fontes.
- `supabase/functions/run-engines/index.ts`: execução diária dos oito motores, com 25 escores por execução, entropia, dependência condicional, tendências, walk-forward e snapshots; usa apenas eventos oficialmente confirmados.
- `.github/workflows/deploy-orbit-backend.yml`: implantação automática das migrações, três Edge Functions e ativação do Vault/pg_cron quando os segredos GitHub estiverem configurados.
- `supabase/bootstrap/enable_collector.sql`: consulta de auditoria dos jobs agendados; a ativação é feita automaticamente pelo workflow de deploy.
- `sistema/scripts/migrate_legacy_to_supabase.py`: migra os bancos, HTMLs preservados, observações, quarentenas e estudos antigos de forma idempotente. O workflow de migração dispara após o deploy do backend.
- `sistema/scripts/backfill_eojogodobicho_archive.py`: importa o arquivo diário desde julho de 2019, só G1–G5 e sem confirmar automaticamente.
- `sistema/scripts/backfill_blogger_archives.py`: importa arquivos mensais 1994–2010 e 2011–2024, preservando HTML por post e reconciliando por mês.

**Regra de segurança dos dados:** consenso entre fontes secundárias é marcado como `CONSENSUS_SECONDARY`, nunca como `OFFICIAL_CONFIRMED`. A confirmação oficial é uma etapa explícita e auditada. Federal permanece separado; este primeiro coletor só coleta PTI regular.

## O que você precisa configurar uma única vez

1. Criar um projeto Supabase em plano que não pause por inatividade. Guarde a senha do banco.
2. No GitHub, abrir Settings → Secrets and variables → Actions → New repository secret e criar:
   - `SUPABASE_ACCESS_TOKEN`: token pessoal do Supabase.
   - `SUPABASE_SERVICE_ROLE_KEY`: chave secreta de serviço do projeto, usada apenas pelos workflows de migração/backfill/backup (nunca publicar no código). O Supabase injeta sua variável gerenciada automaticamente nas Edge Functions.
   - Variable `SUPABASE_PROJECT_REF` (Settings → Secrets and variables → Actions → Variables): identificador do projeto.
   - Variable `SUPABASE_ANON_KEY`: chave pública/anon para o painel.
   - `SUPABASE_DB_PASSWORD`: senha do banco definida ao criar o projeto.
   - `SUPABASE_SERVICE_ROLE_KEY`: chave secreta de serviço do projeto, usada apenas pelos workflows de migração/backfill/backup (nunca publicar no código). O Supabase injeta sua variável gerenciada automaticamente nas Edge Functions.
   - `ORBIT_COLLECTOR_TOKEN`: token aleatório longo, exclusivo para o cron.
   - `SUPABASE_DB_URL`: connection string do Session Pooler, para o backup diário privado.
3. Depois de cadastrar as variáveis e segredos, abra GitHub → Actions → `Deploy backend central PT-RIO ORBIT` → `Run workflow`. O workflow aplica as migrações, publica o coletor, os motores e a função interna `bootstrap-cron`. Em seguida, a função configura o Vault e agenda automaticamente o coletor a cada 5 minutos, os motores às 00:15 de Brasília e a limpeza de logs técnicos.
4. Após o deploy do backend, o workflow de migração importa o acervo local; depois, os backfills históricos 2019+ e 1994–2024 rodam em sequência. Todos são idempotentes e deixam os resultados como candidatos até homologação.
5. Conferir em Supabase → Database → Extensions que `pg_cron`, `pg_net` e Vault estão disponíveis e consultar `cron.job`, `cron.job_run_details`, `orbit_collector_runs`, `orbit_engine_runs`, `orbit_daily_snapshots` e `orbit_service_health`.
6. `supabase/bootstrap/enable_collector.sql` é somente uma consulta de auditoria; não precisa substituir placeholders nem colar segredos no SQL Editor.
7. O workflow `Backup diário privado do banco PT-RIO ORBIT` fará dump de roles/schema/dados e enviará um pacote ao bucket privado `orbit-backups`. A string `SUPABASE_DB_URL` deve ser a conexão Session Pooler mostrada em Connect, não a conexão direta IPv6.

## Segurança

- Nunca colar `service_role`, senha do banco ou token do coletor em conversa, HTML, JavaScript público ou commit.
- O navegador só deve receber URL do projeto e chave anon/public; RLS e views controlam o acesso. O token de cron fica no Supabase Vault e nas variáveis privadas da Edge Function.
- O coletor é protegido pelo cabeçalho `x-orbit-collector-token`.
- Os HTML originais e seus hashes são guardados no banco; observações por fonte não são apagadas.
- Falhas de fonte, bloqueio por robots e ausência de resultados são estados diferentes.

## Limitações que ainda exigem homologação

O coletor inicial precisa ser validado contra páginas atuais reais e o calendário por vigência. Não transforma consenso de agregadores em fonte oficial. O histórico antigo precisa ser migrado a partir de `legado_orbit/data/store/data.db` e dos arquivos brutos após a auditoria de conteúdo, cobertura, hashes e conflitos. Não importar o banco de previsões `data/lab/lab.db` como se fosse histórico de resultados.


## Resultado da auditoria de acervo antes da migração

A simulação somente leitura no GitHub Actions confirmou:

- Banco histórico `data/store/data.db`: integridade SQLite `ok`; 4.490 observações PT-RIO de 2026-11-01 a 2026-12-27; 4.135 observações na view limpa; 355 observações sinalizadas para quarentena/temporal/anulação.
- Fontes históricas: PIXNOBICHO 3.070 linhas, RESULTADO_FACIL 770, OJOGODOBICHO 390 e JB_PREMIADO 260.
- 241 originais HTML no armazenamento deduplicado; 586 HTMLs automáticos adicionais analisados pelo parser, gerando 10.915 observações de origem (essas ocorrências incluem repetições de snapshots e não são 10.915 sorteios únicos).
- A simulação identificou 14.815 registros de laboratório/JSONL preservados, incluindo previsões, avaliações e dados Federal em arquivo separado. A próxima versão da migração também arquiva as tabelas dos três bancos SQLite.

**Limite de cobertura:** a base relacional histórica disponível no repositório começa em 1º de novembro de 2026 e termina em 27 de dezembro de 2026. Portanto, ela não é o histórico completo de todos os anos. O sistema não vai inventar resultados anteriores; será necessário importar fontes históricas adicionais verificáveis para ampliar esse período.


## Fontes de arquivo histórico

- eojogodobicho: https://www.eojogodobicho.com/historico.html
- Arquivos anteriores a 2011: https://arquivosdojogodobicho.blogspot.com/search/label/resultados
- Arquivo mensal 2011–2024: https://www.obicheiro-resultadosdojogodobicho.com/p/resultados-do-jogo-do-bicho.html

Os três são fontes secundárias. O backfill respeita `robots.txt`, preserva o HTML bruto e não marca eventos como oficiais automaticamente. O processamento de motores só usa eventos com estado `OFFICIAL_CONFIRMED`.


## Plano de continuidade

Para operação de produção sem pausa automática e com backup diário, o projeto Supabase deve estar no Pro ou superior. O Pro atualmente começa em US$ 25/mês, com compute/uso sujeito à configuração e consumo; a página oficial lista backup diário com retenção de 7 dias. O Free pausa projetos após uma semana de inatividade e não inclui backup automático. Confirme o preço final e eventuais impostos/consumo antes de contratar.

O backup adicional do GitHub Actions é guardado em bucket privado dentro do próprio projeto. Ele complementa, não substitui, os backups gerenciados do Supabase. Um teste de restauração ainda precisa ser realizado antes do selo final de produção.


## Testes de extração realizados em CI

- Arquivo Blogger janeiro/1994: 80 posts, 71 interpretados, 352 observações, 8 linhas com grupo divergente encaminhadas à quarentena.
- Arquivo Blogger janeiro/2012: 108 posts, 100 interpretados, 407 observações, 6 linhas com grupo divergente encaminhadas à quarentena.
- Arquivo eojogodobicho janeiro/2024: 30 páginas diárias, 560 observações, zero divergência de grupo.

São amostras de parser. O backfill integral de 1994–2026 só começa depois que o banco central estiver provisionado e os workflows tiverem credenciais.


## Homologação após o backfill

1. Abra Supabase → SQL Editor e execute primeiro `supabase/bootstrap/homologation_queries.sql` apenas nas consultas de leitura e na criação de propostas DRAFT.
2. Revise `orbit_observed_calendar` por ano, fonte, dia e horário; revise `orbit_review_queue` por evento e fonte.
3. Só então valide regras específicas com `orbit_validate_calendar_rule(UUID, justificativa)`.
4. Após validar calendário, o motor diário passa a preregistrar previsões para os próximos slots elegíveis.
5. Homologue resultados com `orbit_confirm_event` individualmente ou use `orbit_confirm_range` somente depois de auditar todo o intervalo. A confirmação dispara a pontuação automática das previsões correspondentes.

O sistema não promove automaticamente um arquivo secundário a resultado oficial. Conflitos permanecem em conflito até serem resolvidos com evidência.

**Atenção à fonte Resultado Fácil:** o runner do GitHub recebeu HTTP 403 no teste ao vivo. O coletor registra esse caso como PARTIAL/HTTP_ERROR, sem promover dados. Após o backend subir, valide o primeiro acesso do Supabase Edge; se também receber 403, a fonte será desativada e substituída. O Jogo do Bicho e PixNoBicho passaram no teste ao vivo.

O deploy configura somente `ORBIT_COLLECTOR_TOKEN` como segredo customizado da Edge Function. `SUPABASE_URL` e `SUPABASE_SERVICE_ROLE_KEY` são variáveis gerenciadas pelo Supabase e não devem ser cadastradas como secrets customizados com prefixo `SUPABASE_`.
