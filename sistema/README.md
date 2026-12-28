# PT-RIO ORBIT — aplicação nova

Aplicação independente em `sistema/`; o projeto anterior fica preservado em `legado_orbit/` e não é importado nem executado.

- Histórico Oficial é a fonte de verdade; PTI e Federal são universos separados.
- Laboratório usa referências sintéticas já calculadas, sem gerar mundos artificiais na rotina.
- Oito motores independentes: seis modelos descritivos/condicionais, um diagnóstico sintético→real com referências históricas globais e um baseline aleatório uniforme. Calibrações sintéticas específicas por motor ainda precisam ser homologadas; o sistema não inventa essas referências.
- G1–G5 são posições; TODOS é agregado, não sexto prêmio. A seleção principal é de dois grupos; Top 3 fica como alternativa separada.
- A interface inclui Modo REAL, filtros, gráfico de 25 grupos, ranking, importação CSV, IndexedDB local e exportação JSON.

**Estado atual:** a interface está preparada para consultar o backend Supabase. O esquema PostgreSQL, o coletor, o processamento diário dos oito motores e a migração idempotente do acervo legado já estão versionados. Eles ainda não estão ativos em produção porque é necessário conectar um projeto Supabase e ativar o cron. A base histórica existente cobre apenas 01/11/2026 a 27/12/2026; não representa anos completos.

## Documentação operacional

- [DataBook, fluxogramas, contrato de dados e critérios de operação 24/7](DATABOOK_E_OPERACAO.md)

- [Instalação do backend central e ativação 24/7](INSTALACAO_BACKEND_CENTRAL.md)
