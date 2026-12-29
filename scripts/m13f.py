# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate and report the disposable M13f sample matrix."""

import itertools
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from scripts.m13d import compare, p95

ROOT = Path("build/m13f")


def read(name):
    return [
        json.loads(line) for line in (ROOT / (name + ".jsonl")).read_text().splitlines()
    ]


def stats(values):
    data = [n / 1e6 for n in values]
    ordered = sorted(data)
    n = len(data)
    result = [median(data), p95(data), max(data)]
    assert result == [
        (ordered[n // 2] + ordered[(n - 1) // 2]) / 2,
        ordered[(95 * n - 1) // 100],
        ordered[-1],
    ]
    return [round(v, 2) for v in result] + [
        sum(v > threshold for v in data) for threshold in [20, 50, 100]
    ]


def bootstrap(pairs):
    result = compare(pairs)
    gains = [100 * (a - b) / a for a, b in pairs]
    rng = random.Random(13)
    n = len(gains)

    def middle(values):
        x = sorted(values)
        return (x[n // 2] + x[(n - 1) // 2]) / 2

    samples = sorted(
        middle(gains[int(rng.random() * n)] for _ in pairs) for _ in range(5000)
    )
    independent = [middle(gains), samples[124], samples[4874]]
    assert all(
        math.isclose(x, y, abs_tol=1e-10)
        for x, y in zip(independent, [result["gain_pct"], *result["ci95"]])
    )
    return [round(v, 2) for v in independent]


def validate(row):
    assert not row.get("failure") and not row["phases"]
    kind = row["kind"]
    responses = row["responses"]
    assert all(r["status"] == 0 and r["v"] == row["v"] for r in responses)
    launches = Counter(e[1] for e in row["events"] if e[-1] == "started")
    if kind in ("same", "distinct"):
        assert len(responses) == 4
        assert max(r["start"] for r in responses) < min(
            r["start"] + r["ns"] for r in responses
        )
        count = 4 if kind == "distinct" else 1
        assert Counter(r["result"] for r in responses) == Counter(
            LaunchAccepted=count, Pending=4 - count
        )
        assert [r["index"] for r in responses] == [i % count for i in range(4)]
        assert launches == Counter("Trial" + str(i) for i in range(count))
    else:
        new = kind in ("new", "paired", "cold", "warm")
        assert launches == ({"Trial0": 1} if new else {})
        assert len(responses) == 1
        expected = (
            ("LaunchAccepted" if row["v"] in "CD" else "")
            if new
            else ("AlreadyFocused" if kind == "already" else "FocusAccepted")
        )
        assert responses[0]["result"] == expected
        if kind != "already":
            assert row["client"] > 0 and row["focus"] > 0
            assert any("Trial0:10" in r for r in row["observations"])


def report():
    if not __debug__:
        raise SystemExit("Evidence verification requires assertions")
    groups = defaultdict(list)
    rows = read("full")
    assert len({r["session"] for r in rows}) == 1
    for row in rows:
        if "kind" not in row:
            continue
        validate(row)
        groups[row["kind"], row["batch"], row["v"]].append(row)
    expected = {
        (kind, b, v) for kind in ("new", "paired") for b in (1, 2) for v in "ABCD"
    }
    expected.update(
        (kind, b, "C")
        for kind in ("existing", "minimized", "workspace", "already")
        for b in (1, 2)
    )
    expected.update((kind, 0, v) for kind in ("same", "distinct") for v in "CD")
    expected.update(("warm", 0, v) for v in "ABCD")
    assert set(groups) == expected
    assert all(len(groups["warm", 0, v]) == 1 for v in "ABCD")
    for (kind, b, v), group in groups.items():
        if kind == "warm":
            continue
        assert [r["seq"] for r in group] == list(range(10 if not b else 30))
        times = [s["ns"] for r in group for s in r["responses"]]
        print(kind, b, v, len(times), "ack", *stats(times))
        for metric in (
            ["appearance"]
            if kind in ("new", "paired")
            else ["focus", "client"]
            if kind in ("existing", "workspace", "minimized")
            else []
        ):
            print(kind, b, v, metric, *stats([r[metric] for r in group]))
    for b, order in enumerate(("ABCD", "DCBA"), 1):
        assert (
            "".join(
                r["v"] for r in rows if r.get("kind") == "paired" and r["batch"] == b
            )
            == order * 30
        )
        for pair in ("AC", "BD", "CD"):
            pairs = [
                (x["responses"][0]["ns"], y["responses"][0]["ns"])
                for x, y in zip(*(groups["paired", b, v] for v in pair), strict=True)
            ]
            print(b, pair, *bootstrap(pairs))
    sessions = {rows[0]["session"]}
    for v in "CD":
        samples = []
        for i in range(5):
            meta, guest, trial = read(f"cold{v}{i}")
            assert (
                meta["pins"] == rows[0]["pins"]
                and meta["packages"] == rows[0]["packages"]
            )
            for key in (
                "holonight-shell",
                "holonight-shortcut",
                "fixture",
                "libholonight_backend_labwc.so",
            ):
                assert guest["hashes"][key] == rows[1]["hashes"][key]
            assert (
                trial["session"] not in sessions
                and trial["v"] == v
                and trial["kind"] == "cold"
            )
            sessions.add(trial["session"])
            samples.append(trial)
        assert len({r["session"] for r in samples}) == 5
        for r in samples:
            validate(r)
        print("cold", v, *stats([r["responses"][0]["ns"] for r in samples]))
    for row in read("phases"):
        if "kind" in row:
            assert row["mode"] == "diagnostic" and row["phases"]
            stamps = row["phases"]
            print(
                "phases",
                row["kind"],
                row["v"],
                [
                    (b, round((int(y) - int(x)) / 1e6, 3))
                    for (_, x), (b, y) in itertools.pairwise(stamps)
                ],
            )
    lifecycle = read("compatibility")
    assert (
        lifecycle[-1]["survived"] == ["active"] * 8
        and lifecycle[-1]["logout"] == ["inactive"] * 10
    )
    for row in lifecycle:
        if "gaps" in row:
            print("contract", row["v"], row["case"], row["gaps"])
    for name in ["control2", "activation2"]:
        records = read(name)
        assert [r["idle"] for r in records if "idle" in r] == [0, 1, 2]
        for r in records:
            if "idle" not in r:
                continue
            a, b = r["before"], r["after"]
            print(
                name,
                r["idle"],
                (b["ticks"] - a["ticks"]) / r["hz"],
                round(b["rss"] / 2**20, 2),
                b["wakeups"] - a["wakeups"],
                r["bus"],
                b["processes"],
            )


if __name__ == "__main__":
    report()
