# SPDX-License-Identifier: GPL-3.0-or-later
import unittest

from scripts.m13g import check, check_contexts, latency_gates


class NativeQualification(unittest.TestCase):
    def test_contexts_reject_stale_fields_leaks_and_crossed_responses(self):
        events = [
            {
                "args": [f"context{i}"],
                "pid": i,
                "env": [
                    "wayland-0",
                    "labwc",
                    token,
                    startup,
                    "manager",
                    None,
                    None,
                    str(i),
                    f"id{i}",
                    None,
                ],
                "path": "/usr/local/sbin:/usr/local/bin:/usr/bin",
                "locale": "C.UTF-8",
            }
            for i, (token, startup) in enumerate(
                [(None, None), ("D1", None), (None, "D2"), ("D3", "D3")]
            )
        ]
        row = {
            "v": "D",
            "responses": [{"index": i, "status": 0} for i in range(4)],
            "captures": events,
        }
        check_contexts(row)
        for field, value in [
            (2, "old"),
            (3, "D2"),
            (4, "caller"),
            (5, "42"),
            (6, "socket"),
            (7, "123"),
            (8, "id1"),
        ]:
            with self.subTest(field=field):
                env = events[0]["env"]
                old = env[field]
                env[field] = value
                with self.assertRaises(AssertionError):
                    check_contexts(row)
                env[field] = old
        row["responses"].reverse()
        with self.assertRaises(AssertionError):
            check_contexts(row)

    def test_gates_use_unrounded_nearest_rank(self):
        self.assertFalse(latency_gates("new", "ack", [100_000_000])["required"])
        self.assertTrue(latency_gates("paired", "ack", [99_999_999])["required"])
        self.assertTrue(latency_gates("new", "ack", [50_000_000])["preferred"])
        self.assertTrue(
            latency_gates("existing", "ack", [20_000_000])["acknowledgement"]
        )
        self.assertFalse(latency_gates("minimized", "focus", [50_000_001])["confirmed"])
        self.assertEqual(latency_gates("new", "focus", [140_000_000]), {})

    def test_direct_burst_requires_distinct_starts_and_overlap(self):
        row = {
            "v": "B",
            "kind": "distinct",
            "phases": [],
            "events": [["1", f"Trial{i}", str(i), "started"] for i in range(4)],
            "responses": [
                {"index": i, "v": "B", "status": 0, "result": "", "start": i, "ns": 10}
                for i in range(4)
            ],
        }
        check(row)
        with self.assertRaises(AssertionError):
            check(dict(row, events=row["events"][:-1]))
        row["responses"][-1]["start"] = 10
        with self.assertRaises(AssertionError):
            check(row)

    def test_terminal_requires_a_matching_window(self):
        row = {
            "kind": "terminal",
            "v": "D",
            "phases": [],
            "responses": [{"v": "D", "status": 0, "result": "LaunchAccepted"}],
            "focus": 3,
            "appearance": 2,
            "events": [["1", "TerminalTrial", "1", "started"]],
        }
        check(row)
        for events in [[], row["events"] * 2, [["1", "Trial0", "1", "started"]]]:
            with self.assertRaises(AssertionError):
                check(dict(row, events=events))
