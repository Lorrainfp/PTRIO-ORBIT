#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
python3 -m unittest orbit.test_pacote_0048 -v
python3 orbit/dashboard.py . site
test -s site/index.html
test -s site/exports/previsoes_live.csv
test -s site/exports/resultados_limpos.csv
grep -q "Pacote 0048" site/index.html
grep -q "Teste de uniformidade dos grupos" site/index.html
echo "OK: 0048 validado e painel gerado"
