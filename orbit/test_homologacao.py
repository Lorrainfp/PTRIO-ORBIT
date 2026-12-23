#!/usr/bin/env python3
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from homologacao import temporal_issue, _is_placeholder


class HomologacaoTest(unittest.TestCase):
    def test_capture_before_draw_is_rejected(self):
        event = {"draw_date": "2026-12-20", "draw_time": "09:00", "position": 1}
        obs = {
            "raw_id": 70, "source_name": "OJOGODOBICHO",
            "captured_at_utc": "2026-12-20T05:29:25+00:00", "milhar": "1086",
        }
        issue = temporal_issue(event, obs)
        self.assertIsNotNone(issue)
        self.assertEqual(issue["raw_id"], 70)
        self.assertEqual(issue["reason"], "captura_anterior_ao_evento")
        self.assertEqual(issue["capture_basis"], "filename_timestamp")
        self.assertEqual(issue["capture_local"][11:16], "02:29")

    def test_capture_after_draw_is_allowed(self):
        event = {"draw_date": "2026-12-20", "draw_time": "09:00", "position": 1}
        obs = {"raw_id": 73, "captured_at_utc": "2026-12-20T12:14:35+00:00", "milhar": "8374"}
        self.assertIsNone(temporal_issue(event, obs))

    def test_ingested_after_draw_is_accepted_as_legacy_temporal_evidence(self):
        event = {"draw_date": "2026-12-20", "draw_time": "09:00", "position": 1}
        obs = {
            "raw_id": 4, "ingested_at_utc": "2026-12-20T16:00:00+00:00",
            "capture_time_basis": "ingested_at_only", "milhar": "1086",
        }
        self.assertIsNone(temporal_issue(event, obs))

    def test_missing_capture_time_blocks_homologation(self):
        event = {"draw_date": "2026-12-20", "draw_time": "09:00", "position": 1}
        self.assertEqual(
            temporal_issue(event, {"raw_id": 9})["reason"],
            "captura_sem_timestamp",
        )

    def test_zero_placeholder_is_classified_as_no_result(self):
        self.assertTrue(_is_placeholder({"row_json": '{"milhar":"0000","grupo":"0"}'}))
        self.assertFalse(_is_placeholder({"row_json": '{"milhar":"1086","grupo":"22"}'}))


if __name__ == "__main__":
    unittest.main()
