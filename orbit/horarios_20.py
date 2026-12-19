"""Converte ou formata horarios de sorteio exibindo HH:20 alem do slot em hora cheia."""
import re, sys

sys.dont_write_bytecode = True

def slot_para_hh20(slot: str) -> str:
    m = re.match(r"^(\d{2}):(\d{2})$", slot.strip())
    if not m:
        return slot.strip()
    hh = m.group(1)
    return f"{slot.strip()} (sorteio ~{hh}:20)"

if __name__ == "__main__":
    itens = sys.argv[1:] if len(sys.argv) > 1 else ["09:00", "11:00", "14:00", "16:00", "18:00", "21:00"]
    print(" | ".join(slot_para_hh20(x) for x in itens))
