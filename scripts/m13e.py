# SPDX-License-Identifier: GPL-3.0-or-later
"""Physical Desktop comparison. Run python3 -m scripts.m13e from the umbrella."""

import argparse
import json
import os
import subprocess as sp
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
from threading import Barrier

from scripts import m13d

ROOT = Path("build/m13e")
HELPERS = {name: ROOT / "shell" / name for name in ("holonight-shortcut", "daemon", "native")}
CANDIDATES = ("daemon", "native")
DAEMON = "wayland-wm-app-daemon.service"


def batches():
    for run in (1, 2):
        for name in HELPERS:
            yield "standalone", run, [name] * 30
    for run, order in enumerate((list(HELPERS), list(reversed(HELPERS))), 1):
        yield "paired", run, order * 30
    for name in CANDIDATES:
        yield "burst", 1, [name] * 40


def summary(rows):
    values = [row["ns"] / 1e6 for row in rows]
    return {
        "median": median(values),
        "p95": m13d.p95(values),
        "maximum": max(values),
        "success": sum(row["status"] == 0 for row in rows),
        "total": len(rows),
        "over50": sum(v > 50 for v in values),
        "over100": sum(v > 100 for v in values),
    }


def report(names, rows):
    if [(r["index"], r["name"]) for r in rows] != list(enumerate(names)):
        raise ValueError("missing or misordered samples")
    groups = {name: [row for row in rows if row["name"] == name] for name in dict.fromkeys(names)}
    result = {name: summary(group) for name, group in groups.items()}
    if len(groups) == 3 and all(r["status"] == 0 for r in rows):
        for a, b in (
            ("holonight-shortcut", "daemon"),
            ("holonight-shortcut", "native"),
            CANDIDATES,
        ):
            result[f"{a}->{b}"] = m13d.compare(
                [(x["ns"], y["ns"]) for x, y in zip(groups[a], groups[b], strict=True)]
            )
    return result


def show(unit, prop):
    return m13d.read(["systemctl", "--user", "show", unit, "-p", prop, "--value"])


def session():
    unit = "wayland-wm@labwc.service"
    pid = int(show(unit, "MainPID"))
    runtime = Path(os.environ["XDG_RUNTIME_DIR"])
    if (
        not pid
        or m13d.backend() != "uwsm"
        or "HoloNight-Labwc" not in os.environ["XDG_CURRENT_DESKTOP"].split(":")
    ):
        raise RuntimeError("requires managed HoloNight Desktop")
    return {
        "compositor": pid,
        "invocation": show(unit, "InvocationID"),
        "config": m13d.idle_config(pid),
        "display": m13d.display(),
        "wayland": os.environ["WAYLAND_DISPLAY"],
        "daemon": int(show(DAEMON, "MainPID")),
        "daemon_id": show(DAEMON, "InvocationID"),
        "pipes": [(runtime / f"uwsm-app-daemon-{end}").is_fifo() for end in ("in", "out")],
    }


def snapshot():
    programs = [
        *HELPERS.values(),
        m13d.TRUE,
        "/usr/bin/uwsm",
        "/usr/bin/uwsm-app",
        "/usr/bin/systemd-run",
        "/usr/bin/systemctl",
        "/usr/bin/python",
        *Path("/usr/share/uwsm/modules/uwsm").glob("*.py"),
    ]
    return dict(m13d.inventory(programs), uwsm=m13d.read(["pacman", "-Q", "uwsm"]), **session())


def validate(before, after, cold=False):
    skip = {"load", "unix"}
    if cold:
        skip.update(("daemon", "daemon_id", "pipes"))
    changed = [
        k for k in before.keys() | after.keys() if k not in skip and before.get(k) != after.get(k)
    ]
    if changed or not after["daemon"] or not all(after["pipes"]):
        raise RuntimeError(f"invalid session or changed inputs {changed}")


def dispatch(env, index, name, barrier=None):
    cmd = [HELPERS[name], "dispatch", "custom.perf"]
    if barrier:
        barrier.wait(timeout=5)
    start = time.monotonic_ns()
    try:
        result = sp.run(cmd, check=False, env=env, capture_output=True, timeout=20)
        status = result.returncode
    except (sp.TimeoutExpired, OSError) as exc:
        status = type(exc).__name__
    return {
        "index": index,
        "name": name,
        "start": start,
        "ns": time.monotonic_ns() - start,
        "status": status,
    }


def sample(env, mode, names):
    if mode != "burst":
        for i, name in enumerate(names):
            yield dispatch(env, i, name)
        return
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i in range(0, len(names), 4):
            barrier = Barrier(4)
            jobs = [pool.submit(dispatch, env, j, names[j], barrier) for j in range(i, i + 4)]
            for job in jobs:
                yield job.result()


def resources(pid):
    proc = Path("/proc") / str(pid)
    mem = {
        line.split(":")[0]: int(line.split()[1])
        for line in (proc / "smaps_rollup").read_text().splitlines()
        if line.startswith(("Rss:", "Pss:"))
    }
    return {
        "ns": time.monotonic_ns(),
        "kib": mem,
        "threads": {
            p.parent.name: list(map(int, p.read_text().split())) for p in proc.glob("task/*/schedstat")
        },
    }


def measure(output, env, mode):
    def write(**record):
        print(json.dumps(record), file=output, flush=True)

    before = snapshot()
    write(before=before)
    if mode == "first":
        if before["daemon"] or any(before["pipes"]):
            raise RuntimeError("first use needs inactive daemon and absent pipes")
        for i, name in enumerate(CANDIDATES):
            row = dispatch(env, i, name)
            write(first=row)
            print(row)
        after = snapshot()
        write(after=after)
        validate(before, after, cold=True)
        return
    validate(before, before)
    if mode == "idle":
        write(resources=resources(before["daemon"]))
        time.sleep(60)
        write(resources=resources(before["daemon"]))
    else:
        for kind, run, names in batches():
            current = session()
            if current != {k: before[k] for k in current}:
                raise RuntimeError("session changed")
            rows = []
            for row in sample(env, kind, names):
                write(kind=kind, run=run, **row)
                rows.append(row)
            after = snapshot()
            write(after=after)
            validate(before, after)
            print(kind, run, json.dumps(report(names, rows)), flush=True)
        return
    after = snapshot()
    write(after=after)
    validate(before, after)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["first", "idle", "compare"])
    args = parser.parse_args()
    with (
        tempfile.TemporaryDirectory() as home,
        tempfile.NamedTemporaryFile(
            mode="w", dir=ROOT, prefix=args.mode + "-", suffix=".jsonl", delete=False
        ) as output,
    ):
        print(output.name, flush=True)
        profile = Path(home) / "holonight/shortcuts.toml"
        profile.parent.mkdir()
        profile.write_text(m13d.PROFILE)
        measure(
            output,
            dict(os.environ, XDG_CONFIG_HOME=home, PATH="/usr/bin:/bin"),
            args.mode,
        )
