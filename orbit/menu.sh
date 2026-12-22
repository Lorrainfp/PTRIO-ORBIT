#!/usr/bin/env bash
# PT-RIO ORBIT - menu de operacao (Termux). Nao mexe nos dados.
cd "$(dirname "$0")/.." || exit 1
trap ':' INT

pausa() { echo; read -r -p "Enter para voltar ao menu... " _; }
confirma() { read -r -p "$1 [s/N] " r; [ "$r" = s ] || [ "$r" = S ]; }
atualizar() {
  if git pull -q --ff-only origin main; then echo "Celular atualizado: $(git log -1 --format='%h %s' | cut -c1-70)"
  else echo "Nao consegui atualizar (conexao ou alteracao local pendente)."; fi
}
disparar() {
  if gh workflow run orbit.yml -f modo="$1" >/dev/null; then echo "Disparado: modo $1. O resultado chega no Telegram."
  else echo "Falhou ao disparar (conexao ou permissao)."; fi
}
estado() {
  atualizar; echo
  sed -n 1,14p ESTADO.md | cut -c1-110; echo
  echo "Nuvem ligada (ORBIT_ATIVO): $(gh variable list 2>/dev/null | awk '$1=="ORBIT_ATIVO"{print $2}')"; echo
  gh run list --limit 6 2>/dev/null | cut -c1-90
}
alteracoes() {
  git fetch -q origin 2>/dev/null
  git log origin/main -12 --format='%ad %an: %s' --date=format:'%d/%m %H:%M' -- . ':!data' ':!ESTADO.md' | cut -c1-100
}
painel_navegador() {
  local d="$HOME/ptrio_painel_oficial" f
  mkdir -p "$d"
  echo "Gerando o unico painel oficial PT-RIO ORBIT..."
  python3 orbit/dashboard.py "$PWD" "$d" || { echo "ERRO: geracao do painel oficial falhou; nenhum painel antigo sera aberto."; return 1; }
  test -s "$d/index.html" || { echo "ERRO: site/index.html nao foi gerado."; return 1; }
  grep -qi 'name="ptrio-panel-engine" content="painel_inst"' "$d/index.html" || { echo "ERRO: HTML nao identifica o renderer oficial."; return 1; }
  if [ -d "$HOME/storage/downloads" ]; then
    f="$HOME/storage/downloads/ptrio_painel.html"
    cp "$d/index.html" "$f" || { echo "ERRO: nao consegui copiar o painel."; return 1; }
    echo "Painel oficial salvo em Downloads: ptrio_painel.html"
  else
    f="$d/index.html"
    echo "Armazenamento compartilhado indisponivel; abrindo o arquivo local."
    echo "Se necessario, execute termux-setup-storage uma vez."
  fi
  if command -v termux-open >/dev/null 2>&1; then
    termux-open "$f" || echo "Abra o arquivo pelo app Arquivos: $f"
  else
    echo "Arquivo oficial: $f"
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
