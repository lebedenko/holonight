# SPDX-License-Identifier: GPL-3.0-or-later
import tempfile
import unittest
from pathlib import Path

from scripts.m13d import compare, frame_budgets, p95, read_cycles, settings_summary


class Measurements(unittest.TestCase):
    def test_dispatch_nearest_rank(self):
        self.assertEqual(p95(range(30, 0, -1)), 29)

    def test_resample_within_pairs(self):
        pairs = [(n, n / 2) for n in range(1, 7)]
        self.assertEqual(compare(pairs), {"gain_pct": 50, "ci95": [50, 50]})
        self.assertEqual(compare([(2, 3)] * 6)["gain_pct"], -50)

    def test_refresh_relative(self):
        self.assertEqual(frame_budgets([8, 16, 32, 40], 60), {"over_1_pct": 50, "over_2_pct": 25})
        self.assertEqual(frame_budgets([8, 16, 32, 40], 120), {"over_1_pct": 75, "over_2_pct": 50})
        with self.assertRaises(ValueError):
            frame_budgets([], 0)

    def test_settings_rejects_partial_instrumented_or_wrong_variant(self):
        with tempfile.TemporaryDirectory() as home:
            path = Path(home) / "sample.csv"
            header = "variant,cycle,operation,us,cpu_us,created\n"
            rows = [
                f"0,{cycle},{op},10,9,\n"
                for cycle in range(6)
                for op in ["broad", "wheel", *(["page"] * 6), "end", "home", "search", "clear"]
            ]
            path.write_text(header + "".join(rows))
            self.assertEqual(len(read_cycles(path, 0)), 72)
            reference = Path(home) / "1-0.csv"
            reference.write_text(path.read_text())
            log = reference.with_suffix(".log")
            log.write_text("ACCEPTANCE_FAILED")
            with self.assertRaisesRegex(ValueError, "failed reference"):
                next(settings_summary(Path(home)))
            log.write_text("window, QML and plugin evidence passed")
            (Path(home) / "1-1.log").write_text("ACCEPTANCE_FAILED")
            result = next(row for row in settings_summary(Path(home)) if row["variant"] == 1)
            self.assertEqual(result, {"run": 1, "variant": 1, "rejected": "functional check failed"})
            with self.assertRaises(ValueError):
                read_cycles(path, 1)
            for sample in [rows[:-1], rows[::-1], [rows[0].strip() + "1\n", *rows[1:]]]:
                path.write_text(header + "".join(sample))
                with self.assertRaises(ValueError):
                    read_cycles(path, 0)

    def test_incomplete_or_invalid(self):
        for pairs in ([(1, 2)] * 5, [(0, 1)] * 6, [(1, float("nan"))] * 6):
            with self.assertRaises(ValueError):
                compare(pairs)
