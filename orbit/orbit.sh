#!/usr/bin/env bash
# PT-RIO ORBIT - rotina automatica na nuvem (GitHub Actions). TESTE / NAO HOMOLOGADO.
# Uso: bash orbit/orbit.sh [auto|manha|coleta|noite|diagnostico]
#   manha        registra os palpites do dia e manda palpites + painel no Telegram
#   coleta       coleta, pontua e registra o que faltar (avisa no Telegram se pontuar ou falhar)
#   noite        como coleta, mais os resultados do dia + painel no Telegram
#   diagnostico  NAO altera dados: testa se este servidor alcanca os sites e o Telegram
#   auto         escolhe pelo horario de Sao Paulo (05-08h manha, 23-01h noite, resto coleta)
# PTRIO_HOJE e PTRIO_AGORA existem so para testes.
set -Eeuo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1
export TZ="${TZ:-America/Sao_Paulo}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RT="$ROOT/runtime"; STORE="$ROOT/data/store"; LAB="$ROOT/data/lab"; RAW="$ROOT/data/raw_in"; SITE="$ROOT/site"
MODO="${1:-auto}"
HOJE="${PTRIO_HOJE:-$(date +%F)}"; AGORA="${PTRIO_AGORA:-$(date +%H:%M)}"
T="$(mktemp -d)"; OUT="$T/ciclo.txt"
mkdir -p "$RAW" "$SITE" "$HOME/.ptrio_segredos"
TG=0
if [ -n "${TG_TOKEN:-}" ] && [ -n "${TG_CHAT:-}" ]; then
  python3 - <<'PY'
import json, os
p = os.path.expanduser("~/.ptrio_segredos/telegram.json")
fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    json.dump({"token": os.environ["TG_TOKEN"], "chat_id": int(os.environ["TG_CHAT"])}, f)
PY
  TG=1
else
  echo "AVISO: Telegram nao configurado (secrets ausentes)"
fi
tg() { if [ "$TG" = 1 ]; then python3 "$RT/ptrio_telegram.py" enviar "$1" || true; fi; }
tgf() { if [ "$TG" = 1 ]; then python3 "$ROOT/orbit/tg_arquivo.py" "$1" "$2" || true; fi; }
ciclo_py() { python3 "$RT/ptrio_ciclo.py" "$RT" "$RT" "$STORE" "$LAB" "$RAW" "$@"; }
cal_py() { python3 "$RT/ptrio_ciclo_cal.py" "$RT" "$RT" "$STORE" "$LAB" "$RAW" "$@"; }
if ! ( cd "$RT" && sha256sum -c SHA256SUMS --quiet ); then
  echo "ERRO: codigo do laboratorio difere de runtime/SHA256SUMS"
  tg "PT-RIO ALERTA (nuvem): codigo do laboratorio alterado; rotina nao executada"
  exit 3
fi
if [ "$MODO" = auto ]; then
  H=$((10#${AGORA%%:*}))
  if [ "$H" -ge 5 ] && [ "$H" -le 8 ]; then MODO=manha
  elif [ "$H" -ge 23 ] || [ "$H" -le 1 ]; then MODO=noite
  else MODO=coleta; fi
fi
case "$MODO" in manha|coleta|noite|diagnostico) ;; *) echo "modo invalido: $MODO"; exit 2 ;; esac

if [ "$MODO" = diagnostico ]; then
  echo "== diagnostico (nao altera dados) =="
  echo "python: $(python3 --version 2>&1) | agora: $(date '+%F %H:%M %Z')"
  python3 "$RT/ptrio_coletor.py" "$T/amostra" 1 2>&1 | tee "$T/col.txt" || true
  OKS="$(grep -o "'salvos': [0-9]*" "$T/col.txt" | grep -o '[0-9]*' | head -1 || true)"; OKS="${OKS:-0}"
  ST="$(ciclo_py status 2>&1 || true)"; echo "$ST"
  if [ "$OKS" -ge 2 ]; then R="fontes: ALCANCADAS ($OKS paginas salvas na amostra)"
  else R="fontes: PROBLEMA (so $OKS pagina(s) salva(s); esperado 2)"; fi
  echo "$R"
  tg "PT-RIO nuvem | diagnostico $(date '+%d/%m %H:%M')"$'\n'"$R"$'\n'"$(printf '%s\n' "$ST" | grep -E '^(dados|store):' || true)"
  [ "$OKS" -ge 2 ] || exit 2
  exit 0
