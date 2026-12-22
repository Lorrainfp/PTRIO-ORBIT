import unittest

from orbit.ocorrencia_walkforward import evaluate


class OccurrenceWalkForwardTests(unittest.TestCase):
    def make_events(self, n=120):
        events = []
        for i in range(n):
            # Sequência determinística com cinco posições válidas.
            groups = [((i + p * 5) % 25) + 1 for p in range(5)]
            events.append({"date": f"2026-01-{(i % 28) + 1:02d}", "time": "09:00", "groups": groups})
        return events

    def test_insufficient_evidence_never_turns_indicator_on(self):
        result = evaluate(self.make_events(70), "G1", 1)
        self.assertEqual(result["indicator"], "OFF")
        self.assertFalse(result["validated"])
        self.assertEqual(result["reason"], "evidência insuficiente")
        self.assertTrue(result["delay_is_comparator_only"])

    def test_x5_uses_event_presence_across_all_five_positions(self):
        events = [
            {"date": "2026-01-01", "time": "09:00", "groups": [7, 1, 2, 3, 4]},
            {"date": "2026-01-02", "time": "09:00", "groups": [1, 2, 3, 4, 5]},
        ]
        result = evaluate(events, "X5", 7)
        self.assertAlmostEqual(result["theoretical_chance"], 1 - (24 / 25) ** 5)
        self.assertEqual(result["n_history"], 2)

    def test_model_does_not_use_delay_as_a_positive_feature(self):
        events = self.make_events(120)
        for i, event in enumerate(events):
            event["groups"][1] = 8 if i % 2 == 0 else 9
        result = evaluate(events, "G2", 8)
        self.assertEqual(
            result["model"],
            "0.50*cumulativa + 0.30*media_50 + 0.20*recente"
        )
        self.assertTrue(result["delay_is_comparator_only"])
        for baseline in ("delay", "momentum", "acceleration", "volatility", "persistence"):
            self.assertIn(baseline, result["brier"])
            self.assertIn(baseline, result["comparison_lower95"])
        self.assertTrue(result["momentum_acceleration_volatility_persistence_are_comparators"])
        self.assertTrue(result["fdr_required"])
        self.assertEqual(result["indicator"], "OFF")
        self.assertEqual(result["reason"], "correção FDR entre 25 grupos não aplicada")

    def test_invalid_target_and_group_are_rejected(self):
        with self.assertRaises(ValueError):
            evaluate(self.make_events(), "G6", 1)
        with self.assertRaises(ValueError):
            evaluate(self.make_events(), "G1", 0)


if __name__ == "__main__":
    unittest.main()
