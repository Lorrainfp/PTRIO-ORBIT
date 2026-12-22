"""Indicador binário de ocorrência com validação temporal walk-forward.

O atraso entra somente como baseline comparativo; não entra no modelo combinado.
O indicador ON exige melhora fora da amostra contra todas as referências.
"""
from __future__ import annotations

import random
from statistics import mean

VERSION = "wf-beta-blend-v1"
MIN_TRAIN = 40
MIN_OOS = 50
MIN_POSITIVES = 8
MIN_NEGATIVES = 8
BLOCK_SIZE = 5
BOOTSTRAP_REPS = 400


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


def _brier(predictions):
    if not predictions:
        return None
    return mean((p - y) ** 2 for p, y in predictions)


def _block_bootstrap_lower(differences, seed):
    """Limite inferior unilateral conservador da melhora média por blocos contíguos."""
    n = len(differences)
    if n < MIN_OOS:
        return None
    rng = random.Random(seed)
    blocks = []
    for _ in range(BOOTSTRAP_REPS):
        sample = []
        while len(sample) < n:
            start = rng.randrange(max(1, n - BLOCK_SIZE + 1))
            sample.extend(differences[start:start + BLOCK_SIZE])
        blocks.append(mean(sample[:n]))
    blocks.sort()
    return blocks[max(0, int(0.025 * (len(blocks) - 1)))]


def evaluate(events, target, group, recent_window=20):
    """Avalia um grupo no alvo selecionado usando somente prefixos históricos."""
    if not 1 <= int(group) <= 25:
        raise ValueError("grupo deve estar entre 1 e 25")
    if int(recent_window) < 5:
        raise ValueError("janela recente deve ser >= 5")
    positions = _positions(target)
    hits = [_hit(event, int(group), positions) for event in events]
    p0, alpha, beta = _prior(target)
    delay_history = [[], [], [], []]
    forecasts = []

    for index, outcome in enumerate(hits):
        past = hits[:index]
        bucket = _delay_bucket(past)
        if index >= MIN_TRAIN:
            cumulative = _posterior(past, alpha, beta)
            medium = _posterior(past[-min(50, len(past)):], alpha, beta)
            recent = _posterior(past[-min(int(recent_window), len(past)):], alpha, beta)
            delay_only = _posterior(delay_history[bucket], alpha, beta)
            combined = 0.50 * cumulative + 0.30 * medium + 0.20 * recent
            forecasts.append({
                "outcome": outcome, "chance": p0, "cumulative": cumulative,
                "medium": medium, "recent": recent, "delay": delay_only,
                "combined": combined, "delay_bucket": bucket,
            })
        delay_history[bucket].append(outcome)

    all_hits = hits
    cumulative_now = _posterior(all_hits, alpha, beta)
    medium_now = _posterior(all_hits[-min(50, len(all_hits)):], alpha, beta)
    recent_now = _posterior(all_hits[-min(int(recent_window), len(all_hits)):], alpha, beta)
    combined_now = 0.50 * cumulative_now + 0.30 * medium_now + 0.20 * recent_now

    names = ("chance", "cumulative", "medium", "recent", "delay")
    scores = {}
    comparisons = {}
    combo_pairs = [(x["combined"], x["outcome"]) for x in forecasts]
    combo_brier = _brier(combo_pairs)
    for name in names:
        pairs = [(x[name], x["outcome"]) for x in forecasts]
        scores[name] = _brier(pairs)
        differences = [
            (baseline - y) ** 2 - (combo - y) ** 2
            for baseline, (combo, y) in zip((x[name] for x in forecasts), combo_pairs)
        ]
        comparisons[name] = _block_bootstrap_lower(
            differences, seed=20261222 + int(group) * 97 + len(positions) * 13 + len(name)
        )

    positives = sum(x["outcome"] for x in forecasts)
    negatives = len(forecasts) - positives
    enough = (
        len(forecasts) >= MIN_OOS
        and positives >= MIN_POSITIVES
        and negatives >= MIN_NEGATIVES
        and all(value is not None for value in comparisons.values())
    )
    validated = enough and all(value > 0 for value in comparisons.values())
    delta = combined_now - cumulative_now
    if not enough:
        indicator, reason = "OFF", "evidência insuficiente"
    elif not validated:
        indicator, reason = "OFF", "modelo sem vantagem walk-forward demonstrada"
    elif delta <= 0.01:
        indicator, reason = "OFF", "sem aumento acima da referência histórica"
    else:
        indicator, reason = "ON", "vantagem walk-forward demonstrada e estimativa acima da referência"

    return {
        "version": VERSION, "target": target, "group": int(group),
        "indicator": indicator, "reason": reason, "validated": validated,
        "n_history": len(events), "n_oos": len(forecasts),
        "oos_hits": positives, "oos_misses": negatives,
        "probability": combined_now, "baseline": cumulative_now,
        "theoretical_chance": p0, "delta_pp": 100.0 * delta,
        "brier": {"combined": combo_brier, **scores},
        "comparison_lower95": comparisons,
        "model": "0.50*cumulativa + 0.30*media_50 + 0.20*recente",
        "delay_is_comparator_only": True,
    }
