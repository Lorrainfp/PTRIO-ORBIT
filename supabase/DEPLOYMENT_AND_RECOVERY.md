# Implantação e recuperação do PT-RIO ORBIT

## Regra de produção

A implantação do backend é manual e exige a confirmação literal `APPLY-PT-RIO-ORBIT` no workflow **Deploy backend central PT-RIO ORBIT**. O merge de uma branch, por si só, não aplica migrations nem publica Edge Functions. O workflow executa `supabase db push --remote --dry-run` e guarda a prévia das migrations antes de qualquer gravação. Depois do backup e do teste de restauração isolada, aplica as migrations, publica as Edge Functions e ativa os agendamentos. O job usa o ambiente GitHub `production`; configure proteção e revisores obrigatórios nas configurações do repositório.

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
- `ORBIT_BACKUP_PASSPHRASE` — senha exclusiva e forte para criptografar os backups; não reutilize a senha do banco.

O bucket privado `orbit-backups` também precisa existir no Supabase. A migration `202612280002_legacy_archive.sql` o cria como privado. O workflow de implantação verifica que o bucket existe e que `public=false` antes de prosseguir.

Não coloque nenhum desses valores no repositório, em issues, comentários ou logs. Nunca envie a senha de backup ao ChatGPT.

## Backup antes das migrations

O workflow **Deploy backend central PT-RIO ORBIT** gera:
- `roles.sql`: roles personalizados;
- `schema.sql`: estrutura incluída no dump da CLI;
- `data.sql`: dados incluídos no dump da CLI;
- `migrations-preview.txt`: prévia das migrations que seriam aplicadas.

O pacote é criptografado com GPG/AES-256 usando `ORBIT_BACKUP_PASSPHRASE`, enviado ao bucket privado `orbit-backups`, baixado novamente e comparado byte a byte com o arquivo enviado. O workflow então descriptografa o pacote e tenta restaurá-lo em uma instância Supabase local isolada, antes de executar qualquer migration remota. Se qualquer etapa falhar, a sequência de deploy é interrompida.

**Limite da validação:** o teste atual de restauração confirma que os SQL são aplicáveis e que a tabela `public.orbit_sources` contém ao menos um registro restaurado. Ele ainda não compara contagens e hashes de todas as tabelas entre origem e restauração, nem comprova recuperação integral do projeto.

## Backup diário

O workflow **Backup diário privado do banco PT-RIO ORBIT** é agendado para 04:37 UTC (01:37 no horário de Brasília) e também pode ser acionado manualmente. Ele exporta roles, schema e dados, criptografa o pacote, envia o arquivo e seu checksum para o bucket privado, baixa os objetos, confere o checksum e restaura em uma instância local isolada.

A limpeza dos artefatos antigos do GitHub Actions ocorre **somente depois** de o novo backup ter sido restaurado com sucesso. Se a criação ou a restauração falhar, os artefatos antigos não devem ser apagados.

## Limites de cobertura

O dump da CLI não é um backup integral do projeto Supabase. Schemas gerenciados como Auth e Storage, arquivos binários dos objetos do Storage, configurações do projeto, segredos, extensões gerenciadas e agendamentos externos exigem procedimentos próprios. O conteúdo do bucket `orbit-backups` protege os dumps SQL criptografados; ele não é uma cópia de todos os objetos de Storage da aplicação.

Portanto:
- não declarar recuperação integral homologada com base apenas no teste atual;
- manter os mecanismos de backup/PITR oferecidos pelo plano Supabase, quando disponíveis;
- planejar e registrar um ensaio de recuperação em projeto descartável que inclua Auth, Storage, permissões, extensões, Vault/cron e contagens completas;
- preservar os arquivos originais e não restaurar sobre produção durante um teste.

## Verificação manual do pacote

Após obter o arquivo criptografado do bucket e seu checksum, confira o checksum:

```bash
sha256sum -c <arquivo>.sha256
```

Descriptografe com a senha exclusiva de backup:

```bash
gpg --batch --yes --pinentry-mode loopback --passphrase "$ORBIT_BACKUP_PASSPHRASE" --decrypt --output database-backup.tar.gz database-backup.tar.gz.gpg
tar -xzf database-backup.tar.gz
```

Confirme que `roles.sql`, `schema.sql` e `data.sql` estão presentes. Não publique nem compartilhe o pacote descriptografado.

## Recuperação

Não execute `supabase db reset --remote` em produção. Esse comando é destrutivo.

O pacote permite reconstruir os objetos e dados cobertos pelo dump em um projeto de recuperação compatível, usando `psql` na ordem roles → schema → data, após revisar o conteúdo e preparar o destino. A recuperação de Auth, Storage, objetos binários, extensões e configurações gerenciadas exige procedimentos próprios do Supabase.

**Não existe rollback automático das migrations neste workflow.** Se uma migration falhar, preserve o backup, os logs e o estado do banco. Avalie uma migration corretiva ou uma restauração em projeto separado antes de qualquer ação sobre produção.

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
