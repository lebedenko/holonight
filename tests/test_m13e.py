# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from scripts.m13e import batches, report, summary, validate


class BackendMeasurements(unittest.TestCase):
    def test_order_and_counts(self):
        plan = list(batches())
        self.assertEqual([len(names) for _, _, names in plan], [30] * 6 + [90] * 2 + [40] * 2)
        self.assertEqual(plan[6][2], plan[7][2][::-1])
        self.assertEqual(plan[6][2], ["holonight-shortcut", "daemon", "native"] * 30)

    def test_failed_samples_and_strict_counts(self):
        rows = [{"ns": v * 1000000, "status": int(v > 100)} for v in [50] * 28 + [100, 101]]
        self.assertEqual(
            summary(rows),
            {
                "median": 50,
                "p95": 100,
                "maximum": 101,
                "success": 29,
                "total": 30,
                "over50": 2,
                "over100": 1,
            },
        )

    def test_matched_comparison_requires_complete_success(self):
        names = list(batches())[7][2]
        rows = [
            {"name": n, "index": i, "status": 0, "ns": (1, 2, 4)[i % 3]} for i, n in enumerate(names)
        ]
        self.assertEqual(report(names, rows)["daemon->native"]["ci95"], [50, 50])
        rows[0]["status"] = "TimeoutExpired"
        self.assertNotIn("daemon->native", report(names, rows))
        with self.assertRaises(ValueError):
            report(names, rows[1:])

    def test_reject_drift(self):
        state = {"daemon": 3, "daemon_id": "abc", "pipes": [True, True], "load": 1, "config": "a"}
        validate(dict(state, daemon=0, pipes=[False, False]), state, cold=True)
        validate(state, dict(state, load=2))
        for change in [
            {"daemon_id": "new"},
            {"config": "b"},
            {"pipes": [False, True]},
        ]:
            with self.assertRaises(RuntimeError):
                validate(state, dict(state, **change))
