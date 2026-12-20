#!/usr/bin/env bash
# Compacta os brutos (HTML) em tar.gz SEM apagar originais e testa a restauracao.
# Uso: bash orbit/backup_raw.sh [diretorio_de_saida]
set -euo pipefail
OUT="${1:-${TMPDIR:-/tmp}/ptrio_raw}"
mkdir -p "$OUT"
RAW_DIRS=()
for d in data/raw_in data/store/raw; do
  if [ -d "$d" ]; then
    RAW_DIRS+=("$d")
  fi
done
if [ "${#RAW_DIRS[@]}" -eq 0 ]; then
  echo "sem diretorios de brutos; nada a fazer"
  exit 0
fi
TAR_FILE="$OUT/ptrio_raw_$(date -u +%Y%m%d).tar.gz"
tar -czf "$TAR_FILE" "${RAW_DIRS[@]}"
LIST="$OUT/orig.list"
: > "$LIST"
for d in "${RAW_DIRS[@]}"; do
  find "$d" -type f -print >> "$LIST"
done
sort -o "$LIST" "$LIST"
N="$(wc -l < "$LIST" | tr -d ' ')"
echo "originais: $N arquivos; compactado: $TAR_FILE ($(du -h "$TAR_FILE" | cut -f1))"
REST="$OUT/restore"
rm -rf "$REST"
mkdir -p "$REST"
tar -xzf "$TAR_FILE" -C "$REST"
falhas=0
while IFS= read -r f; do
  if ! cmp -s "$f" "$REST/$f"; then
    echo "DIFERENTE: $f"
    falhas=$((falhas + 1))
  fi
done < "$LIST"
if [ "$falhas" -ne 0 ]; then
  echo "ERRO: $falhas arquivos diferentes apos restauracao"
  exit 1
fi
echo "restauracao OK: $N arquivos identicos (originais preservados)"
