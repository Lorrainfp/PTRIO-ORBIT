#!/usr/bin/env bash
# PT-RIO ORBIT - menu de operacao local (Termux).
cd "$(dirname "$0")/.." || exit 1
trap ':' INT

pausa() { echo; read -r -p "Enter para voltar ao menu... " _; }
confirma() { read -r -p "$1 [s/N] " r; [ "$r" = s ] || [ "$r" = S ]; }
atualizar() {
  if git pull -q --ff-only origin main; then
    echo "Celular atualizado: $(git log -1 --format='%h %s' | cut -c1-70)"
  else
    echo "Atualizacao bloqueada: verifique alteracoes locais ou divergencia Git."
  fi
}
disparar() {
  if gh workflow run orbit.yml -f modo="$1" >/dev/null; then
    echo "Solicitado ao GitHub Actions: modo $1. Confira a execucao em gh run list."
  else
    echo "Falhou ao disparar (conexao, autenticacao ou permissao do GitHub CLI)."
  fi
}
abrir_painel() {
  mkdir -p site
  echo "Gerando painel institucional oficial..."
  if python3 orbit/dashboard.py . site && test -s site/index.html; then
    echo "Painel gerado: $PWD/site/index.html"
    if command -v termux-open >/dev/null 2>&1; then
      termux-open "$PWD/site/index.html"
    else
      echo "Abra este arquivo no navegador: $PWD/site/index.html"
    fi
  else
    echo "ERRO: nao foi possivel gerar o painel. Confira os bancos e o log acima."
    return 1
  fi
}
estado() {
  echo "===== ESTADO LOCAL ====="
  git status --short --branch
  echo
  sed -n '1,18p' ESTADO.md 2>/dev/null | cut -c1-110
  echo
  gh run list --limit 6 2>/dev/null | cut -c1-100 || true
}
alteracoes() {
  git fetch -q origin 2>/dev/null || true
  git log origin/main -12 --format='%ad %an: %s' --date=format:'%d/%m %H:%M' -- . ':!data' ':!ESTADO.md' | cut -c1-100
}
horarios() {
  echo "Rodadas agendadas (horario de Brasilia, GitHub pode atrasar ou pular):"
  python3 - <<'PY'
import re
t = open(".github/workflows/orbit.yml", encoding="utf-8").read()
sai = set()
def expande(c, lo, hi):
    out = set()
    for p in c.split(","):
        if p == "*": out |= set(range(lo, hi + 1))
        elif "-" in p:
            a, b = p.split("-"); out |= set(range(int(a), int(b) + 1))
        else: out.add(int(p))
    return out
for m, h, dm, mo, dw in re.findall(r'cron:\s*"([^"]+)\s+([^"]+)\s+([^"]+)\s+([^"]+)\s+([^"]+)"', t):
    dia = "domingo" if dw == "0" else "todo dia"
    for hh in expande(h, 0, 23):
        for mm in expande(m, 0, 59):
            sai.add((((hh - 3) % 24) * 60 + mm, dia))
print("  " + ", ".join(f"{x // 60:02d}:{x % 60:02d}" + ("*" if d != "todo dia" else "") for x, d in sorted(sai)))
print("  (* = so aos domingos)")
PY
}

while true; do
  clear
  echo "=== PT-RIO ORBIT | TERMUX + GITHUB ==="
  echo " 1) Abrir painel institucional no navegador"
  echo " 2) Tela de palpites (Termux)"
  echo " 3) Tela ao vivo (atualiza sozinha)"
  echo " 4) Rodar coleta agora (GitHub Actions)"
  echo " 5) Diagnostico (GitHub Actions)"
  echo " 6) Ver horarios da agenda"
  echo " 7) Ver ultimas alteracoes no codigo"
  echo " 8) Ver estado e execucoes"
  echo " 9) Pausar a rotina automatica no GitHub"
  echo " a) Relig ar a rotina automatica no GitHub"
  echo " b) Atualizar este celular (fast-forward)"
  echo " 0) Sair"
  read -r -p "Escolha: " op
  echo
  case "$op" in
    1) abrir_painel; pausa ;;
    2) python3 orbit/tela.py; pausa ;;
    3) python3 orbit/tela.py --vivo 5 ;;
    4) disparar auto; pausa ;;
    5) disparar diagnostico; pausa ;;
    6) horarios; pausa ;;
    7) alteracoes; pausa ;;
    8) estado; pausa ;;
    9) if confirma "Pausar a rotina automatica do GitHub?"; then gh variable set ORBIT_ATIVO --body false && echo "Rotina pausada."; fi; pausa ;;
    a|A) if confirma "Religar a rotina automatica do GitHub?"; then gh variable set ORBIT_ATIVO --body true && echo "Rotina ligada."; fi; pausa ;;
    b|B) atualizar; pausa ;;
    0) exit 0 ;;
    *) echo "Opcao invalida."; sleep 1 ;;
  esac
done
