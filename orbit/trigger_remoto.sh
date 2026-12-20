#!/usr/bin/env bash
# Dispara a rotina na nuvem via GitHub API (gatilho externo manual/agendado no celular).
# Uso: PTRIO_PAT=... bash orbit/trigger_remoto.sh [auto|diagnostico|convite]
# O token NAO fica no repositorio: passe por variavel de ambiente (ou ~/.ptrio_pat com chmod 600).
set -euo pipefail
REPO="${PTRIO_REPO:-Lorrainfp/PTRIO-ORBIT}"
MODO="${1:-auto}"
case "$MODO" in
  auto|diagnostico|convite) ;;
  *) echo "ERRO: modo invalido: $MODO (use auto, diagnostico ou convite)"; exit 2 ;;
esac
: "${PTRIO_PAT:?defina PTRIO_PAT (token fine-grained com Actions: read/write no repositorio)}"
curl -fsS -X POST \
  -H "Authorization: Bearer $PTRIO_PAT" \
  -H "Accept: application/vnd.github+json" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  -H "Content-Type: application/json" \
  "https://api.github.com/repos/$REPO/actions/workflows/orbit.yml/dispatches" \
  -d "{\"ref\":\"main\",\"inputs\":{\"modo\":\"$MODO\"}}"
echo
echo "dispatch enviado (modo=$MODO)"
