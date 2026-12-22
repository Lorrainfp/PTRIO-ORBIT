"""Indicador binário de ocorrência com validação temporal walk-forward.

O atraso, momentum, aceleração, volatilidade e persistência são avaliados como
referências alternativas. A decisão ON também exige correção FDR entre 25 grupos.
"""
from __future__ import annotations

import random
from statistics import mean, pstdev

VERSION = "wf-beta-blend-v3"
MIN_TRAIN = 40
MIN_OOS = 50
MIN_POSITIVES = 8
MIN_NEGATIVES = 8
BLOCK_SIZE = 5
BOOTSTRAP_REPS = 800
BASELINES = ("chance", "cumulative", "medium", "recent", "delay",
             "momentum", "acceleration", "volatility", "persistence")


def _positions(target):
    if target in ("G1", "G2", "G3", "G4", "G5"):
        return (int(target[1:]) - 1,)
    if target == "X5":
        return (0, 1, 2, 3, 4)
    raise ValueError("alvo inválido")


def _hit(event, group, positions):
    return int(any(int(event["groups"][p]) == group for p in positions))


def _prior(target):
    p0 = 0.04 if target != "X5" else 1.0 - (24.0 / 25.0) ** 5
    strength = 25.0
    return p0, p0 * strength, (1.0 - p0) * strength


def _posterior(values, alpha, beta):
    if not values:
        return alpha / (alpha + beta)
    return (alpha + sum(values)) / (alpha + beta + len(values))


def _delay_bucket(values):
    delay = 0
    for value in reversed(values):
        if value:
            break
        delay += 1
    if delay < 5:
        return 0
    if delay < 10:
        return 1
    if delay < 20:
        return 2
    return 3


def _clamp(value):
    return min(1.0, max(0.0, value))


def _block_rates(values, width=5):
    return [mean(values[i:i + width]) for i in range(0, len(values) - width + 1, width)]


def _volatility(values):
    rates = _block_rates(values)
    return pstdev(rates) if len(rates) >= 3 else 0.0


def _acceleration(values):
    if len(values) < 30:
        return 0.0
    recent = mean(values[-10:])
    medium = mean(values[-20:-10])
    older = mean(values[-30:-20])
    return (recent - medium) - (medium - older)


def _brier(predictions):
    if not predictions:
        return None
    return mean((p - y) ** 2 for p, y in predictions)


def _block_bootstrap_stats(differences, seed):
    """Retorna limite inferior 95% e p unilateral por blocos contíguos."""
    n = len(differences)
    if n < MIN_OOS:
        return None
    rng = random.Random(seed)
    samples = []
    for _ in range(BOOTSTRAP_REPS):
        sample = []
        while len(sample) < n:
            start = rng.randrange(max(1, n - BLOCK_SIZE + 1))
            sample.extend(differences[start:start + BLOCK_SIZE])
        samples.append(mean(sample[:n]))
    samples.sort()
    lower = samples[max(0, int(0.025 * (len(samples) - 1)))]
    p_value = (sum(value <= 0 for value in samples) + 1) / (len(samples) + 1)
    return lower, p_value


