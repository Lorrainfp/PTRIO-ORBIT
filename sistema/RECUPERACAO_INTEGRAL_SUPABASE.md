# Recuperação integral do Supabase — PT-RIO ORBIT

Este procedimento complementa o backup diário. O arquivo GPG contém dados sensíveis e deve permanecer privado.

## Conteúdo capturado

- PostgreSQL: roles, schema e dados da aplicação.
- Auth: dump explícito do schema `auth`, incluindo hashes de senha, identidades, fatores MFA e registros de sessão/token quando existentes. As tabelas de bootstrap `auth.instances` e `auth.schema_migrations` são recriadas pelo serviço de destino e não são copiadas.
- Vault: segredos descriptografados exportados para `vault-secrets.json`, mas somente dentro do tar criptografado com GPG. Na restauração, `scripts/backup_supabase_catalog.py restore-vault` os recria usando `vault.create_secret`, recriptografando-os no projeto de destino.
- Chave raiz de criptografia do projeto: resposta da Management API em `project-root-key.json`, guardada somente dentro do tar criptografado. Ela é necessária para recuperar valores cifrados com a chave raiz do projeto.
- Configuração PostgreSQL: versões/extensões, schemas, parâmetros não secretos, configurações por role/database, publicações, políticas RLS, jobs cron (sem o texto dos comandos) e nomes de segredos Vault.
- Storage: definições dos buckets, objetos e hashes SHA-256, exportados separadamente pela API.

## Restauração em um projeto novo

**Nunca restaure sobre o projeto de produção.** Crie ou selecione um projeto de destino vazio e confirme que ele está ativo.

1. Baixe o artefato GPG do bucket privado `orbit-backups` e confira o arquivo de checksum.
2. Descriptografe o arquivo com a passphrase `ORBIT_BACKUP_PASSPHRASE`, sem imprimir a passphrase nem o conteúdo dos arquivos.
3. Antes de importar dados cifrados, transfira a chave raiz do projeto de origem para o destino usando a Supabase Management API:
   `PUT https://api.supabase.com/v1/projects/$TARGET_PROJECT_REF/pgsodium`
   com o JSON de `project-root-key.json` no corpo e o token Supabase no cabeçalho Bearer. Faça isso somente em um projeto novo/vazio: substituir a chave de um projeto que já contém dados cifrados pode torná-los ilegíveis.
4. Prepare o Supabase local/destino com as extensões necessárias. Restaure, nesta ordem, `roles.sql`, `schema.sql`, `data.sql` e `auth-data.sql`.
5. Com uma conexão SQL para o destino, execute `python scripts/backup_supabase_catalog.py restore-vault --database-url "$TARGET_DB_URL" --secrets-file vault-secrets.json`. O comando verifica os segredos restaurados sem mostrá-los.
6. Restaure objetos Storage usando `scripts/backup_supabase_resources.py restore` com a URL e a chave de serviço do destino. O processo verifica os hashes dos objetos.
7. Reimplante as Edge Functions do repositório e cadastre novamente os segredos de execução do projeto. Reconfigure Auth, API keys, Realtime, integrações e settings de plataforma conforme o inventário e as telas de configuração do Supabase.
8. Execute os testes de integração e confirme Auth, Vault, Storage, extensões, cron e dados antes de liberar tráfego.

## Limites fora do backup lógico

A cópia lógica não cria nem configura um projeto Supabase, não recupera as API keys do projeto, as configurações de provedores OAuth/SMTP, políticas de rede, compute, add-ons, réplicas, integrações externas nem todos os parâmetros de plataforma. Esses itens exigem configuração/validação no projeto de destino.

A opção oficial **Restore to a new project** do Supabase é preferível quando disponível: ela replica o banco e a chave raiz de forma gerenciada, mas ainda exige reconfigurar recursos de plataforma e transferir objetos Storage. O recurso depende da disponibilidade/plano do Supabase.

## Segurança

- `auth-data.sql`, `vault-secrets.json` e `project-root-key.json` contêm material altamente sensível.
- Esses arquivos só podem existir temporariamente no runner e dentro do arquivo GPG criptografado. Não os publicar como artefatos avulsos, anexos, logs ou commits.
- A passphrase GPG e o token de acesso Supabase permanecem apenas nos segredos do GitHub Actions.
- A restauração de chave raiz altera a configuração criptográfica do projeto de destino; nunca execute contra produção ou um projeto já usado.
