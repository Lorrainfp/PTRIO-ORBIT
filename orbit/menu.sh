#!/usr/bin/env bash
# PT-RIO ORBIT - menu de operacao (Termux). Nao mexe nos dados.
cd "$(dirname "$0")/.." || exit 1
trap ':' INT

pausa() { echo; read -r -p "Enter para voltar ao menu... " _; }
confirma() { read -r -p "$1 [s/N] " r; [ "$r" = s ] || [ "$r" = S ]; }
atualizar() {
  local ref
  ref="$(git branch --show-current 2>/dev/null)"
  [ -n "$ref" ] || { echo "Nao consegui identificar a branch atual."; return 1; }
  if git pull -q --ff-only; then
    echo "Celular atualizado: branch=$ref commit=$(git log -1 --format='%h %s' | cut -c1-70)"
  else
    echo "Nao consegui atualizar a branch $ref (conexao ou alteracao local pendente)."
    return 1
  fi
}
disparar() {
  local ref
  ref="$(git branch --show-current 2>/dev/null)"
  [ -n "$ref" ] || { echo "Nao consegui identificar a branch atual."; return 1; }
  if gh workflow run orbit.yml -f modo="$1" --ref "$ref" >/dev/null; then
    echo "Disparado: modo $1 | branch=$ref. Confira o run e a entrega no Telegram."
  else
    echo "Falhou ao disparar na branch $ref (conexao ou permissao)."
    return 1
  fi
}
estado() {
  atualizar; echo
  sed -n 1,14p ESTADO.md | cut -c1-110; echo
  echo "Nuvem ligada (ORBIT_ATIVO): $(gh variable list 2>/dev/null | awk '$1=="ORBIT_ATIVO"{print $2}')"; echo
  gh run list --limit 6 2>/dev/null | cut -c1-90
}
alteracoes() {
  local ref
  ref="$(git branch --show-current 2>/dev/null)"
  echo "Branch: ${ref:-desconhecida}"
  git log -12 --format='%ad %h %an: %s' --date=format:'%d/%m %H:%M' -- . ':!data' ':!ESTADO.md' | cut -c1-110
}
painel_navegador() {
  atualizar || return 1
  local d="$HOME/.ptrio_out/site" f
  mkdir -p "$d" || return 1
  rm -f "$d/index.html"
  python3 orbit/dashboard.py . "$d" || { echo "Falha ao gerar o painel institucional."; return 1; }
  grep -q 'name="ptrio-panel-engine" content="painel_inst"' "$d/index.html" || {
    echo "Painel rejeitado: renderer oficial nao identificado."
    rm -f "$d/index.html"
    return 1
  }
  if [ -d "$HOME/storage/downloads" ]; then
    f="$HOME/storage/downloads/ptrio_painel.html"
    cp "$d/index.html" "$f" || return 1
    echo "Painel institucional oficial salvo em Downloads: ptrio_painel.html"
    if command -v termux-open >/dev/null 2>&1; then termux-open "$f" || echo "Abra pelo app Arquivos (Downloads)."; fi
  else
    echo "Libere o armazenamento com termux-setup-storage."
    echo "Painel oficial gerado em $d/index.html"
  fi
}
horarios() {
  echo "Rodadas agendadas (horario de Brasilia, GitHub pode atrasar ou pular):"
  python3 - <<'PY'
import re
t = open(".github/workflows/orbit.yml").read()
sai = set()
def expande(c, lo, hi):
    out = set()
    for p in c.split(","):
        if p == "*": out |= set(range(lo, hi + 1))
        elif "-" in p:
            a, b = p.split("-"); out |= set(range(int(a), int(b) + 1))
        else: out.add(int(p))
    return out
for m, h, dm, mo, dw in re.findall(r'cron:\s*"(\S+) (\S+) (\S+) (\S+) (\S+)"', t):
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
  echo "=== PT-RIO ORBIT ==="
  echo " 1) Ver estado agora"
  echo " 2) Tela de palpites (aqui no Termux)"
  echo " 3) Tela ao vivo (atualiza sozinha)"
  echo " 4) Painel no navegador do celular"
  echo " 5) Rodar uma coleta agora"
  echo " 6) Teste rapido (diagnostico)"
  echo " 7) Ver horarios da agenda"
  echo " 8) Ver ultimas alteracoes no codigo"
  echo " 9) Pausar a nuvem"
  echo " a) Religar a nuvem"
  echo " b) Atualizar este celular"
  echo " 0) Sair"
  read -r -p "Escolha: " op
  echo
  case "$op" in
    1) estado; pausa ;;
    2) python3 orbit/tela.py; pausa ;;
    3) python3 orbit/tela.py --vivo 5 ;;
    4) painel_navegador; pausa ;;
    5) disparar coleta; pausa ;;
    6) disparar diagnostico; pausa ;;
    7) horarios; pausa ;;
    8) alteracoes; pausa ;;
    9) if confirma "Pausar a nuvem? Ninguem mais coleta ate religar."; then gh variable set ORBIT_ATIVO --body false && echo "Nuvem pausada."; fi; pausa ;;
    a|A) gh variable set ORBIT_ATIVO --body true && echo "Nuvem ligada."; pausa ;;
    b|B) atualizar; pausa ;;
    0) exit 0 ;;
    *) echo "Opcao invalida."; sleep 1 ;;
  esac
done
