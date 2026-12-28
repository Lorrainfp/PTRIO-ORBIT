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

1. Criar um projeto Supabase em plano que não pause por inatividade. Guardar a senha do banco.
2. No GitHub, abrir **Settings → Secrets and variables → Actions**.

   **Repository Variables**
   - `SUPABASE_PROJECT_REF`: identificador do projeto Supabase.
   - `SUPABASE_PUBLISHABLE_KEY`: chave publicável `sb_publishable_...`, preferida para o painel.
   - `SUPABASE_ANON_KEY`: somente alternativa temporária para instalações que ainda usam a chave legada `anon`. Se ambas existirem, o painel prioriza `SUPABASE_PUBLISHABLE_KEY`.

   **Repository Secrets**
   - `SUPABASE_ACCESS_TOKEN`: token pessoal do Supabase.
   - `SUPABASE_DB_PASSWORD`: senha do banco definida ao criar o projeto.
   - `SUPABASE_SERVICE_ROLE_KEY`: chave de serviço, somente para workflows de migração/backfill/backup.
   - `ORBIT_COLLECTOR_TOKEN`: token aleatório longo e exclusivo para o coletor.
   - `SUPABASE_DB_URL`: connection string do Session Pooler, usada pelo backup privado.

3. Depois de cadastrar tudo, abrir GitHub → Actions → `Deploy backend central PT-RIO ORBIT` → `Run workflow`. O workflow aplica as migrações, publica as três Edge Functions, ativa Vault + pg_cron e dispara automaticamente uma nova publicação do painel com a URL e a chave pública do backend.
4. Após o deploy, o workflow migra o acervo local; concluída essa etapa, os backfills 2019+ e 1994–2024 iniciam independentemente, em paralelo. Todos são idempotentes e deixam resultados como candidatos até homologação.
5. Conferir Supabase → Database → Extensions (`pg_cron`, `pg_net`, Vault) e consultar `cron.job`, `cron.job_run_details`, `orbit_collector_runs`, `orbit_engine_runs`, `orbit_daily_snapshots` e `orbit_service_health`.
6. `supabase/bootstrap/enable_collector.sql` é somente uma consulta de auditoria; não precisa substituir placeholders nem colar segredos no SQL Editor.

## Segurança

- Nunca colar `service_role`, senha do banco ou token do coletor em conversa, HTML, JavaScript público ou commit.
- O navegador só deve receber a URL do projeto e a chave publicável (ou, temporariamente, a chave legada anon); a chave publicável é enviada no cabeçalho apikey, nunca como Bearer. RLS e views controlam o acesso. O token de cron fica no Supabase Vault e nas variáveis privadas da Edge Function.
- O coletor é protegido pelo cabeçalho `x-orbit-collector-token`.
- Os HTML originais e seus hashes são guardados no banco; observações por fonte não são apagadas.
- Falhas de fonte, bloqueio por robots e ausência de resultados são estados diferentes.

## Limitações que ainda exigem homologação

O coletor inicial precisa ser validado contra páginas atuais reais. A agenda inferida fica PROVISIONAL até existir regra VALIDATED; isso não impede a coleta nem os cálculos diários. O sistema não transforma consenso de agregadores em fonte oficial. O histórico antigo precisa ser migrado a partir de `legado_orbit/data/store/data.db` e dos arquivos brutos após a auditoria de conteúdo, cobertura, hashes e conflitos. Não importar o banco de previsões `data/lab/lab.db` como se fosse histórico de resultados.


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

Para operação de produção sem pausa automática e com backup diário, o projeto Supabase deve estar no Pro ou superior. O Pro atualmente começa em US$ 25/mês, com compute/uso sujeito à configuração e consumo; a página oficial lista backup diário com retenção de 7 dias. O Free pausa projetos após uma semana de inatividade e não inclui backup automático. O Pro mantém o projeto ativo e inclui backups diários, mas não oferece SLA contratual de uptime. Se “24/7” significar garantia contratual de disponibilidade e suporte premium 24×7×365, isso é recurso Enterprise, com preço sob consulta. Confirme o preço final e eventuais impostos/consumo antes de contratar.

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
4. Sem validar calendário, o motor já preregistra previsões PROVISIONAL usando horários observados recentemente. Quando você validar uma regra, ela passa a ter prioridade e as previsões ficam marcadas VALIDATED.
5. Homologue resultados com `orbit_confirm_event` individualmente ou use `orbit_confirm_range` somente depois de auditar todo o intervalo. A confirmação dispara a pontuação automática das previsões correspondentes.

O sistema não promove automaticamente um arquivo secundário a resultado oficial. Conflitos permanecem em conflito até serem resolvidos com evidência.

**Atenção à fonte Resultado Fácil:** o runner do GitHub recebeu HTTP 403 no teste ao vivo. O coletor registra esse caso como PARTIAL/HTTP_ERROR, sem promover dados. Após o backend subir, valide o primeiro acesso do Supabase Edge; se também receber 403, a fonte será desativada e substituída. O Jogo do Bicho e PixNoBicho passaram no teste ao vivo.

O deploy configura somente `ORBIT_COLLECTOR_TOKEN` como segredo customizado da Edge Function. `SUPABASE_URL` e `SUPABASE_SERVICE_ROLE_KEY` são variáveis gerenciadas pelo Supabase e não devem ser cadastradas como secrets customizados com prefixo `SUPABASE_`.

Não é obrigatório homologar o calendário para iniciar a operação: se não houver regras VALIDATED, o motor gera previsões marcadas PROVISIONAL a partir de horários observados recentemente. A coleta e as estatísticas diárias continuam; a classificação provisória fica explícita no painel e na avaliação.
