#!/usr/bin/env bash
# PT-RIO ORBIT 1.1 - rotina automatica na nuvem (GitHub Actions).
# Uso: bash orbit/orbit.sh [auto|diagnostico]
#   auto         coleta, pontua, gera palpites e atualiza o painel institucional
#   diagnostico  NAO altera dados: testa as fontes e a integridade do processamento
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
ciclo_py() { python3 "$RT/ptrio_ciclo.py" "$RT" "$RT" "$STORE" "$LAB" "$RAW" "$@"; }
cal_py() { python3 "$RT/ptrio_ciclo_cal.py" "$RT" "$RT" "$STORE" "$LAB" "$RAW" "$@"; }
if ! ( cd "$RT" && sha256sum -c SHA256SUMS >/dev/null 2>&1 ); then
  echo "ERRO: codigo do laboratorio difere do registrado (runtime/SHA256SUMS); rotina nao executada"
  python3 "$ORB/extras.py" runlog "$RUNS" "$MODO" 3 "$(( $(date +%s) - T0 ))" || true
  exit 3
fi
case "$MODO" in auto|diagnostico) ;; manha|coleta|noite) MODO=auto ;; *) echo "modo invalido: $MODO"; exit 2 ;; esac
if [ "$MODO" = diagnostico ]; then
  echo "== diagnostico (nao altera dados) =="
  echo "python: $(python3 --version 2>&1) | agora: $(date '+%F %H:%M %Z')"
  python3 "$RT/ptrio_coletor.py" "$T/amostra" 1 | tee "$T/col.txt"
  echo "== COLETA_LOG =="; cat "$T/amostra/COLETA_LOG.jsonl" 2>/dev/null || true
  ST="$(ciclo_py status 2>&1)"; echo "$ST"
  OKS="$(grep -o "'salvos': [0-9]*" "$T/col.txt" | grep -o '[0-9]*$' || true)"; OKS="${OKS:-0}"
  if [ "$OKS" -ge 1 ]; then R="a fonte respondeu ($OKS paginas)"; else R="ATENCAO: nenhuma pagina coletada (fonte bloqueada ou fora do ar?)"; fi
  echo "RESULTADO: $R"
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
  echo "== X5 | replay walk-forward G1..G5 + agregado =="
  X5_START="$(python3 -c 'import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); r=c.execute("SELECT MIN(draw_date) FROM preds").fetchone(); c.close(); print(r[0] or "")' "$LAB/lab.db")"
  echo "início alinhado ao primeiro registro do laboratório legado: ${X5_START:-histórico disponível}"
  python3 "$RT/ptrio_lab_x5.py" backfill --store "$STORE/data.db" --db "$LAB/x5_replay.db" --start-date "$X5_START"
  python3 "$RT/ptrio_lab_x5.py" score --store "$STORE/data.db" --db "$LAB/x5_replay.db"
  python3 "$RT/ptrio_lab_x5.py" verify --db "$LAB/x5_replay.db"
  ciclo_py status
  S="$(python3 "$ORB/sentinela.py" "$STORE/data.db" "$HOJE" || echo "PT-RIO ALERTA: sentinela falhou")"; [ -z "$S" ] || echo "$S"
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
python3 "$ORB/extras.py" runlog "$RUNS" "$MODO" "$RC" "$SEG"
exit "$RC"
