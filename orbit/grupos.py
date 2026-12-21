"""Catalogo unico dos 25 grupos do jogo do bicho para interfaces PT-RIO.

O emoji e uma representacao visual aproximada; nomes e numeracao sao canonicos.
Nao existe emoji Unicode especifico para avestruz: usamos um passaro generico.
"""
BICHOS = (
    "Avestruz Aguia Burro Borboleta Cachorro Cabra Carneiro Camelo Cobra Coelho "
    "Cavalo Elefante Galo Gato Jacare Leao Macaco Porco Pavao Peru Touro Tigre "
    "Urso Veado Vaca"
).split()

EMOJIS = (
    "🐦", "🦅", "🫏", "🦋", "🐕", "🐐", "🐏", "🐪", "🐍", "🐇",
    "🐎", "🐘", "🐓", "🐈", "🐊", "🦁", "🐒", "🐖", "🦚", "🦃",
    "🐂", "🐅", "🐻", "🦌", "🐄",
)

assert len(BICHOS) == len(EMOJIS) == 25


def grupo_visual(numero):
    """Retorna (numero, emoji, nome); rejeita grupos fora de 01..25."""
    g = int(numero)
    if not 1 <= g <= 25:
        raise ValueError("grupo deve estar entre 1 e 25")
    return f"{g:02d}", EMOJIS[g - 1], BICHOS[g - 1]
