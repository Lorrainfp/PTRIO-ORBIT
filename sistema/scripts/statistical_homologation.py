#!/usr/bin/env python3
"""Auditoria estatística pré-registrada para exportações do PT-RIO ORBIT.

Entrada JSON:
{
  "predictions": [{
    "universe":"PTI_REGULAR", "target":"G1", "slot":"09:00",
    "event_id":"...", "event_date":"YYYY-MM-DD", "event_slot":"09:00",\n    "calendar_status":"VALIDATED", "engine_version":"orbit_engines_v5",\n    "engine_id":"frequency_distribution_v1",
    "status":"HIT|MISS|PENDING|VOID", "probability_status":"...",
    "selected_group":7, "observed_group":7, "probabilities":[...25...]
  }],
  "sequences": {"PTI_REGULAR|G1|09:00":[1,2,3,...]}
}
As referências sintéticas são diagnósticas, não calibram probabilidades nem provam vantagem.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

CONTROL_ENGINE = "uniform_control_v1"


def quantile(values: list[float], probability: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> dict[str, float | None]:
    if total <= 0:
        return {"low": None, "high": None}
    p = successes / total
    z2 = z * z
    denominator = 1 + z2 / total
    center = (p + z2 / (2 * total)) / denominator
    margin = z * math.sqrt((p * (1 - p) / total) + z2 / (4 * total * total)) / denominator
    return {"low": max(0.0, center - margin), "high": min(1.0, center + margin)}


def moving_block_bootstrap(
    values: list[float],
    repetitions: int = 2000,
    block_length: int | None = None,
    seeds: Iterable[int] = (11, 29, 47, 83, 131),
) -> dict[str, Any]:
    if not values:
        return {"n": 0, "mean": None, "ci95": [None, None], "p_two_sided_bootstrap": None, "seeds": []}
    if repetitions < 100:
        raise ValueError("repetitions must be at least 100")
    n = len(values)
    block = block_length or max(1, round(n ** (1 / 3)))
    block = min(n, max(1, block))
    observed_mean = sum(values) / n
    centered = [value - observed_mean for value in values]
    all_draws: list[float] = []
    null_draws: list[float] = []
    seed_results = []
    for seed in seeds:
        rng = random.Random(int(seed))
        draws = []
        null_samples = []
        for _ in range(repetitions):
            sample: list[float] = []
            null_sample: list[float] = []
            while len(sample) < n:
                start = rng.randrange(n)
                indices = [(start + offset) % n for offset in range(block)]
                sample.extend(values[index] for index in indices)
                null_sample.extend(centered[index] for index in indices)
            draws.append(sum(sample[:n]) / n)
            null_samples.append(sum(null_sample[:n]) / n)
        all_draws.extend(draws)
        null_draws.extend(null_samples)
        seed_results.append({
            "seed": int(seed),
            "mean": sum(draws) / len(draws),
            "ci95": [quantile(draws, 0.025), quantile(draws, 0.975)],
        })
    extreme = sum(abs(value) >= abs(observed_mean) for value in null_draws)
    p_value = (extreme + 1) / (len(null_draws) + 1)
    return {
        "n": n,
        "block_length": block,
        "mean": observed_mean,
        "ci95": [quantile(all_draws, 0.025), quantile(all_draws, 0.975)],
        "p_two_sided_bootstrap": min(1.0, p_value),
        "p_value_method": "CENTERED_MOVING_BLOCK_BOOTSTRAP_NULL",
        "seeds": seed_results,
        "repetitions_per_seed": repetitions,
    }

def holm_adjust(p_values: dict[str, float]) -> dict[str, float]:
    ordered = sorted(p_values.items(), key=lambda item: item[1])
    count = len(ordered)
    adjusted: dict[str, float] = {}
    running = 0.0
    for index, (name, p_value) in enumerate(ordered):
        candidate = min(1.0, (count - index) * p_value)
        running = max(running, candidate)
        adjusted[name] = running
    return adjusted


def paired_engine_comparisons(
    predictions: list[dict[str, Any]],
    control_engine: str = CONTROL_ENGINE,
    repetitions: int = 2000,
) -> list[dict[str, Any]]:
    cohorts: dict[tuple[str, str, str, str, str], dict[str, dict[str, tuple[bool, str, str]]]] = defaultdict(lambda: defaultdict(dict))
    for row in predictions:
        status = row.get("status")
        if status not in {"HIT", "MISS"} or not row.get("event_id") or not row.get("engine_id"):
            continue
        event_date = row.get("event_date") or row.get("draw_date") or row.get("target_date")
        event_slot = row.get("event_slot") or row.get("draw_slot") or row.get("target_slot") or row.get("slot")
        calendar_status = row.get("calendar_status")
        engine_version = row.get("engine_version")
        if not event_date or not event_slot or not calendar_status or not engine_version:
            raise ValueError("paired comparisons require event date/slot, calendar_status and engine_version")
        cohort = (
            str(row.get("universe", "")),
            str(row.get("target", "")),
            str(event_slot),
            str(calendar_status),
            str(engine_version),
        )
        engine_id = str(row["engine_id"])
        event_id = str(row["event_id"])
        if event_id in cohorts[cohort][engine_id]:
            raise ValueError(f"duplicate forecast for engine/event: {engine_id}/{event_id}")
        cohorts[cohort][engine_id][event_id] = (status == "HIT", str(event_date), str(event_slot))

    reports = []
    raw_p: dict[str, float] = {}
    for cohort, engines in sorted(cohorts.items()):
        universe, target, slot, calendar_status, engine_version = cohort
        control = engines.get(control_engine, {})
        if not control:
            continue
        for engine_id, outcomes in sorted(engines.items()):
            if engine_id == control_engine:
                continue
            common = set(outcomes) & set(control)
            if not common:
                continue
            ordered = sorted(
                common,
                key=lambda event: (outcomes[event][1], outcomes[event][2], event),
            )
            differences = [int(outcomes[event][0]) - int(control[event][0]) for event in ordered]
            engine_hits = sum(outcomes[event][0] for event in ordered)
            control_hits = sum(control[event][0] for event in ordered)
            boot = moving_block_bootstrap(differences, repetitions=repetitions)
            family_key = "|".join((universe, target, slot, calendar_status, engine_version, engine_id))
            row = {
                "universe": universe,
                "target": target,
                "slot": slot,
                "calendar_status": calendar_status,
                "engine_version": engine_version,
                "engine_id": engine_id,
                "control_engine": control_engine,
                "paired_events": len(ordered),
                "ordered_event_ids": ordered,
                "engine_hits": engine_hits,
                "control_hits": control_hits,
                "engine_hit_rate": engine_hits / len(ordered),
                "engine_hit_rate_ci95": wilson_interval(engine_hits, len(ordered)),
                "control_hit_rate": control_hits / len(ordered),
                "control_hit_rate_ci95": wilson_interval(control_hits, len(ordered)),
                "paired_hit_rate_delta": sum(differences) / len(differences),
                "paired_delta_ci95": boot["ci95"],
                "p_two_sided_bootstrap": boot["p_two_sided_bootstrap"],
                "p_value_method": boot["p_value_method"],
                "bootstrap_seeds": boot["seeds"],
                "_holm_key": family_key,
            }
            raw_p[family_key] = float(boot["p_two_sided_bootstrap"])
            reports.append(row)

    # One predeclared family across all candidate engines and reported cohorts.
    adjusted = holm_adjust(raw_p)
    for row in reports:
        row["p_holm"] = adjusted[row["_holm_key"]]
        row["holm_family_size"] = len(raw_p)
        del row["_holm_key"]
    return reports

def entropy_bits(sequence: list[int]) -> float:
    if not sequence:
        return 0.0
    counts = Counter(sequence)
    n = len(sequence)
    return -sum((count / n) * math.log2(count / n) for count in counts.values())


def entropy_rate_bits(sequence: list[int]) -> float:
    if len(sequence) < 2:
        return 0.0
    transitions: dict[int, Counter[int]] = defaultdict(Counter)
    for previous, current in zip(sequence, sequence[1:]):
        transitions[previous][current] += 1
    total = len(sequence) - 1
    weighted = 0.0
    for counts in transitions.values():
        count = sum(counts.values())
        weighted += (count / total) * entropy_bits_from_counts(counts)
    return weighted


def entropy_bits_from_counts(counts: Counter[int]) -> float:
    total = sum(counts.values())
    if not total:
        return 0.0
    return -sum((count / total) * math.log2(count / total) for count in counts.values())


def _markov_next(previous: int, transitions: dict[int, Counter[int]], marginal: list[int], rng: random.Random) -> int:
    counts = transitions.get(previous)
    if not counts:
        return rng.choice(marginal)
    options = sorted(set(marginal) | set(counts))
    weights = [counts[value] + 0.5 for value in options]
    return rng.choices(options, weights=weights, k=1)[0]


def simulate_reference_worlds(
    sequence: list[int],
    worlds: int = 500,
    seed: int = 20261228,
) -> dict[str, Any]:
    if worlds < 1:
        raise ValueError("worlds must be positive")
    if len(sequence) < 2:
        return {"n": len(sequence), "status": "INSUFFICIENT_SEQUENCE"}
    if any(not isinstance(value, int) or not 1 <= value <= 25 for value in sequence):
        raise ValueError("sequence must contain integer groups 1..25")
    rng = random.Random(seed)
    n = len(sequence)
    marginal = list(sequence)
    transitions: dict[int, Counter[int]] = defaultdict(Counter)
    for previous, current in zip(sequence, sequence[1:]):
        transitions[previous][current] += 1
    block = max(1, round(n ** (1 / 3)))
    families: dict[str, list[tuple[float, float]]] = {
        "UNIFORM_IID": [],
        "EMPIRICAL_MARGINAL_IID": [],
        "EMPIRICAL_MARKOV": [],
        "CIRCULAR_BLOCK_BOOTSTRAP": [],
    }
    for _ in range(worlds):
        uniform = [rng.randint(1, 25) for _ in range(n)]
        marginal_iid = [rng.choice(marginal) for _ in range(n)]
        markov = [rng.choice(marginal)]
        for _step in range(1, n):
            markov.append(_markov_next(markov[-1], transitions, marginal, rng))
        block_sample: list[int] = []
        while len(block_sample) < n:
            start = rng.randrange(n)
            block_sample.extend(sequence[(start + offset) % n] for offset in range(block))
        for name, sample in (
            ("UNIFORM_IID", uniform),
            ("EMPIRICAL_MARGINAL_IID", marginal_iid),
            ("EMPIRICAL_MARKOV", markov),
            ("CIRCULAR_BLOCK_BOOTSTRAP", block_sample[:n]),
        ):
            families[name].append((entropy_bits(sample), entropy_rate_bits(sample)))
    output = {}
    for name, metrics in families.items():
        marginal_values = [item[0] for item in metrics]
        rate_values = [item[1] for item in metrics]
        output[name] = {
            "worlds": worlds,
            "entropy_marginal_mean": sum(marginal_values) / worlds,
            "entropy_marginal_ci95": [quantile(marginal_values, 0.025), quantile(marginal_values, 0.975)],
            "entropy_rate_mean": sum(rate_values) / worlds,
            "entropy_rate_ci95": [quantile(rate_values, 0.025), quantile(rate_values, 0.975)],
        }
    return {
        "n": n,
        "seed": seed,
        "real_entropy_marginal_bits": entropy_bits(sequence),
        "real_entropy_rate_bits": entropy_rate_bits(sequence),
        "interpretation": "DIAGNOSTIC_ONLY_NOT_CALIBRATION_OR_PREDICTIVE_ADVANTAGE",
        "families": output,
    }


def calibrated_probability_metrics(predictions: list[dict[str, Any]]) -> dict[str, Any]:
    rows = []
    for row in predictions:
        if row.get("target") not in {"G1", "G2", "G3", "G4", "G5"}:
            continue
        if row.get("probability_status") != "CALIBRATED":
            continue
        probabilities = row.get("probabilities")
        observed = row.get("observed_group")
        if not isinstance(probabilities, list) or len(probabilities) != 25 or not isinstance(observed, int) or not 1 <= observed <= 25:
            continue
        values = [float(value) for value in probabilities]
        if any(not math.isfinite(value) or value < 0 or value > 1 for value in values):
            continue
        if abs(sum(values) - 1.0) > 1e-8:
            continue
        rows.append((values, observed))
    if not rows:
        return {"status": "NO_CALIBRATED_PROBABILITIES", "n": 0, "logloss_bits": None, "brier": None}
    logloss = 0.0
    brier = 0.0
    for probabilities, observed in rows:
        logloss -= math.log2(max(1e-15, probabilities[observed - 1]))
        brier += sum((probability - (1.0 if index == observed - 1 else 0.0)) ** 2 for index, probability in enumerate(probabilities))
    return {
        "status": "CALIBRATED_ROWS_ONLY",
        "n": len(rows),
        "logloss_bits": logloss / len(rows),
        "brier": brier / len(rows),
    }


def build_report(payload: dict[str, Any], repetitions: int = 2000, worlds: int = 500) -> dict[str, Any]:
    predictions = payload.get("predictions", [])
    if not isinstance(predictions, list):
        raise ValueError("predictions must be a list")
    comparisons = paired_engine_comparisons(predictions, repetitions=repetitions)
    references = {}
    for key, sequence in payload.get("sequences", {}).items():
        parts = str(key).split("|")
        target = parts[1] if len(parts) > 1 else ""
        if target == "TODOS":
            references[key] = {"status": "NOT_APPLICABLE_EVENT_LEVEL_NO_CROSS_POSITION_SEQUENCE"}
            continue
        if target not in {"G1", "G2", "G3", "G4", "G5"}:
            references[key] = {"status": "SKIPPED_UNKNOWN_OR_UNSPECIFIED_TARGET"}
            continue
        if isinstance(sequence, list) and len(sequence) >= 2:
            references[key] = simulate_reference_worlds(sequence, worlds=worlds)
    return {
        "status": "RESEARCH_REPORT_NOT_HOMOLOGATION",
        "prediction_rows": len(predictions),
        "paired_engine_comparisons_vs_uniform": comparisons,
        "calibrated_probability_metrics": calibrated_probability_metrics(predictions),
        "synthetic_reference_diagnostics": references,
        "limitations": [
            "bootstrap and synthetic worlds do not replace an untouched out-of-sample test",
            "only predictions paired to the same event, universe, target and slot are compared",
            "probability metrics are suppressed unless probability_status is CALIBRATED",
            "synthetic references are diagnostic and never auto-calibrate a motor",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="JSON export with predictions and optional sequences")
    parser.add_argument("--output", help="output JSON path (default: stdout)")
    parser.add_argument("--repetitions", type=int, default=2000)
    parser.add_argument("--worlds", type=int, default=500)
    args = parser.parse_args()
    raw = Path(args.input).read_bytes()
    payload = json.loads(raw.decode("utf-8"))
    report = build_report(payload, repetitions=args.repetitions, worlds=args.worlds)
    report["input_sha256"] = hashlib.sha256(raw).hexdigest()
    text = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    if args.output:
        Path(args.output).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
