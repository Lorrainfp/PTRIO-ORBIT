"""Catalogo unico dos 25 grupos do jogo do bicho no PT-RIO ORBIT.

Emoji ilustrativo; nao participa de calculos nem da identificacao estatistica.
"""
NAMES = (
    "Avestruz", "Aguia", "Burro", "Borboleta", "Cachorro",
    "Cabra", "Carneiro", "Camelo", "Cobra", "Coelho",
    "Cavalo", "Elefante", "Galo", "Gato", "Jacare",
    "Leao", "Macaco", "Porco", "Pavao", "Peru",
    "Touro", "Tigre", "Urso", "Veado", "Vaca",
)
EMOJIS = (
    "🐦", "🦅", "🫏", "🦋", "🐕",
    "🐐", "🐏", "🐪", "🐍", "🐇",
    "🐎", "🐘", "🐓", "🐈", "🐊",
    "🦁", "🐒", "🐖", "🦚", "🦃",
    "🐂", "🐅", "🐻", "🦌", "🐄",
)

def group_name(number):
    number = int(number)
    if not 1 <= number <= 25:
        raise ValueError("Grupo fora de 01..25")
    return NAMES[number - 1]

def group_emoji(number):
    number = int(number)
    if not 1 <= number <= 25:
        raise ValueError("Grupo fora de 01..25")
    return EMOJIS[number - 1]

def group_label(number):
    number = int(number)
    return f"{number:02d} {group_emoji(number)} {group_name(number)}"
