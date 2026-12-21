"""Sai com 1 se o sorteio nao existe (nao registrar palpite). Uso: calendario.py AAAA-MM-DD HH:MM"""
import sys
from datetime import date

def existe(dia, hora):
    if dia == "2026-12-25":
        return False
    if hora == "21:00" and dia in ("2026-12-24", "2026-12-26"):
        return False
    return not (hora == "18:00" and date.fromisoformat(dia).weekday() == 2)  # quarta: sem PTN

if __name__ == "__main__":
    sys.exit(0 if existe(sys.argv[1], sys.argv[2]) else 1)
