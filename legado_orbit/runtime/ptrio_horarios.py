"""Horarios do dia segundo a pagina do PixNoBicho ja coletada.
Uso: ptrio_horarios.py PASTA_COLETA_AUTOMATICA AAAA-MM-DD
Imprime os horarios (HH:00) numa linha. Sai com 1 e nada impresso se nao houver pagina."""
import glob, os, re, sys
sys.dont_write_bytecode = True
base, dia = sys.argv[1], sys.argv[2]
dd = f"{dia[8:10]}/{dia[5:7]}/{dia[:4]}"
PIX = re.compile(r"Deu no poste das\s*(\d{1,2})\s*h\b.{0,200}?PT Rio\s*(\d{2}/\d{2}/\d{4})", re.I)
fs = sorted(glob.glob(os.path.join(base, "PIXNOBICHO", dia, "*.html")), key=os.path.getmtime)
if not fs:
    sys.exit(1)
txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", open(fs[-1], encoding="utf-8", errors="replace").read()))
hs = sorted({int(m.group(1)) for m in PIX.finditer(txt) if m.group(2) == dd and 0 <= int(m.group(1)) <= 23})
if not hs:
    sys.exit(1)
# No sabado, o rotulo nominal PTN 18h corresponde ao slot operacional 19:00.
if __import__("datetime").date.fromisoformat(dia).weekday() == 5:
    hs = [19 if h == 18 else h for h in hs]
print(" ".join(f"{h:02d}:00" for h in sorted(set(hs))))
