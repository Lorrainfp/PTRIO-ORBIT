"""Catálogo canônico dos 25 grupos do jogo do bicho para interfaces PT-RIO.

Nomes e numeração são canônicos; emojis são apenas representações visuais.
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

NAMES = BICHOS
EMOJI = EMOJIS

assert len(BICHOS) == len(EMOJIS) == 25


def _valid_group(numero):
    try:
        group = int(numero)
    except (TypeError, ValueError) as exc:
        raise ValueError("grupo deve estar entre 1 e 25") from exc
    if not 1 <= group <= 25:
        raise ValueError("grupo deve estar entre 1 e 25")
    return group


def group_name(numero):
    return BICHOS[_valid_group(numero) - 1]


def group_emoji(numero):
    return EMOJIS[_valid_group(numero) - 1]


def group_label(numero):
    group = _valid_group(numero)
    return f"{group:02d} {EMOJIS[group - 1]} {BICHOS[group - 1]}"


def grupo_visual(numero):
    """Retorna (número formatado, emoji, nome); rejeita grupos fora de 01..25."""
    group = _valid_group(numero)
    return f"{group:02d}", EMOJIS[group - 1], BICHOS[group - 1]
