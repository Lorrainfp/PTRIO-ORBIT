#!/usr/bin/env bash
# PT-RIO ORBIT — baixa o PDF de passagem e um arquivo completo do codigo/dados versionados.
# Requer: git, gh autenticado e acesso ao repositorio.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

for cmd in git gh sha256sum python3; do
  command -v "$cmd" >/dev/null 2>&1 || {
    echo "ERRO: comando ausente: $cmd"
    exit 2
  }
done

REMOTE="$(git remote get-url origin 2>/dev/null || true)"
case "$REMOTE" in
  https://github.com/*|git@github.com:*)
    REPO="$(printf '%s' "$REMOTE" | sed -E 's#^https://github.com/##; s#^git@github.com:##; s#\.git$##')"
    ;;
  *)
    echo "ERRO: origin nao aponta para github.com."
    exit 2
    ;;
esac

if ! gh auth status >/dev/null 2>&1; then
  echo "ERRO: GitHub CLI sem autenticacao. Execute: gh auth login"
  exit 2
fi

if [ -d "$HOME/storage/downloads" ]; then
  DEST_BASE="$HOME/storage/downloads"
elif [ -d "$HOME/Downloads" ]; then
  DEST_BASE="$HOME/Downloads"
else
  DEST_BASE="$HOME"
fi

STAMP="$(date +%Y%m%d_%H%M%S)"
OUT="$DEST_BASE/PT-RIO_ORBIT_TRANSFERENCIA_$STAMP"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$OUT"

echo "1/5 — Atualizando somente as referencias remotas (sem alterar arquivos locais)..."
git fetch --no-tags origin main
MAIN_SHA="$(git rev-parse origin/main)"

echo "2/5 — Localizando a ultima execucao bem-sucedida que publicou os documentos..."
RUN_ID="$(gh run list --workflow orbit.yml --branch main --status success --limit 1 --json databaseId --jq '.[0].databaseId // empty')"
if [ -z "$RUN_ID" ]; then
  echo "ERRO: nao encontrei execucao bem-sucedida do workflow orbit.yml."
  exit 3
fi
RUN_SHA="$(gh run view "$RUN_ID" --json headSha --jq '.headSha')"
if [ "$RUN_SHA" != "$MAIN_SHA" ]; then
  echo "ERRO: o PDF publicado ainda nao corresponde ao main atual."
  echo "main: $MAIN_SHA"
  echo "run:  $RUN_SHA"
  echo "Aguarde a rotina de documentos do main terminar e execute novamente."
  exit 4
fi

ARTIFACT="$(gh api "repos/$REPO/actions/runs/$RUN_ID/artifacts" --jq '.artifacts[] | select(.name | startswith("ptrio-documentos-")) | .name' | head -n 1)"
if [ -z "$ARTIFACT" ]; then
  echo "ERRO: a execucao $RUN_ID nao contem o artefato ptrio-documentos."
  exit 5
fi

echo "3/5 — Baixando o PDF oficial do sistema..."
mkdir -p "$TMP/artifact"
gh run download "$RUN_ID" --name "$ARTIFACT" --dir "$TMP/artifact"
PDF="$(find "$TMP/artifact" -type f -name 'ptrio_sistema.pdf' -print -quit)"
if [ -z "$PDF" ] || [ ! -s "$PDF" ]; then
  echo "ERRO: ptrio_sistema.pdf ausente ou vazio no artefato."
  exit 6
fi
head -c 5 "$PDF" | grep -q '%PDF-' || {
  echo "ERRO: o arquivo baixado nao tem cabecalho PDF valido."
  exit 6
}
cp "$PDF" "$OUT/PT-RIO_ORBIT_PASSAGEM_IA.pdf"

for name in ptrio_documentos.zip manifesto_artefatos.json manifesto_artefatos.txt index.html critica.html forense.html; do
  src="$(find "$TMP/artifact" -type f -name "$name" -print -quit)"
  if [ -n "$src" ] && [ -s "$src" ]; then
    cp "$src" "$OUT/$name"
  fi
done

echo "4/5 — Empacotando o codigo e os dados versionados do main..."
git archive --format=zip --output="$OUT/PT-RIO_ORBIT_CODIGO_DADOS_MAIN.zip" origin/main
git rev-parse origin/main > "$OUT/COMMIT_MAIN.txt"
printf 'workflow_run=%s\nartifact=%s\ncommit=%s\n' "$RUN_ID" "$ARTIFACT" "$MAIN_SHA" > "$OUT/ORIGEM.txt"

echo "5/5 — Conferindo integridade dos arquivos..."
(
  cd "$OUT"
  sha256sum * > CHECKSUMS_SHA256.txt
)
python3 - "$OUT/PT-RIO_ORBIT_CODIGO_DADOS_MAIN.zip" <<'PY'
import sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    bad = z.testzip()
    if bad:
        raise SystemExit("ZIP corrompido: " + bad)
PY
test -s "$OUT/PT-RIO_ORBIT_PASSAGEM_IA.pdf"

echo
echo "TRANSFERENCIA CONCLUIDA"
echo "Pasta: $OUT"
echo "PDF:   $OUT/PT-RIO_ORBIT_PASSAGEM_IA.pdf"
echo "ZIP:   $OUT/PT-RIO_ORBIT_CODIGO_DADOS_MAIN.zip"
echo "Commit: $MAIN_SHA"
echo "Hashes: $OUT/CHECKSUMS_SHA256.txt"
