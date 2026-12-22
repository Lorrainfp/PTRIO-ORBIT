#!/usr/bin/env bash
# PT-RIO ORBIT 1.1 - rotina automatica na nuvem (GitHub Actions).
# Uso: bash orbit/orbit.sh [auto|diagnostico|convite]
#   auto         coleta, pontua, gera antecipadamente os palpites de todos os horarios futuros validos de hoje, atualiza o painel e avisa no Telegram
#   diagnostico  NAO altera dados: testa as fontes e o Telegram
#   convite      responde a quem escreveu ao bot com o proprio ID de chat (para autorizar novos destinatarios)
# PTRIO_HOJE, PTRIO_AGORA e PTRIO_JANELA_MIN existem para testes e ajuste.
set -Eeuo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1
export TZ="${TZ:-America/Sao_Paulo}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
RT="$ROOT/runtime"; ORB="$ROOT/orbit"; STORE="$ROOT/data/store"; LAB="$ROOT/data/lab"; RAW="$ROOT/data/raw_in"
SITE="$ROOT/site"; STATE="$ROOT/data/state.json"; RUNS="$ROOT/data/runs.jsonl"
MODO="${1:-auto}"
HOJE="${PTRIO_HOJE:-$(date +%F)}"; AGORA="${PTRIO_AGORA:-$(date +%H:%M)}"; JAN="${PTRIO_JANELA_MIN:-60}"
T="$(mktemp -d)"; OUT="$T/ciclo.txt"; T0="$(date +%s)"
mkdir -p "$RAW" "$SITE"
export TG_TOKEN="${TG_TOKEN:-}" TG_CHAT="${TG_CHAT:-}"
TG=0
if [ -n "$TG_TOKEN" ] && [ -n "$TG_CHAT" ]; then TG=1; else echo "AVISO: Telegram nao configurado (secrets ausentes)"; fi
tg() { if [ "$TG" = 1 ]; then python3 "$ORB/tg.py" msg "$1" || true; fi; }
ciclo_py() { python3 "$RT/ptrio_ciclo.py" "$RT" "$RT" "$STORE" "$LAB" "$RAW" "$@"; }
cal_py() { python3 "$RT/ptrio_ciclo_cal.py" "$RT" "$RT" "$STORE" "$LAB" "$RAW" "$@"; }
if ! ( cd "$RT" && sha256sum -c SHA256SUMS >/dev/null 2>&1 ); then
  echo "ERRO: codigo do laboratorio difere do registrado (runtime/SHA256SUMS); rotina nao executada"
  tg "PT-RIO ALERTA (nuvem): codigo do laboratorio difere do registrado; rotina nao executada"
  python3 "$ORB/extras.py" runlog "$RUNS" "$MODO" 3 "$(( $(date +%s) - T0 ))" || true
  exit 3
fi
case "$MODO" in auto|diagnostico|convite) ;; manha|coleta|noite) MODO=auto ;; *) echo "modo invalido: $MODO"; exit 2 ;; esac
if [ "$MODO" = convite ]; then python3 "$ORB/tg.py" quem; exit 0; fi
if [ "$MODO" = diagnostico ]; then
  echo "== diagnostico (nao altera dados) =="
  echo "python: $(python3 --version 2>&1) | agora: $(date '+%F %H:%M %Z')"
  python3 "$RT/ptrio_coletor.py" "$T/amostra" 1 | tee "$T/col.txt"
  echo "== COLETA_LOG =="; cat "$T/amostra/COLETA_LOG.jsonl" 2>/dev/null || true
  ST="$(ciclo_py status 2>&1)"; echo "$ST"
  OKS="$(grep -o "'salvos': [0-9]*" "$T/col.txt" | grep -o '[0-9]*$' || true)"; OKS="${OKS:-0}"
  if [ "$OKS" -ge 1 ]; then R="a fonte respondeu ($OKS paginas)"; else R="ATENCAO: nenhuma pagina coletada (fonte bloqueada ou fora do ar?)"; fi
  echo "RESULTADO: $R"
  tg "PT-RIO nuvem | diagnostico $(date '+%d/%m %H:%M')"$'\n'"$R"$'\n'"$(printf '%s\n' "$ST" | grep -E '^(dados|store):' || true)"
  [ "$OKS" -ge 1 ] || exit 2
  exit 0
fi

