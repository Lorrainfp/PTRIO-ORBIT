# Backend central — instalação e ativação

O backend usa Supabase PostgreSQL + Edge Function + pg_cron. O painel continua no GitHub Pages. O banco central não é o IndexedDB do navegador.

## Por que esta infraestrutura

GitHub Pages é apenas hospedagem estática. GitHub Actions agendado não é um serviço contínuo confiável: o próprio GitHub avisa que os horários agendados podem atrasar e execuções podem ser descartadas sob carga; em repositórios públicos, agendamentos podem ser desativados após 60 dias sem atividade. Por isso, o agendador de produção será o pg_cron do banco.

Para operação 24/7 sem pausa automática, use projeto Supabase em plano pago. Projetos Free podem ser pausados por inatividade e não têm backup automático diário. O plano pago oferece backups diários conforme o plano contratado.

## Recursos já preparados no repositório

- `supabase/migrations/202612280001_orbit_core.sql`: banco central, evidências, observações por fonte, eventos, G1–G5, quarentena, calendário, referências sintéticas, oito motores, previsões, snapshots e auditoria.
- `supabase/functions/collect-pt-rio/index.ts`: coletor inicial das fontes web PT-RIO (OJOGODOBICHO, Resultado Fácil e PixNoBicho), respeitando robots.txt, guardando HTML/hash e reconciliando por consenso de fontes.
- `.github/workflows/deploy-orbit-backend.yml`: implantação automática de migrações e coletor quando os segredos GitHub estiverem configurados.
- `supabase/bootstrap/enable_collector.sql`: agenda o coletor a cada cinco minutos.

**Regra de segurança dos dados:** consenso entre fontes secundárias é marcado como `CONSENSUS_SECONDARY`, nunca como `OFFICIAL_CONFIRMED`. A confirmação oficial é uma etapa explícita e auditada. Federal permanece separado; este primeiro coletor só coleta PTI regular.

## O que você precisa configurar uma única vez

1. Criar um projeto Supabase em plano que não pause por inatividade. Guarde a senha do banco.
2. No GitHub, abrir Settings → Secrets and variables → Actions → New repository secret e criar:
   - `SUPABASE_ACCESS_TOKEN`: token pessoal do Supabase.
   - Variable `SUPABASE_PROJECT_REF` (Settings → Secrets and variables → Actions → Variables): identificador do projeto.
   - `SUPABASE_DB_PASSWORD`: senha do banco definida ao criar o projeto.
   - `SUPABASE_SERVICE_ROLE_KEY`: chave secreta de serviço do projeto (nunca publicar no código).
   - `ORBIT_COLLECTOR_TOKEN`: token aleatório longo, exclusivo para o cron.
3. O push deste repositório fará o workflow aplicar a migração e publicar a Edge Function.
4. Abrir Supabase → SQL Editor, abrir o arquivo `supabase/bootstrap/enable_collector.sql`, substituir os dois marcadores pelo Project Ref e pelo mesmo `ORBIT_COLLECTOR_TOKEN`, e executar uma única vez.
5. Confirmar em Supabase → Database → Extensions que `pg_cron`, `pg_net` e Vault estão disponíveis.
6. Conferir `cron.job`, `cron.job_run_details`, `orbit_collector_runs` e `orbit_service_health`.

## Segurança

- Nunca colar `service_role`, senha do banco ou token do coletor em conversa, HTML, JavaScript público ou commit.
- O navegador só deve receber URL do projeto e chave anon/public; RLS e views controlam o acesso.
- O coletor é protegido pelo cabeçalho `x-orbit-collector-token`.
- Os HTML originais e seus hashes são guardados no banco; observações por fonte não são apagadas.
- Falhas de fonte, bloqueio por robots e ausência de resultados são estados diferentes.

## Limitações que ainda exigem homologação

O coletor inicial precisa ser validado contra páginas atuais reais e o calendário por vigência. Não transforma consenso de agregadores em fonte oficial. O histórico antigo precisa ser migrado a partir de `legado_orbit/data/store/data.db` e dos arquivos brutos após a auditoria de conteúdo, cobertura, hashes e conflitos. Não importar o banco de previsões `data/lab/lab.db` como se fosse histórico de resultados.
