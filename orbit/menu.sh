#!/usr/bin/env bash
# PT-RIO ORBIT - menu de operacao (Termux). Nao mexe nos dados.
cd "$(dirname "$0")/.." || exit 1
trap ':' INT

pausa() { echo; read -r -p "Enter para voltar ao menu... " _; }
confirma() { read -r -p "$1 [s/N] " r; [ "$r" = s ] || [ "$r" = S ]; }
atualizar() {
  if ! git fetch -q origin; then
    echo "Falha ao consultar origin/main. Nenhum arquivo local foi alterado."
    return 1
  fi
  local atual remoto contagens frente tras sujo
  atual="$(git branch --show-current)"
  remoto="$(git rev-parse --verify origin/main 2>/dev/null)" || {
    echo "origin/main nao encontrado. Nenhum arquivo local foi alterado."
    return 1
  }
  contagens="$(git rev-list --left-right --count HEAD...origin/main 2>/dev/null)" || return 1
  read -r frente tras <<< "$contagens"
  sujo="$(git status --porcelain)"
  if [ -n "$sujo" ]; then
    echo "Existem alteracoes locais. Atualizacao automatica bloqueada para preservar seus arquivos."
    echo "Revise: git status --short"
    return 1
  fi
  if [ "${frente:-0}" -gt 0 ] && [ "${tras:-0}" -gt 0 ]; then
    echo "A branch local e origin/main divergiram (local: $frente commit(s), remoto: $tras)."
    echo "Nenhum merge/rebase automatico foi feito. Primeiro precisamos revisar os commits locais."
    return 2
  fi
  if [ "${tras:-0}" -eq 0 ]; then
    echo "Este celular ja contem origin/main (branch: $atual)."
    return 0
  fi
  if git merge --ff-only origin/main; then
    echo "Celular atualizado: $(git log -1 --format='%h %s' | cut -c1-70)"
  else
    echo "Atualizacao bloqueada sem alterar arquivos: branches nao permitem fast-forward."
    return 2
  fi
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
painel_navegador() {
  local d="$HOME/p2_painel" f
  mkdir -p "$d" || return 1
  python3 orbit/painel2.py data/lab/lab.db data/store/data.db "$d/painel.html" "$d/pal" || {
    echo "Nao consegui gerar o painel local. Verifique o erro acima."
    return 1
  }
  if [ -d "$HOME/storage/downloads" ]; then
    f="$HOME/storage/downloads/ptrio_painel.html"
    cp "$d/painel.html" "$f" || return 1
    echo "Painel salvo em Downloads: ptrio_painel.html"
    if command -v termux-open >/dev/null 2>&1; then
      termux-open "$f" || echo "Abra o arquivo pelo app Arquivos (Downloads)."
    fi
  else
    echo "Para abrir no navegador, libere o armazenamento uma vez:"
    echo "  termux-setup-storage"
    echo "Painel gerado em: $d/painel.html"
  fi
}
consultas_painel() {
  while true; do
    clear
    echo "=== CONSULTAS E PAINEL ==="
    echo " 1) Palpites no Termux"
    echo " 2) Tela ao vivo (atualiza a cada 5 minutos)"
    echo " 3) Painel completo no navegador"
    echo " 0) Voltar ao menu principal"
    read -r -p "Escolha: " sub
    echo
    case "$sub" in
      1) python3 orbit/tela.py; pausa ;;
      2) python3 orbit/tela.py --vivo 5 ;;
      3) painel_navegador; pausa ;;
      0) return ;;
      *) echo "Opcao invalida."; sleep 1 ;;
    esac
  done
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
  echo " 2) Consultas e painel"
  echo " 3) Rodar uma coleta agora"
  echo " 4) Teste rapido (diagnostico)"
  echo " 5) Ver horarios da agenda"
  echo " 6) Ver ultimas alteracoes no codigo"
  echo " 7) Enviar comando ao sistema (resposta no Telegram)"
  echo " 8) Pausar a nuvem"
  echo " a) Religar a nuvem"
  echo " b) Atualizar este celular"
  echo " 0) Sair"
  read -r -p "Escolha: " op
  echo
  case "$op" in
    1) estado; pausa ;;
    2) consultas_painel ;;
    3) disparar coleta; pausa ;;
    4) disparar diagnostico; pausa ;;
    5) horarios; pausa ;;
    6) alteracoes; pausa ;;
    7) disparar_cmd; pausa ;;
    8) if confirma "Pausar a nuvem? Ninguem mais coleta ate religar."; then gh variable set ORBIT_ATIVO --body false && echo "Nuvem pausada."; fi; pausa ;;
    a|A) gh variable set ORBIT_ATIVO --body true && echo "Nuvem ligada."; pausa ;;
    b|B) atualizar; pausa ;;
    0) exit 0 ;;
    *) echo "Opcao invalida."; sleep 1 ;;
  esac
done
