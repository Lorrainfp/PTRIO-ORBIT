# Implantação e recuperação do PT-RIO ORBIT

## Regra de produção

A implantação do backend é manual e exige a confirmação literal `APPLY-PT-RIO-ORBIT` no workflow **Deploy backend central PT-RIO ORBIT**. O merge da branch, por si só, não aplica migrations nem publica Edge Functions. O workflow executa `supabase db push --remote --dry-run` e guarda a lista de migrations previstas antes de qualquer gravação. O job usa o ambiente GitHub `production`; configure proteção e revisores obrigatórios nas configurações do repositório antes de habilitar a implantação.

O painel é publicado por um gatilho `workflow_run` somente quando o workflow de backend termina com sucesso na branch `main`; o acionamento manual do workflow Pages executa apenas validações e não publica. A configuração exige `SUPABASE_PROJECT_REF` e uma das variáveis `SUPABASE_PUBLISHABLE_KEY` ou `SUPABASE_ANON_KEY`; se faltar, o deploy do Pages falha em vez de publicar uma tela sem backend.

## Pré-requisitos no GitHub

Repository variables:
- `SUPABASE_PROJECT_REF`
- `SUPABASE_PUBLISHABLE_KEY` ou `SUPABASE_ANON_KEY`

Repository secrets:
- `SUPABASE_ACCESS_TOKEN`
- `SUPABASE_DB_PASSWORD`
- `SUPABASE_SERVICE_ROLE_KEY`
- `ORBIT_COLLECTOR_TOKEN`

Não coloque nenhum desses valores no repositório, em issues, comentários ou logs.

## Backup automático antes das migrations

Antes de executar `supabase db push`, o workflow gera três arquivos:

- `roles.sql`: roles personalizados;
- `schema.sql`: estrutura dos schemas da aplicação;
- `data.sql`: dados, em formato COPY.

O workflow verifica se os três arquivos existem e se o dump de schema não está vazio, empacota-os, criptografa o pacote com AES-256 via GPG usando o segredo `SUPABASE_DB_PASSWORD`, testa a descriptografia e o conteúdo do arquivo, gera `SHA256SUMS` e envia apenas o pacote criptografado, a prévia de migrations e os checksums como artefato `orbit-predeploy-backup-<run_id>`, com retenção de 30 dias. Se o dump, a prévia, a criptografia, a validação ou o upload falhar, a etapa de implantação não continua. A mesma senha do banco usada no momento do backup é necessária para descriptografá-lo.

**Limite importante:** o dump da CLI exclui schemas gerenciados pelo Supabase, como Auth e Storage, e schemas criados por extensões. Portanto, esse artefato é uma cópia de segurança do banco de aplicação, não um backup integral do projeto Supabase nem dos objetos armazenados no Storage. A rotina verifica criptografia, integridade e conteúdo do pacote, mas não executa uma restauração integral em um projeto isolado. Antes de declarar recuperação homologada, é obrigatório realizar e registrar um ensaio de restauração em projeto descartável, incluindo validação de permissões e contagens. Para recuperação integral, use também os mecanismos de backup/PITR disponíveis no plano do projeto.

## Verificação do backup

1. Abra o workflow de implantação que criou o artefato.
2. Baixe `orbit-predeploy-backup-<run_id>`.
3. Verifique os arquivos públicos do artefato:

```bash
sha256sum -c SHA256SUMS
```

4. Com a senha do banco que estava configurada quando o backup foi criado, descriptografe o pacote:

```bash
gpg --batch --yes --pinentry-mode loopback --passphrase "$SUPABASE_DB_PASSWORD" --decrypt --output database-backup.tar.gz database-backup.tar.gz.gpg
tar -xzf database-backup.tar.gz
```

5. Confirme que `roles.sql`, `schema.sql` e `data.sql` estão presentes. A prévia `migrations-preview.txt` registra quais migrations o CLI pretendia aplicar.



## Recuperação

Não execute `supabase db reset --remote` em produção. Esse comando é destrutivo.

O artefato permite reconstruir os objetos e dados de aplicação em um projeto de recuperação compatível, usando a ferramenta `psql` e a ordem roles → schema → data, após revisar o dump e preparar o projeto de destino. A restauração integral de Auth, Storage, extensões e configurações gerenciadas exige procedimentos próprios do Supabase. O pacote contém dados da aplicação e deve permanecer em armazenamento controlado; não publique o pacote descriptografado.

**Não existe rollback automático das migrations neste workflow.** Se uma migration falhar, o workflow interrompe a sequência antes da publicação das funções e do painel. Preserve o artefato, os logs e o estado do banco; avalie a migration corretiva ou a restauração em projeto separado antes de qualquer ação sobre produção.

## Evidências após a implantação

A conclusão do workflow, isoladamente, não prova operação contínua. Depois da implantação, verificar separadamente:

- resposta autenticada e rejeição sem token das Edge Functions;
- execução do coletor e registro das etapas;
- execução dos oito motores;
- previsões pré-registradas antes do horário do resultado;
- resultado confirmado, vínculo de apuração e telemetria;
- agendamentos no `pg_cron` e segredos no Vault;
- painel público consultando as views aprovadas.

Plano Free do Supabase não constitui garantia de disponibilidade contínua 24/7.
