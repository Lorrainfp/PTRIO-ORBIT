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
disparar_cmd() {
  echo "Comandos avançados disponíveis no dispatcher interno do ORBIT."
  echo "Exemplos: /status | /hoje | /agenda | /agendar NOME FREQUENCIA ACAO | /cancelar NOME | /owner local"
  read -r -p "Digite o comando: " cmd
  case "$cmd" in
    /*) ;;
    *) echo "Comando inválido: deve começar com /."; return 1 ;;
  esac
  if gh workflow run orbit.yml -f modo=telegram -f tg_cmd="$cmd" >/dev/null; then
    echo "Solicitado ao GitHub. A resposta será entregue no Telegram."
  else
    echo "Falhou ao disparar (conexão, autenticação ou permissão do GitHub CLI)."
  fi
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
  echo " 2) Tela de palpites (Termux)"
  echo " 3) Tela ao vivo (atualiza sozinha)"
  echo " 4) Rodar uma coleta agora"
  echo " 5) Teste rapido (diagnostico)"
  echo " 6) Ver horarios da agenda"
  echo " 7) Ver ultimas alteracoes no codigo"
  echo " 8) Enviar comando ao sistema (resposta no Telegram)"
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
    4) disparar coleta; pausa ;;
    5) disparar diagnostico; pausa ;;
    6) horarios; pausa ;;
    7) alteracoes; pausa ;;
    8) disparar_cmd; pausa ;;
    9) if confirma "Pausar a nuvem? Ninguem mais coleta ate religar."; then gh variable set ORBIT_ATIVO --body false && echo "Nuvem pausada."; fi; pausa ;;
    a|A) gh variable set ORBIT_ATIVO --body true && echo "Nuvem ligada."; pausa ;;
    b|B) atualizar; pausa ;;
    0) exit 0 ;;
    *) echo "Opcao invalida."; sleep 1 ;;
  esac
done
