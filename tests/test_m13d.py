# SPDX-License-Identifier: GPL-3.0-or-later
import json
import tempfile
import unittest
from pathlib import Path

from scripts.m13d import (
    compare,
    frame_budgets,
    idle_report,
    p95,
    read_cycles,
    settings_summary,
)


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


class IdleReport(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.paths = [Path(home.name) / state for state in ("managed", "unmanaged", "restored")]
        for path in self.paths:
            self.write_run(path)

    def write_run(self, path, changed=False, truncated=False, replaced=False):
        enabled = path.name != "unmanaged"
        pids = {"shell": 1, "compositor": 2, "settings": 3}
        meta = {
            "state": path.name,
            "settle": 60,
            "pids": pids,
            "start_ticks": dict.fromkeys(pids, 10),
            "config": {
                "enabled": enabled,
                "profile_without_enabled": "same",
                "checksums": {"holonight/shortcuts.toml": str(enabled), "runtime/rc.xml": str(changed)},
            },
            "sha256": {},
            "display": "test",
            "environment": {},
            "power": {},
        }
        timing = {"duration_seconds": 600, "interval_seconds": 10, "clock_ticks_per_second": 100}
        rows = [meta, timing]
        for i in range(61):
            row = {"type": "sample", "elapsed_seconds": 10 * i}
            for key, pid in pids.items():
                thread = {
                    "start_ticks": 11 if replaced and i == 10 else 10,
                    "name": key,
                    "user_ticks": i * (20 if enabled else 10),
                    "system_ticks": 0,
                    "voluntary_ctxt_switches": i,
                    "nonvoluntary_ctxt_switches": None,
                }
                row[key] = dict(thread, pid=pid, threads={"1": thread}, rss_kib=i, pss_bytes=None)
                row[key + "_delta"] = {"drm_engine_ns": {"gpu": {"render": 7}}}
            rows.append(row)
        rows.extend([{"reason": "duration_elapsed"}, {"type": "verified"}])
        path.write_text("\n".join(map(json.dumps, rows[:-1] if truncated else rows)))

    def test_minutes_and_totals(self):
        rows = list(idle_report(self.paths))
        self.assertEqual(len(rows), 33)
        self.assertEqual(rows[0]["minute"], 1)
        self.assertEqual(rows[0]["managed"]["drm_engine_ns"]["gpu"]["render"], 42)
        self.assertEqual(rows[9]["managed"]["persistent_threads"]["1"]["voluntary_ctxt_switches"], 6)
        self.assertEqual(rows[-1]["process"], "settings")
        self.assertIsNone(rows[-1]["minute"])
        self.assertEqual(rows[-1]["managed"]["rss_delta_kib"], 60)
        self.assertIsNone(rows[-1]["managed"]["pss_delta_kib"])
        self.assertEqual(rows[-1]["delta_vs_unmanaged_pp"], {"managed": 1, "restored": 1})

    def test_rejects_incomparable_runs(self):
        for issue in ("changed", "truncated", "replaced"):
            with self.subTest(issue=issue), self.assertRaises(ValueError):
                self.write_run(self.paths[-1], **{issue: True})
                list(idle_report(self.paths))
