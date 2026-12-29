# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from scripts.m13f import bootstrap, stats, validate


class ActivationMeasurements(unittest.TestCase):
    def test_nearest_rank_and_strict_exceedances(self):
        self.assertEqual(
            stats([20_000_000] * 18 + [50_000_000, 101_000_000]), [20, 50, 101, 2, 1, 1]
        )

    def test_matched_bootstrap(self):
        self.assertEqual(bootstrap([(100, 75)] * 30), [25, 25, 25])

    def test_duplicate_or_misattributed_response_invalidates_burst(self):
        row = {
            "kind": "same",
            "v": "C",
            "phases": [],
            "events": [["1", "Trial0", "25", "started"]],
            "responses": [
                {
                    "status": 0,
                    "v": "C",
                    "start": i,
                    "ns": 10,
                    "index": 0,
                    "result": "Pending" if i else "LaunchAccepted",
                }
                for i in range(4)
            ],
        }
        validate(row)
        with self.assertRaises(AssertionError):
            validate(dict(row, events=row["events"] * 2))
        row["responses"][1]["result"] = "LaunchAccepted"
        with self.assertRaises(AssertionError):
            validate(row)

    def test_reject_instrumented_or_failed_samples(self):
        for row in [{"phases": [["send", "5"]]}, {"failure": "no window"}]:
            with self.assertRaises(AssertionError):
                validate(row)
