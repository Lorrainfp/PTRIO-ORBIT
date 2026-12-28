import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from statistical_homologation import (
    build_report, moving_block_bootstrap, simulate_reference_worlds, wilson_interval
)


class StatisticalHomologationTests(unittest.TestCase):
    def test_wilson_interval_is_bounded(self):
        interval = wilson_interval(12, 100)
        self.assertLessEqual(0.0, interval["low"])
        self.assertLessEqual(interval["high"], 1.0)
        self.assertLess(interval["low"], interval["high"])

    def test_bootstrap_reproducible_across_fixed_seeds(self):
        values = [1, 0, 1, 1, 0, 0, 1, 0] * 4
        first = moving_block_bootstrap(values, repetitions=200, seeds=(7, 13))
        second = moving_block_bootstrap(values, repetitions=200, seeds=(7, 13))
        self.assertEqual(first, second)
        self.assertEqual(len(first["seeds"]), 2)

    def test_synthetic_families_are_separate_and_deterministic(self):
        sequence = [1, 1, 2, 2, 3, 1, 4, 4, 4, 2, 5, 1]
        first = simulate_reference_worlds(sequence, worlds=30, seed=91)
        second = simulate_reference_worlds(sequence, worlds=30, seed=91)
        self.assertEqual(first, second)
        self.assertEqual(set(first["families"]), {
            "UNIFORM_IID", "EMPIRICAL_MARGINAL_IID",
            "EMPIRICAL_MARKOV", "CIRCULAR_BLOCK_BOOTSTRAP"
        })
        self.assertIn("DIAGNOSTIC_ONLY", first["interpretation"])

    def test_todos_never_becomes_a_concatenated_transition_sequence(self):
        report = build_report({
            "predictions": [],
            "sequences": {
                "PTI_REGULAR|TODOS|09:00": [1, 2, 3, 4, 5, 6],
                "PTI_REGULAR|G1|09:00": [1, 2, 3, 1, 2, 3],
            },
        }, repetitions=200, worlds=20)
        refs = report["synthetic_reference_diagnostics"]
        self.assertEqual(
            refs["PTI_REGULAR|TODOS|09:00"]["status"],
            "NOT_APPLICABLE_EVENT_LEVEL_NO_CROSS_POSITION_SEQUENCE",
        )
        self.assertIn("families", refs["PTI_REGULAR|G1|09:00"])

    def test_report_compares_only_matched_events_and_hides_uncalibrated_probs(self):
        predictions = []
        for event, engine_status, control_status in [
            ("e1", "HIT", "MISS"), ("e2", "MISS", "MISS"),
            ("e3", "HIT", "HIT"), ("e4", "HIT", "MISS"),
        ]:
            predictions.extend([
                {"universe":"PTI_REGULAR","target":"G1","slot":"09:00","event_id":event,"event_date":"2026-01-"+str(["01","02","03","04"][int(event[1:])-1]),"event_slot":"09:00",
                 "calendar_status":"VALIDATED","engine_version":"orbit_engines_v5",
                 "engine_id":"frequency_distribution_v1","status":engine_status,
                 "probability_status":"NORMALIZED_NOT_CALIBRATED","probabilities":[1/25]*25},
                {"universe":"PTI_REGULAR","target":"G1","slot":"09:00","event_id":event,"event_date":"2026-01-"+str(["01","02","03","04"][int(event[1:])-1]),"event_slot":"09:00",
                 "calendar_status":"VALIDATED","engine_version":"orbit_engines_v5",
                 "engine_id":"uniform_control_v1","status":control_status},
            ])
        report = build_report({"predictions": predictions}, repetitions=200, worlds=20)
        self.assertEqual(len(report["paired_engine_comparisons_vs_uniform"]), 1)
        comparison = report["paired_engine_comparisons_vs_uniform"][0]
        self.assertEqual(comparison["paired_events"], 4)
        self.assertEqual(report["calibrated_probability_metrics"]["status"], "NO_CALIBRATED_PROBABILITIES")


    def test_bootstrap_null_is_centered_and_has_nonzero_p_value(self):
        result = moving_block_bootstrap([0] * 40, repetitions=200, seeds=(7, 13))
        self.assertEqual(result["p_two_sided_bootstrap"], 1.0)
        self.assertEqual(result["p_value_method"], "CENTERED_MOVING_BLOCK_BOOTSTRAP_NULL")

    def test_paired_comparison_orders_by_event_date_not_event_id(self):
        rows = []
        for event_id, date in [("z-last-id", "2026-01-02"), ("a-first-id", "2026-01-01")]:
            for engine, status in [("frequency_distribution_v1", "HIT"), ("uniform_control_v1", "MISS")]:
                rows.append({
                    "universe":"PTI_REGULAR","target":"G1","slot":"09:00",
                    "event_id":event_id,"event_date":date,"event_slot":"09:00",
                    "calendar_status":"VALIDATED","engine_version":"orbit_engines_v5",
                    "engine_id":engine,"status":status,
                })
        report = build_report({"predictions": rows}, repetitions=200, worlds=20)
        self.assertEqual(report["paired_engine_comparisons_vs_uniform"][0]["ordered_event_ids"], ["a-first-id", "z-last-id"])

    def test_duplicate_engine_event_forecast_is_rejected(self):
        row = {
            "universe":"PTI_REGULAR","target":"G1","slot":"09:00",
            "event_id":"e1","event_date":"2026-01-01","event_slot":"09:00",
            "calendar_status":"VALIDATED","engine_version":"orbit_engines_v5",
            "engine_id":"frequency_distribution_v1","status":"HIT",
        }
        predictions = [row, dict(row), {
            **row, "engine_id":"uniform_control_v1", "status":"MISS"
        }]
        with self.assertRaisesRegex(ValueError, "duplicate forecast"):
            build_report({"predictions": predictions}, repetitions=200, worlds=20)



if __name__ == "__main__":
    unittest.main()