def evaluate(events, target, group, recent_window=20, fdr_qvalues=None):
    """Avalia um grupo no alvo selecionado usando somente prefixos históricos.

    Sem q-values FDR calculados em conjunto para os 25 grupos, nunca devolve ON.
    """
    if not 1 <= int(group) <= 25:
        raise ValueError("grupo deve estar entre 1 e 25")
    if int(recent_window) < 5:
        raise ValueError("janela recente deve ser >= 5")
    positions = _positions(target)
    hits = [_hit(event, int(group), positions) for event in events]
    p0, alpha, beta = _prior(target)
    delay_history = [[], [], [], []]
    transition_history = [[], []]
    forecasts = []

    for index, outcome in enumerate(hits):
        past = hits[:index]
        bucket = _delay_bucket(past)
        previous_state = past[-1] if past else 0
        if index >= MIN_TRAIN:
            cumulative = _posterior(past, alpha, beta)
            medium = _posterior(past[-min(50, len(past)):], alpha, beta)
            recent = _posterior(past[-min(int(recent_window), len(past)):], alpha, beta)
            delay_only = _posterior(delay_history[bucket], alpha, beta)
            persistence = _posterior(transition_history[previous_state], alpha, beta)
            momentum = _clamp(recent + (recent - medium))
            acceleration = _clamp(recent + _acceleration(past))
            volatility = _volatility(past)
            volatility_adjusted = _clamp(cumulative + (recent - cumulative) / (1.0 + 10.0 * volatility))
            combined = 0.50 * cumulative + 0.30 * medium + 0.20 * recent
            forecasts.append({
                "outcome": outcome, "chance": p0, "cumulative": cumulative,
                "medium": medium, "recent": recent, "delay": delay_only,
                "momentum": momentum, "acceleration": acceleration,
                "volatility": volatility_adjusted, "persistence": persistence,
                "combined": combined,
            })
        if past:
            transition_history[previous_state].append(outcome)
        delay_history[bucket].append(outcome)

    cumulative_now = _posterior(hits, alpha, beta)
    medium_now = _posterior(hits[-min(50, len(hits)):], alpha, beta)
    recent_now = _posterior(hits[-min(int(recent_window), len(hits)):], alpha, beta)
    combined_now = 0.50 * cumulative_now + 0.30 * medium_now + 0.20 * recent_now

    scores = {}
    comparisons = {}
    pvalues = {}
    combo_pairs = [(x["combined"], x["outcome"]) for x in forecasts]
    combo_brier = _brier(combo_pairs)
    for name in BASELINES:
        scores[name] = _brier([(x[name], x["outcome"]) for x in forecasts])
        differences = [
            (x[name] - x["outcome"]) ** 2 - (x["combined"] - x["outcome"]) ** 2
            for x in forecasts
        ]
        stats = _block_bootstrap_stats(
            differences, seed=20261222 + int(group) * 97 + len(positions) * 13 + len(name)
        )
        comparisons[name] = stats[0] if stats else None
        pvalues[name] = stats[1] if stats else None

    positives = sum(x["outcome"] for x in forecasts)
    negatives = len(forecasts) - positives
    enough = (
        len(forecasts) >= MIN_OOS
        and positives >= MIN_POSITIVES
        and negatives >= MIN_NEGATIVES
        and all(value is not None for value in comparisons.values())
        and all(value is not None for value in pvalues.values())
    )
    validated_raw = enough and all(value > 0 for value in comparisons.values())
    fdr_ok = (
        fdr_qvalues is not None
        and all(fdr_qvalues.get(name, 1.0) < 0.05 for name in BASELINES)
    )
    validated = validated_raw and fdr_ok
    baseline = max(cumulative_now, p0)
    delta = combined_now - baseline
    if not enough:
        indicator, reason = "OFF", "evidência insuficiente"
    elif not fdr_ok:
        indicator, reason = "OFF", "correção FDR entre 25 grupos não aplicada"
    elif not validated:
        indicator, reason = "OFF", "modelo sem vantagem walk-forward demonstrada"
    elif delta <= 0.01:
        indicator, reason = "OFF", "sem aumento acima da referência histórica"
    else:
        indicator, reason = "ON", "vantagem walk-forward demonstrada após correção FDR"

    return {
        "version": VERSION, "target": target, "group": int(group),
        "indicator": indicator, "reason": reason, "validated": validated,
        "validated_raw": validated_raw, "fdr_required": True,
        "n_history": len(events), "n_oos": len(forecasts),
        "oos_hits": positives, "oos_misses": negatives,
        "probability": combined_now, "baseline": baseline,
        "cumulative": cumulative_now, "theoretical_chance": p0,
        "delta_pp": 100.0 * delta,
        "brier": {"combined": combo_brier, **scores},
        "comparison_lower95": comparisons, "comparison_pvalues": pvalues,
        "model": "0.50*cumulativa + 0.30*media_50 + 0.20*recente",
        "delay_is_comparator_only": True,
        "momentum_acceleration_volatility_persistence_are_comparators": True,
    }