main() {
  set -Eeo pipefail
  echo "== PT-RIO ORBIT 1.1 | $HOJE $AGORA =="
  local H=$((10#${AGORA%%:*})) DIAS=2 SLOTS="" s dt now_s
  if [ "$H" -ge 23 ] || [ "$H" -le 1 ]; then DIAS=4; fi
  python3 "$RT/ptrio_coletor.py" "$RAW/COLETA_AUTOMATICA" "$DIAS"
  ciclo_py atualizar
  ciclo_py pontuar
  ciclo_py backtest
  echo "== X5 | backfill walk-forward P1..P5 + agregado =="
  X5_START="$(python3 -c 'import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); r=c.execute("SELECT MIN(draw_date) FROM preds").fetchone(); c.close(); print(r[0] or "")' "$LAB/lab.db")"
  echo "início alinhado ao primeiro registro do laboratório legado: ${X5_START:-histórico disponível}"
  python3 "$RT/ptrio_lab_x5.py" backfill --store "$STORE/data.db" --db "$LAB/x5_replay.db" --start-date "$X5_START"
  python3 "$RT/ptrio_lab_x5.py" score --store "$STORE/data.db" --db "$LAB/x5_replay.db"
  python3 "$RT/ptrio_lab_x5.py" verify --db "$LAB/x5_replay.db"
  ciclo_py status
  S="$(python3 "$ORB/sentinela.py" "$STORE/data.db" "$HOJE" || echo "PT-RIO ALERTA: sentinela falhou")"; [ -z "$S" ] || { echo "$S"; tg "$S"; }
  echo "== palpites (todos os horarios futuros validos de hoje) =="
  if SLOTS="$(python3 "$RT/ptrio_horarios.py" "$RAW/COLETA_AUTOMATICA" "$HOJE")"; then
    echo "horarios identificados na pagina do PixNoBicho: $SLOTS"
  else
    SLOTS=""
    echo "AVISO: pagina de horarios/resultados nao forneceu horarios; aplicando grade conhecida quando disponivel"
  fi
  # A pagina de resultados so lista um horario depois que ele ocorre.
  # Em dias uteis, unir os horarios observados a grade diaria completa.
  if [ "$(date -d "$HOJE" +%u)" -le 5 ]; then
    SLOTS="$(printf '%s\n' $SLOTS 09:00 11:00 14:00 16:00 18:00 21:00 | sed '/^$/d' | sort -u | tr '\n' ' ')"
  fi
  export PTRIO_SLOTS_EXTRA="$SLOTS"
  for s in $SLOTS; do
    [[ "$s" > "$AGORA" ]] || continue
    python3 "$ORB/calendario.py" "$HOJE" "$s" || continue
    python3 "$RT/ptrio_lab_x5.py" forecast --store "$STORE/data.db" --db "$LAB/x5_replay.db" --date "$HOJE" --slots "$s"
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
SEG=$(( $(date +%s) - T0 ))
H1="$(grep -m1 '^H1 (' "$OUT")"
python3 "$ORB/extras.py" resumo "$LAB/lab.db" "$STORE/data.db" "$STATE" "$T/estado.json" "$RUNS" "$HOJE" "$AGORA" > "$T/msg.txt" 2> "$T/msg.err" || cat "$T/msg.err"
MSG="$(cat "$T/msg.txt")"
if [ "$RC" != 0 ]; then MSG="PT-RIO ALERTA (nuvem): rotina falhou em $(date '+%d/%m %H:%M')"$'\n'"$(tail -n 4 "$OUT")"$'\n\n'"$MSG"; fi
NOVO=0
if [ -n "$MSG" ]; then
  NOVO=1
  [ -z "$H1" ] || MSG="$MSG"$'\n\n'"$H1"
  if [ "$TG" = 1 ]; then
    if python3 "$ORB/tg.py" msg "$MSG"; then [ ! -s "$T/estado.json" ] || cp "$T/estado.json" "$STATE"; fi
  else [ ! -s "$T/estado.json" ] || cp "$T/estado.json" "$STATE"; fi
else
  [ ! -s "$T/estado.json" ] || cp "$T/estado.json" "$STATE"
fi
if ! python3 "$ORB/dashboard.py" "$ROOT" "$SITE"; then
  echo "ERRO: painel nao gerado"
  RC=1
fi
# Atualiza tambem os PNGs exportaveis a partir do mesmo banco ja ingerido.
if ! python3 "$ORB/plots.py" "$ROOT" "$SITE/plots"; then
  echo "ERRO: graficos PNG nao atualizados"
  RC=1
fi
if [ ! -s "$SITE/index.html" ] || [ ! -s "$SITE/forense.html" ] || [ ! -s "$SITE/forense.json" ]; then
  echo "ERRO: faltam artefatos obrigatorios do painel/forense"
  RC=1
fi
if ! python3 "$ORB/estado.py" "$ROOT" "$MODO" "$RC"; then
  echo "ERRO: ESTADO.md nao gerado"
  RC=1
fi
if ! python3 "$ORB/h1_relatorio.py" "$ROOT"; then
  echo "ERRO: verificacao H1 falhou"
  RC=1
fi
if [ "$TG" = 1 ]; then
  if ! python3 "$ORB/tg.py" painel "$SITE/index.html" "Painel PT-RIO | atualizado $(date '+%d/%m %H:%M')" "$STATE" "$NOVO"; then
    echo "ERRO: envio do painel ao Telegram falhou"
    RC=1
  fi
fi
python3 "$ORB/extras.py" runlog "$RUNS" "$MODO" "$RC" "$SEG"
exit "$RC"
