"""Valida se existe apuração PT-RIO no slot operacional. Uso: calendario.py AAAA-MM-DD HH:MM."""
import sys
from datetime import date

HORARIOS_REGULARES = {"09:00", "11:00", "14:00", "16:00", "18:00", "21:00"}
HORARIOS_DOMINGO = {"14:00", "16:00"}


def existe(dia, hora):
    try:
        d = date.fromisoformat(dia)
    except (TypeError, ValueError):
        return False
    if hora not in HORARIOS_REGULARES and not (d.weekday() == 5 and hora == "19:00"):
        return False
    if d.isoformat() == "2026-12-25":
        return False
    if hora == "21:00" and d.isoformat() in ("2026-12-24", "2026-12-26"):
        return False
    # A fonte preservada informa que domingo tem somente PT e PTV.
    if d.weekday() == 6:
        return hora in HORARIOS_DOMINGO
    # Quarta não há PTN; sábado o PTN nominal das 18h é normalizado para 19h.
    if d.weekday() == 2 and hora == "18:00":
        return False
    if d.weekday() == 5 and hora == "18:00":
        return False
    if d.weekday() != 5 and hora == "19:00":
        return False
    return True


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(2)
    sys.exit(0 if existe(sys.argv[1], sys.argv[2]) else 1)
