# SPDX-License-Identifier: GPL-3.0-or-later
"""Check a guest JSONL capture offline. Report all launch contract gaps."""

import json
import sys
from pathlib import Path


def gaps(name, case, event):
    if case == "custom":
        expected = [name, "two words", "雪", "", "$HOME", "$USER", "a;b", "$(true)", "*", "%c", "end"]
        cwd = "/home/test"
    else:
        desktop = "wrapped" if case == "wrapped" else "normal"
        expected = [
            case,
            "Test App",
            f"/home/test/.local/share/applications/{desktop}.desktop",
            "--icon",
            "test-icon",
            "%",
        ]
        if case != "action":
            expected.append("two words")
        cwd = "/home/test/work dir"
    if event["args"] != expected:
        yield "argv"
    if event["cwd"] != cwd:
        yield "directory"
    display, desktop, token, startup, app, listen, notify, pid, invocation, wrapper = event["env"]
    if not display or "labwc" not in desktop.split(":"):
        yield "session"
    if (token, startup) != ("fixture", "start"):
        yield "activation"
    if app != "caller":
        yield "caller override"
    if listen or notify or pid != str(event["pid"]) or not invocation or invocation == "fake":
        yield "service controls"
    if wrapper != ("-e" if case == "wrapped" else None):
        yield "terminal"


def verify(rows):
    failures = []
    for name in ("holonight-shortcut", "daemon", "native"):
        for case in (
            "custom",
            "normal",
            "wrapped",
            "action",
            "missing",
            "unavailable",
            "rejected",
            "concurrent",
        ):
            (row,) = [r for r in rows if r.get("name") == name and r["case"] == case]
            events, status = row["events"], row["status"]
            if case == "concurrent":
                assert [s[0] for s in status] == [0, 0, 1, 0]
                assert sorted(e["args"] for e in events) == [[name + str(i)] for i in (0, 1, 3)]
            elif case in ("missing", "unavailable", "rejected"):
                assert status[0] == 1 and not events
            else:
                assert status[0] == 0 and len(events) == 1
                failures.extend(f"{name} {case} {gap}" for gap in gaps(name, case, events[0]))
    units = [r for r in rows if "unit" in r]
    assert len({r["unit"] for r in units}) == 3
    for r in units:
        props = dict(line.split("=", 1) for line in r["props"])
        assert props["Type"] == "exec" and props["ExitType"] == "cgroup"
        assert props["Slice"] == "app-graphical.slice" and props["CollectMode"] == "inactive-or-failed"
        assert props["ControlGroup"].endswith("/app-graphical.slice/" + r["unit"])
        assert all("graphical-session.target" in props[k].split() for k in ("After", "PartOf"))
    (restart,) = [r for r in rows if "survived" in r]
    assert restart["old"] != restart["new"] and restart["survived"].split() == ["active"] * 3
    (lock,) = [r for r in rows if "blocked" in r]
    assert lock["blocked"] and lock["native_finished"]
    (pair,) = [r for r in rows if "unlocked" in r]
    assert pair["unlocked"][0] == pair["direct"][0] == 0 and len(pair["events"]) == 2
    for key, code, count in (("masked", 1, 0), ("recovery", 0, 1), ("interrupted", 0, 1)):
        (row,) = [r for r in rows if key in r]
        assert row[key][0] == code and len(row["events"]) == count
    assert rows[-1]["logout"] == ["inactive"] * 5
    return failures


if __name__ == "__main__":
    failures = verify([json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()])
    for failure in failures:
        print(failure)
    sys.exit(bool(failures))
