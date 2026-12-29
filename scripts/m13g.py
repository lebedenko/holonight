# SPDX-License-Identifier: GPL-3.0-or-later
"""Check managed contracts before accepting any timing groups."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from scripts.m13d import p95
from scripts.m13f import bootstrap, stats, validate

ROOT = Path("build/m13g")


def read(name):
    assert "DONE" in (ROOT / f"{name}.log").read_text(errors="replace").splitlines()
    rows = [
        json.loads(line) for line in (ROOT / f"{name}.jsonl").read_text().splitlines()
    ]
    assert len({r["session"] for r in rows}) == 1
    return rows


def check_contexts(row):
    v = row["v"]
    assert [s["index"] for s in row["responses"] if not s["status"]] == list(range(4))
    events = row["captures"]
    assert len(events) == len({e["env"][8] for e in events}) == 4
    for i, event in enumerate(events):
        env = event["env"]
        assert event["args"] == [f"context{i}"]
        assert env[0] and "labwc" in env[1].split(":")
        assert env[2:4] == [v + str(i) if i & bit else None for bit in (1, 2)]
        assert env[4:8] == ["manager", None, None, str(event["pid"])]
        assert env[8] and env[8] != "fake"
        assert event["locale"] == "C.UTF-8"
        assert event["path"] == "/usr/local/sbin:/usr/local/bin:/usr/bin"


def contracts():
    sessions = set()
    for name in ["contract1", "contract2"]:
        rows = read(name)
        sessions.add(rows[0]["session"])
        assert rows[-1]["survived"] == ["active"] * 8
        assert rows[-1]["logout"] == ["inactive"] * 10
        units = [r for r in rows if "unit" in r]
        assert len({r["unit"] for r in units}) == 8
        for r in units:
            props = dict(line.split("=", 1) for line in r["properties"].splitlines())
            assert props["Type"] == "exec" and props["ExitType"] == "cgroup"
            assert (
                props["Slice"] == "app-graphical.slice"
                and props["CollectMode"] == "inactive-or-failed"
            )
            assert props["WorkingDirectory"] == "/home/test/work dir"
            assert props["ControlGroup"].endswith("/app-graphical.slice/" + r["unit"])
            assert all(
                "graphical-session.target" in props[k].split()
                for k in ("After", "PartOf")
            )
        results = [r for r in rows if "approved" in r]
        assert len(results) == 9
        for r in results:
            v = r.get("v", "B")
            print(name, v, r["case"], "manager", r["approved"], "M13e", r["historical"])
            if v in "BD":
                assert not r["approved"] and r["historical"] == ["caller override"]
        contexts = [r for r in rows if r.get("case") == "contexts"]
        assert [r["v"] for r in contexts] == ["B", "D"]
        for r in contexts:
            check_contexts(r)
        cases = Counter(r.get("case") for r in rows)
        for case in (
            "literal",
            "invalid",
            "terminal -e",
            "terminal configured",
            "terminal preferred",
            "terminal fallback",
            "mixed",
        ):
            assert cases[case] == 2
        for case in (
            "unknown action",
            "action",
            "recursive",
            "recursive preference",
            "missing terminal",
            "expired",
            "survived",
            "coalesced",
            "XWayland",
        ):
            assert cases[case] == 1
    assert len(sessions) == 2


def check(row):
    kind, v = row["kind"], row["v"]
    if kind not in ("custom", "terminal") and (kind, v) != ("distinct", "B"):
        validate(row)
        return
    assert not row.get("failure") and not row["phases"]
    responses = row["responses"]
    assert all(
        s["status"] == 0
        and s["v"] == v
        and s["result"] == ("LaunchAccepted" if v == "D" else "")
        for s in responses
    )
    starts = Counter(e[1] for e in row["events"] if e[-1] == "started")
    if kind == "distinct":
        assert [s["index"] for s in responses] == list(range(4))
        assert max(s["start"] for s in responses) < min(
            s["start"] + s["ns"] for s in responses
        )
        assert starts == Counter(f"Trial{i}" for i in range(4))
    else:
        assert len(responses) == 1
        assert starts == ({"TerminalTrial": 1} if kind == "terminal" else {})
        if kind == "terminal":
            assert row["focus"] > 0 and row["appearance"] > 0


def gate():
    contracts()
    stress = read("bursts")[2:]
    assert [r["seq"] for r in stress] == list(range(60))
    for row in stress:
        assert row["kind"] == "distinct" and row["v"] == "D"
        check(row)
    rows = read("regression")[2:]
    assert len(rows) == 15
    for row in rows:
        check(row)


def latency_gates(kind, metric, values):
    tail = p95(values)
    if kind in ("new", "paired", "terminal", "custom") and metric == "ack":
        return {"required": tail < 100_000_000, "preferred": tail <= 50_000_000}
    if kind in ("existing", "minimized", "workspace", "already"):
        if metric == "ack":
            return {"acknowledgement": tail <= 20_000_000}
        if metric == "focus":
            return {"confirmed": tail <= 50_000_000}
    return {}


def report():
    rows = read("matrix")
    groups = defaultdict(list)
    for row in rows[2:]:
        check(row)
        groups[row["kind"], row["batch"], row["v"]].append(row)
    matrix = {
        "new": "ABCD",
        "paired": "ABCD",
        "custom": "AB",
        "terminal": "BD",
        "existing": "C",
        "minimized": "C",
        "workspace": "C",
        "already": "C",
    }
    expected = {
        (kind, b, v): 30
        for kind, variants in matrix.items()
        for b in (1, 2)
        for v in variants
    }
    expected.update({("warm", 0, v): 1 for v in "ABCD"})
    expected.update({("distinct", 0, v): 10 for v in "BD"})
    expected["same", 0, "D"] = 10
    assert set(groups) == set(expected)
    for key, n in expected.items():
        assert [r["seq"] for r in groups[key]] == list(range(n))
    sessions = {rows[0]["session"]}
    for name in ["contract1", "contract2", "regression", "bursts"] + [
        f"cold{v}{i}" for i in range(5) for v in "BD"
    ]:
        meta, guest, *samples = read(name)
        assert (
            meta["pins"] == rows[0]["pins"] and meta["packages"] == rows[0]["packages"]
        )
        for binary in [
            "holonight-shell",
            "holonight-shortcut",
            "native",
            "fixture",
            "libholonight_backend_labwc.so",
        ]:
            assert guest["hashes"][binary] == rows[1]["hashes"][binary]
        assert meta["session"] not in sessions
        sessions.add(meta["session"])
        if name.startswith("cold"):
            (trial,) = samples
            check(trial)
            assert trial["kind"] == "cold" and trial["v"] == name[4]
            groups["cold", 0, name[4]].append(trial)
    print("kind batch variant metric successes failures median p95 max >20 >50 >100")
    for key, group in groups.items():
        metrics = {"ack": [s["ns"] for r in group for s in r["responses"]]}
        for metric in ("appearance", "focus", "client"):
            if metric in group[0] and not (
                metric == "appearance"
                and key[0] in ("existing", "minimized", "workspace")
            ):
                metrics[metric] = [r[metric] for r in group]
        for metric, values in metrics.items():
            print(*key, metric, len(values), 0, *stats(values))
            for criterion, passed in latency_gates(key[0], metric, values).items():
                print("gate", *key, criterion, "pass" if passed else "miss")
    for batch, order in enumerate(("ABCD", "DCBA"), 1):
        for kind, sequence in (
            ("paired", order * 30),
            ("new", "".join(v * 30 for v in order)),
        ):
            assert (
                "".join(
                    r["v"]
                    for r in rows
                    if r.get("kind") == kind and r["batch"] == batch
                )
                == sequence
            )
        for pair in ("AB", "CD", "BD"):
            paired = zip(*(groups["paired", batch, v] for v in pair), strict=True)
            print(
                order,
                pair,
                *bootstrap(
                    [
                        (a["responses"][0]["ns"], b["responses"][0]["ns"])
                        for a, b in paired
                    ]
                ),
            )
    diagnostic = read("phases")
    assert diagnostic[1]["hashes"]["native"] != rows[1]["hashes"]["native"]
    phases = defaultdict(list)
    for row in diagnostic[2:]:
        assert row["mode"] == "diagnostic" and row["phases"]
        check(dict(row, phases=[]))
        stamps = {name: int(ns) for name, ns in row["phases"]}
        if "launch" in stamps:
            start = row["responses"][0]["start"]
            exit_time = start + row["responses"][0]["ns"]
            assert start < stamps["launch"] < stamps["ack"] < exit_time
            key = row["kind"], row["v"]
            phases[*key, "preparation"].append(stamps["launch"] - start)
            phases[*key, "backend"].append(stamps["ack"] - stamps["launch"])
            phases[*key, "exit"].append(exit_time - stamps["ack"])
    for v in "BD":
        assert len(phases["new", v, "backend"]) == 30
        assert len(phases["terminal", v, "backend"]) == 10
    for key, samples in sorted(phases.items()):
        print("diagnostic", *key, len(samples), 0, *stats(samples))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Evidence verification requires assertions")
    gate()
    if "--contracts" not in sys.argv:
        report()
