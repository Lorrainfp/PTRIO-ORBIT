#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

command -v python3 >/dev/null 2>&1 || {
  echo "ERRO: python3 não está disponível no ambiente Workers Builds." >&2
  exit 1
}
test -f data/store/data.db || {
  echo "ERRO: banco data/store/data.db não encontrado." >&2
  exit 1
}
test -f data/lab/lab.db || {
  echo "ERRO: banco data/lab/lab.db não encontrado." >&2
  exit 1
}

OUT="$ROOT/dist"
mkdir -p "$OUT"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "[1/4] Python:"
python3 --version

echo "[2/4] Testes da Nova Central:"
python3 -m unittest nova_orbit.test_core nova_orbit.test_universes nova_orbit.test_strategies -v

echo "[3/4] Transferência isolada dos bancos e geração do HTML:"
python3 -m nova_orbit.cli --db "$TMP/nova-orbit-build.db" transfer \
  --root "$ROOT" \
  --out "$OUT/index.html"

echo "[4/4] Verificação do artefato:"
test -s "$OUT/index.html"
grep -q "PT-RIO ORBIT · Nova Central" "$OUT/index.html"
printf 'OK: %s (%s bytes)\n' "$OUT/index.html" "$(wc -c < "$OUT/index.html")"
