"""PT-RIO laboratorio V1 - NUCLEO (estrategias, estatistica, dados). TESTE / NAO HOMOLOGADO.

Registra PREVISOES ANTES do sorteio num livro-razao append-only (cadeia SHA-256), pontua depois com o
resultado real e compara a taxa de acerto com o ACASO. Nao promete acerto: mede se algo supera o acaso.
Regras: so usa sorteios ESTRITAMENTE anteriores ao alvo; previsao LIVE e recusada se o alvo ja consta
nos dados, se o horario ja passou ou se os dados estao defasados (> 1 dia). O 6o e o 7o premios
(campos calculados pelos sites) nunca sao alvo.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sqlite3

GENESIS = "GENESIS"
SLOTS = ("09:00", "11:00", "14:00", "16:00", "18:00", "21:00")
TARGETS = ("G1", "G2", "G3", "G4", "G5", "TODOS")
TNAME = {
    "G1": "grupo do 1o premio", "G2": "grupo do 2o premio",
    "G3": "grupo do 3o premio", "G4": "grupo do 4o premio",
    "G5": "grupo do 5o premio", "TODOS": "qualquer um dos cinco premios",
}
POSITION = {"G1": 0, "G2": 1, "G3": 2, "G4": 3, "G5": 4}
DEFAULT_K = 3
MIN_HIST = 12
MAX_STALE_DAYS = 1
BICHOS = ("Avestruz Aguia Burro Borboleta Cachorro Cabra Carneiro Camelo Cobra Coelho Cavalo Elefante Galo "
          "Gato Jacare Leao Macaco Porco Pavao Peru Touro Tigre Urso Veado Vaca").split()


class LabRefusal(Exception):
    pass


def grupo(m: str):
    """Converte milhar em grupo; 0000/ausente significa dado não coletado."""
    if m is None or str(m).strip() in ("", "0000", "0"):
        return None
    d = int(str(m)[-2:])
    return 25 if d == 0 else (d - 1) // 4 + 1


def groups_of(draw, target):
    if target not in TARGETS:
        raise ValueError(f"alvo desconhecido: {target}")
    ms = draw[2]
    if target == "TODOS":
        values = ms
    else:
        values = (ms[POSITION[target]],)
    return [g for g in (grupo(x) for x in values) if g is not None]


def fmt_picks(picks):
    return " ".join(f"{g:02d}-{BICHOS[g-1]}" for g in picks)


# ---------------- estrategias (causais: so recebem o passado) ----------------
def _top(score, k):
    return sorted(sorted(range(1, 26), key=lambda g: (-score[g], g))[:k])


def _freq(hist, target):
    c = [0] * 26
    for d in hist:
        for g in groups_of(d, target):
            c[g] += 1
    return c


def p_random(hist, target, k, seed):
    rng = random.Random(int(hashlib.sha256(seed.encode()).hexdigest(), 16))
    return sorted(rng.sample(range(1, 26), k))


def p_freq_all(hist, target, k, seed):
    return _top(_freq(hist, target), k)


def p_freq_recent(hist, target, k, seed):
    return _top(_freq(hist[-20:], target), k)


def p_gap(hist, target, k, seed):
    last = [-1] * 26
    for i, d in enumerate(hist):
        for g in groups_of(d, target):
            last[g] = i
    n = len(hist)
    return _top({g: (n - last[g] if last[g] >= 0 else n + 1) for g in range(1, 26)}, k)


def p_repeat_prev(hist, target, k, seed):
    seen = []
    for g in groups_of(hist[-1], target):
        if g not in seen:
            seen.append(g)
    fr = _freq(hist, target)
    for g in sorted(range(1, 26), key=lambda g: (-fr[g], g)):
        if len(seen) >= k:
            break
        if g not in seen:
            seen.append(g)
    return sorted(seen[:k])


PREDICTORS = {"random_v1": p_random, "freq_all_v1": p_freq_all, "freq_recent20_v1": p_freq_recent,
              "gap_v1": p_gap, "repeat_prev_v1": p_repeat_prev}
NTESTS = len(PREDICTORS) * len(TARGETS)


def is_hit(draw, target, picks):
    actual = set(groups_of(draw, target))
    selected = set(int(g) for g in picks)
    # TODOS com k=2 representa uma DG: os dois grupos precisam aparecer.
    # Registros antigos k=3 preservam a regra histórica de pelo menos um.
    if target == "TODOS" and len(selected) == 2:
        return int(selected.issubset(actual))
    return int(bool(selected & actual))


def hit_count(draw, target, picks):
    """Quantidade de grupos previstos encontrados; permite identificar acerto parcial."""
    return len(set(int(g) for g in picks) & set(groups_of(draw, target)))


def chance(target, k, positions=5):
    """Chance-base; TODOS considera somente as posições válidas daquela apuração."""
    k = int(k)
    if not 1 <= k <= 24:
        raise ValueError("k deve estar entre 1 e 24")
    if target not in TARGETS:
        raise ValueError(f"alvo desconhecido: {target}")
    p = k / 25
    if target != "TODOS":
        return p
    positions = int(positions)
    if not 0 <= positions <= 5:
        raise ValueError("positions deve estar entre 0 e 5")
    if k == 2:
        # DG: ambos os grupos escolhidos precisam aparecer entre as posições válidas.
        return 1 - 2 * (1 - 1/25) ** positions + (1 - 2/25) ** positions
    return 1 - (1 - p) ** positions


# ---------------- estatistica ----------------
def wilson(h, n, z=1.96):
    if n == 0:
        return 0.0, 1.0
    p = h / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    a = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - a) / d, (c + a) / d


def binom_sf(x, n, p):
    """P(X >= x), X ~ Binomial(n, p)."""
    if x <= 0:
        return 1.0
    if x > n:
        return 0.0
    lp, lq = math.log(p), math.log1p(-p)
    t = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq
         for i in range(x, n + 1)]
    m = max(t)
    return min(1.0, math.exp(m) * sum(math.exp(v - m) for v in t))


def poisson_binomial_sf(x, probabilities):
    """P(X >= x) exata para Bernoulli independentes com probabilidades diferentes."""
    probs = [float(p) for p in probabilities]
    n = len(probs)
    if x <= 0:
        return 1.0
    if x > n:
        return 0.0
    if any(p < 0 or p > 1 for p in probs):
        raise ValueError("probabilidades devem estar entre 0 e 1")
    # d[j] guarda P(X=j) para j < x; a cauda acumula X >= x.
    d = [0.0] * x
    d[0] = 1.0
    tail = 0.0
    for p in probs:
        tail += d[x - 1] * p
        for j in range(x - 1, 0, -1):
            d[j] = d[j] * (1 - p) + d[j - 1] * p
        d[0] *= 1 - p
    return min(1.0, max(0.0, tail))


def mde(n, p0):
    """Menor vantagem detectavel (alfa 5% unilateral, poder 80%), aproximada."""
    return 2.485 * math.sqrt(p0 * (1 - p0) / n) if n else float("nan")


# ---------------- dados ----------------
def load_draws(store_db):
    """Apurações cronológicas com ao menos uma posição válida; lacunas ficam como None."""
    con = sqlite3.connect(f"file:{store_db}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    by = {}
    for r in con.execute("SELECT draw_date d, draw_time t, position p, milhar m FROM v_clean_results "
                         "ORDER BY draw_date, draw_time, position, id"):
        by.setdefault((r["d"], r["t"]), {}).setdefault(r["p"], set()).add(r["m"])
    con.close()
    draws, skipped = [], 0
    for (d, t), pos in sorted(by.items()):
        # Preserva cada posição válida independentemente; ausente/0000/ambígua
        # vira None e nunca é convertida em grupo 25.
        values = []
        valid = 0
        for p in (1, 2, 3, 4, 5):
            choices = pos.get(p, set())
            if len(choices) == 1:
                value = next(iter(choices))
                if value is not None and str(value).strip() not in ("", "0000"):
                    values.append(value)
                    valid += 1
                    continue
            values.append(None)
        if valid:
            draws.append((d, t, tuple(values)))
            if valid < 5:
                skipped += 1
        else:
            skipped += 1
    return draws, skipped


def rolling(draws):
    out, h = [GENESIS], GENESIS
    for d in draws:
        h = hashlib.sha256((h + json.dumps(d)).encode()).hexdigest()
        out.append(h)
    return out  # out[i] = resumo dos i primeiros sorteios


