"""Alerta no Telegram se passarem >3h sem rotina OK em dia de sorteio."""
import os, re, sqlite3, subprocess, sys, time
from datetime import datetime
from zoneinfo import ZoneInfo

sys.dont_write_bytecode = True
raiz = sys.argv[1] if len(sys.argv) > 1 else "."
tz = ZoneInfo("America/Sao_Paulo")
agora = datetime.now(tz)

# Dias de sorteio PT-RIO: segunda a sabado (1..6) ou data presente em v_clean_results
eh_dia_sorteio = agora.weekday() < 6
st_path = os.path.join(raiz, "data", "store", "data.db")
hoje_iso = agora.strftime("%F")
if os.path.exists(st_path):
    try:
        con = sqlite3.connect(f"file:{st_path}?mode=ro", uri=True)
        r = con.execute("SELECT 1 FROM v_clean_results WHERE draw_date = ? LIMIT 1", (hoje_iso,)).fetchone()
        if r:
            eh_dia_sorteio = True
        con.close()
    except Exception:
        pass

if not eh_dia_sorteio:
    sys.exit(0)

# Janela ativa de sorteios (06:00 as 23:59 horario de Sao Paulo)
if agora.hour < 6:
    sys.exit(0)

estado_path = os.path.join(raiz, "ESTADO.md")
if not os.path.exists(estado_path):
    sys.exit(0)

txt = open(estado_path, "r", encoding="utf-8", errors="replace").read()
m = re.search(r"Gerado:\s*(\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}).*?rotina:\s*([^\r\n]+)", txt)
if not m:
    sys.exit(0)

dt_ok = datetime.strptime(m.group(1), "%d/%m/%Y %H:%M").replace(tzinfo=tz)
status_rotina = m.group(2).strip()
atraso_seg = (agora - dt_ok).total_seconds()

if atraso_seg > 3 * 3600 or not status_rotina.startswith("OK"):
    flag = "/tmp/ptrio_vigia_ultimo_alerta"
    now_ep = int(time.time())
    if os.path.exists(flag):
        try:
            if now_ep - int(open(flag).read().strip()) < 3 * 3600:
                sys.exit(0)
        except Exception:
            pass
    msg = (
        f"PT-RIO VIGIA: atencao em {agora:%d/%m %H:%M} | "
        f"ultimo ESTADO.md: {m.group(1)} ({status_rotina}) | "
        f"intervalo: {atraso_seg/3600:.1f}h"
    )
    tg_script = os.path.join(raiz, "runtime", "ptrio_telegram.py")
    if os.path.exists(tg_script):
        subprocess.run(["python3", tg_script, "enviar", msg], check=False)
    with open(flag, "w") as fh:
        fh.write(str(now_ep))