fi

main() {
  set -Eeo pipefail
  echo "== PT-RIO ORBIT | modo $MODO | $HOJE $AGORA =="
  local DIAS=3 SLOTS="" s
  [ "$MODO" = noite ] && DIAS=4
  python3 "$RT/ptrio_coletor.py" "$RAW/COLETA_AUTOMATICA" "$DIAS"
  ciclo_py atualizar
  ciclo_py pontuar
  ciclo_py backtest
  ciclo_py status
  echo "== palpites ao vivo (sorteios que faltam hoje) =="
  if SLOTS="$(python3 "$RT/ptrio_horarios.py" "$RAW/COLETA_AUTOMATICA" "$HOJE")"; then
    echo "horarios de hoje (pagina do PixNoBicho): $SLOTS"
  elif [ "$(date -d "$HOJE" +%u)" -le 5 ]; then
    SLOTS="09:00 11:00 14:00 16:00 18:00 21:00"
    echo "AVISO: sem pagina de horarios de hoje; usando os 6 padrao de segunda a sexta"
  else
    SLOTS=""
    echo "AVISO: sem pagina de horarios e hoje nao e dia util: nenhum palpite registrado"
  fi
  export PTRIO_SLOTS_EXTRA="$SLOTS"
  for s in $SLOTS; do
    [[ "$s" > "$AGORA" ]] || continue
    if cal_py prever "$HOJE" "$s" > "$T/p_$s.txt" 2>&1; then
      echo "$HOJE $s | gap_v1 G1: $(awk '/alvo G1/{g=1} g && /gap_v1/{sub(/.*-> */,""); print; exit}' "$T/p_$s.txt")"
    else
      echo "$HOJE $s: $(head -n1 "$T/p_$s.txt")"
    fi
  done
  python3 "$RT/ptrio_hipotese.py" "$RT" "$LAB" avaliar
}

set +e
main 2>&1 | tee "$OUT"
RC="${PIPESTATUS[0]}"
set -e
if [ "$RC" != 0 ]; then
  tg "PT-RIO ALERTA (nuvem, $MODO): rotina falhou em $(date '+%d/%m %H:%M')"$'\n'"$(tail -n 4 "$OUT")"
fi
python3 "$RT/ptrio_painel.py" "$LAB/lab.db" "$STORE/data.db" "$OUT" "$SITE/index.html" html || echo "AVISO: painel nao gerado"
python3 "$ROOT/orbit/estado.py" "$ROOT" "$MODO" "$RC" || echo "AVISO: ESTADO.md nao gerado"
if [ "$RC" = 0 ]; then
  case "$MODO" in
    manha|noite)
      tg "$(python3 "$RT/ptrio_painel.py" "$LAB/lab.db" "$STORE/data.db" "$OUT" /dev/null "$MODO")"
      F="$T/painel_ptrio_$(date +%Y%m%d_%H%M).html"; cp "$SITE/index.html" "$F"
      tgf "$F" "Painel PT-RIO $(date '+%d/%m %H:%M')" ;;
    coleta)
      SC="$(grep -oE "pontuar: \{'scored': [0-9]+" "$OUT" | grep -oE '[0-9]+$' | head -1 || true)"
      if [ "${SC:-0}" -gt 0 ]; then
        tg "PT-RIO | $SC palpite(s) conferido(s)"$'\n'"$(python3 "$RT/ptrio_painel.py" "$LAB/lab.db" "$STORE/data.db" "$OUT" /dev/null noite)"
      fi ;;
  esac
fi
exit "$RC"
