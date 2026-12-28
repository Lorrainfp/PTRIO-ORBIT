# PT-RIO ORBIT

O sistema novo está em `sistema/`. A versão anterior foi preservada em `legado_orbit/`; não é executada pelo painel novo.

## Acessos

- [Abrir o painel publicado](https://lorrainfp.github.io/PTRIO-ORBIT/)
- [DataBook: arquitetura, fluxos e critérios de homologação](sistema/DATABOOK_E_OPERACAO.md)
- [Instalação do backend central 24/7](sistema/INSTALACAO_BACKEND_CENTRAL.md)
- [README técnico da aplicação](sistema/README.md)

## Arquitetura de produção

- GitHub Pages: interface web.
- Supabase PostgreSQL: banco central, histórico, evidências, quarentena, previsões e snapshots.
- Supabase Cron + Edge Functions: coleta a cada 5 minutos e motores diários às 00:15 (Brasília).
- Workflows GitHub: implantação, migração histórica, backfills 1994–2026 e backup privado.
- Resultados de arquivo secundário permanecem como candidatos; só eventos homologados entram nos indicadores oficiais.

**Importante:** o código de infraestrutura está versionado, mas o backend só entra em produção depois de criar o projeto Supabase, configurar as variáveis/segredos descritos em `sistema/INSTALACAO_BACKEND_CENTRAL.md` e executar o SQL de ativação.
