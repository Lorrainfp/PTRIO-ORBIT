# PT-RIO ORBIT — aplicação integrada

A aplicação nova está em `sistema/`; o legado permanece preservado em `legado_orbit/`. O painel apresenta resultados, próximos pré-registros, desempenho dos motores, laboratório e auditoria.

## Contrato operacional
- PT-RIO regular, Federal oficial e Desconhecido são universos separados.
- G1–G5 são posições individuais; TODOS é presença do grupo em qualquer uma das cinco posições do mesmo evento.
- Existem oito saídas de motor: frequência, trajetória, equilíbrio, dependência condicional, entropia/informação, tendências, validação preditiva e controle uniforme.
- Cada motor emite um único grupo principal por universo/horário/alvo. Top-3 é apenas auxiliar.
- O controle uniforme é baseline reproduzível; sintético→real é diagnóstico transversal e não é um motor de palpite.
- Scores e distribuições normalizadas não são probabilidades calibradas. Não há vantagem preditiva homologada.
- Pré-registros são imutáveis e avaliados somente após evento oficial confirmado; previsões tardias e dados futuros são excluídos.

## Estado de implantação
O painel consulta o backend central quando configurado e diferencia integração completa de parcial. O backend Supabase, as migrations e as Edge Functions estão versionados, mas não foram ativados em produção. A operação 24/7 depende de projeto Supabase, secrets, deploy e validação real. O coletor Federal independente ainda não está configurado; o painel deve mostrar esse universo como indisponível para coleta contínua até haver fonte autorizada e calendário próprio VALIDATED.

## Documentação oficial
- [DataBook e operação](DATABOOK_E_OPERACAO.md)
- [Instalação do backend central](INSTALACAO_BACKEND_CENTRAL.md)
- [Arquitetura](ARQUITETURA.md)
- [Livro técnico institucional](../docs/LIVRO_TECNICO_INSTITUCIONAL_ORBIT.md)
- [Status das correções pré-homologação](../docs/STATUS_CORRECOES_PRE_HOMOLOGACAO_2026-12-28.md)

## Verificações
- Testes SQL de apuração, identidade, coortes e palpite único.
- Testes Deno do catálogo dos oito motores e do corte temporal.
- Testes Python do bootstrap em blocos, comparação pareada, ajuste de Holm e mundos sintéticos.
- Validação Pages/HTML/JavaScript.
