#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Local M13d measurements. Run from the umbrella root."""

import argparse
import csv
import hashlib
import json
import math
import os
import random
import re
import subprocess as sp
import tempfile
import time
from pathlib import Path
from statistics import median

ROOT = Path("build/m13d")
TRUE = "/usr/bin/true"
PROFILE = (
    "version=1\nenabled=true\napproved=[]\n"
    'actions=[{id="custom.perf",name="Test",keys=["Super+a"],argv=["/usr/bin/true"]}]\n'
)


def p95(values):
    return sorted(values)[math.ceil(0.95 * len(values)) - 1]


def compare(pairs):
    """Positive is faster. Resample matched observations together."""
    if len(pairs) < 6 or any(not (0 < x < math.inf and 0 < y < math.inf) for x, y in pairs):
        raise ValueError("need six or more positive, finite pairs")
    differences = [100 * (1 - y / x) for x, y in pairs]
    rng = random.Random(13)
    samples = sorted(median(rng.choices(differences, k=len(pairs))) for _ in range(5000))
    return {"gain_pct": median(differences), "ci95": [samples[124], samples[4874]]}


def read(command):
    return sp.check_output(command, text=True, timeout=10).strip()


def inventory(programs):
    paths = set(map(Path, programs))
    for program in programs:
        with Path(program).open("rb") as stream:
            elf = stream.read(4) == b"\x7fELF"
        if elf:
            paths.update(Path(p) for p in re.findall(r"=> (/\S+)", read(["ldd", program])))
    qt = Path("/usr/lib/qt6")
    paths.update(
        [
            qt / "plugins/platformthemes/libqholonight.so",
            qt / "plugins/styles/libholonight.so",
            Path("/usr/lib/libholonight_appearance_runtime.so"),
            Path("/usr/lib/libholonight_gtk_icon_cache.so"),
        ]
    )
    paths.update(qt.glob("qml/Holonight/**/libholonight*_qml.so"))
    sensors = [
        *Path("/sys/class/power_supply").glob("*/online"),
        *Path("/sys/class/power_supply").glob("*/status"),
        *Path("/sys/devices/system/cpu/cpufreq").glob("policy*/scaling_governor"),
    ]
    return {
        "load": os.getloadavg(),
        "unix": time.time(),
        "kernel": os.uname().release,
        "qt": read(["qmake6", "-query", "QT_VERSION"]),
        "umbrella": read(["git", "rev-parse", "HEAD"]),
        "components": read(["git", "submodule", "status"]).splitlines(),
        "environment": {
            k: os.getenv(k)
            for k in (
                "XDG_CURRENT_DESKTOP",
                "QT_QPA_PLATFORM",
                "QSG_RHI_BACKEND",
                "QT_QUICK_BACKEND",
                "QT_SCALE_FACTOR",
                "QT_QUICK_CONTROLS_STYLE",
            )
        },
        "power": {str(p): p.read_text().strip() for p in sensors},
        "sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)},
    }


def display():
    if os.getenv("HYPRLAND_INSTANCE_SIGNATURE"):
        return read(["hyprctl", "-j", "monitors"])
    if os.getenv("SWAYSOCK"):
        return read(["swaymsg", "-rt", "get_outputs"])
    return read(["wlr-randr"])


def backend():
    units = read(
        ["systemctl", "--user", "list-units", "--state=active", "--no-legend", "wayland-wm@*.service"]
    )
    return "uwsm" if units else "systemd"


def dispatch(helper, output, diagnostic, candidate, acceptance):
    selected = backend()
    commands = {
        "helper": [helper, "dispatch", "custom.perf"],
        "systemd": [
            "/usr/bin/systemd-run",
            "--user",
            "--quiet",
            "--collect",
            "--slice=app.slice",
            "--property=Type=exec",
            "--",
            TRUE,
        ],
    }
    if selected == "uwsm":
        commands["uwsm"] = ["/usr/bin/uwsm", "app", "-t", "service", "--", TRUE]
    if candidate:
        commands["candidate"] = [candidate.resolve(), "dispatch", "custom.perf"]
    if acceptance:
        commands = {"helper": commands["helper"]}
    meta = inventory([cmd[0] for cmd in commands.values()] + [TRUE])
    meta.update(
        commands={name: str(cmd[0]) for name, cmd in commands.items()},
        selected=selected,
        display=display(),
        diagnostic=diagnostic,
        acceptance=acceptance,
    )
    output.write(json.dumps(meta) + "\n")
    with tempfile.TemporaryDirectory() as home:
        profile = Path(home) / "holonight/shortcuts.toml"
        profile.parent.mkdir()
        profile.write_text(PROFILE)
        env = dict(os.environ, XDG_CONFIG_HOME=home, PATH="/usr/bin:/bin")
        for run, order in enumerate((list(commands), list(reversed(commands))), 1):
            if backend() != selected:
                raise RuntimeError("session changed")
            if candidate:
                order = [name for name in order if name in ("helper", "candidate")]
            series = {name: [] for name in order}
            for i in range(1 if diagnostic else 30):
                for name in order:
                    start = time.monotonic_ns()
                    result = sp.run(
                        commands[name], check=False, env=env, timeout=20, capture_output=True, text=True
                    )
                    elapsed = (time.monotonic_ns() - start) / 1e6
                    phases = {}
                    if diagnostic and name == "helper":
                        phases = {
                            key: int(t) - start
                            for key, t in re.findall(r"^(\w+) (\d+)$", result.stderr, re.MULTILINE)
                        }
                        if "ack" not in phases or selected not in phases:
                            raise RuntimeError("missing probe markers or unexpected backend")
                    output.write(
                        json.dumps(
                            {
                                "run": run,
                                "index": i,
                                "name": name,
                                "ms": elapsed,
                                "status": result.returncode,
                                "phases_ns": phases,
                            }
                        )
                        + "\n"
                    )
                    result.check_returncode()
                    series[name].append(elapsed)
            if candidate:
                print(compare(list(zip(series["helper"], series["candidate"], strict=True))))
            for name, values in series.items():
                print(run, name, "median/p95 ms", round(median(values), 2), round(p95(values), 2))
            if acceptance:
                if p95(series["helper"]) >= 100:
                    raise SystemExit("PA-15 dispatch p95 must be below 100 ms")
                break
            if diagnostic:
                break


def idle(args, output):
    # Use the existing sampler to retain its PID identity checks, thread and DRM deltas.
    import runpy

    sampler = runpy.run_path("scripts/profile-shell.py")
    pids = [args.shell, args.compositor]
    meta = inventory([f"/proc/{pid}/exe" for pid in pids])
    meta.update(
        display=display(),
        state=args.state,
        settle=args.settle,
        executables=[os.readlink(f"/proc/{pid}/exe") for pid in pids],
    )
    output.write(json.dumps(meta) + "\n")
    time.sleep(args.settle)
    samples = []

    def save(row):
        if row["type"] == "sample":
            for key in ("shell", "compositor"):
                process = row[key]
                if not process:
                    raise RuntimeError(f"{key} unavailable")
                path = Path("/proc") / str(process["pid"])
                process["rss_kib"] = (
                    int(sampler["read"](path / "statm").split()[1]) * os.sysconf("SC_PAGE_SIZE") // 1024
                )
                for tid, thread in (process["threads"] or {}).items():
                    fields = {
                        k.strip(): v
                        for k, v in sampler["fields"](sampler["read"](path / "task" / tid / "sched")).items()
                    }
                    thread["wakeups"] = sampler["number"](
                        fields.get("se.statistics.nr_wakeups", fields.get("se.nr_wakeups", ""))
                    )
            samples.append(row)
        output.write(json.dumps(row) + "\n")

    if not sampler["capture"](save, lambda: args.shell, args.compositor, args.duration, 10):
        raise RuntimeError("incomplete capture")
    for key in ("shell", "compositor"):
        first, last = samples[0][key], samples[-1][key]
        if any(not sampler["same_process"](first, row[key]) for row in samples):
            raise RuntimeError("process changed")
        ticks = sum(last[k] - first[k] for k in sampler["CPU_FIELDS"])
        duration = samples[-1]["elapsed_seconds"] - samples[0]["elapsed_seconds"]
        print(
            key,
            "core %",
            round(100 * ticks / os.sysconf("SC_CLK_TCK") / duration, 3),
            "RSS delta KiB",
            last["rss_kib"] - first["rss_kib"],
        )


def frame_budgets(intervals, hz):
    # Match the 1 ms jitter allowance in holonight-qt/benchmarks/desktop_report.py.
    if not intervals or not 0 < hz < math.inf or any(not 0 < t < math.inf for t in intervals):
        raise ValueError("expected positive frame intervals in ms and refresh rate in Hz")
    return {
        f"over_{k}_pct": 100 * sum(t > k * 1000 / hz + 1 for t in intervals) / len(intervals) for k in (1, 2)
    }


def read_cycles(path, variant):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    operations = ["broad", "wheel", *(["page"] * 6), "end", "home", "search", "clear"]
    expected = [(cycle, op) for cycle in range(6) for op in operations]
    if [(int(r["cycle"]), r["operation"]) for r in rows] != expected:
        raise ValueError(f"incomplete or out-of-order run: {path}")
    if any(r["created"] or int(r["variant"]) != variant for r in rows):
        raise ValueError(f"diagnostic or incorrect variant: {path}")
    if any(not 0 < float(r[key]) < math.inf for r in rows for key in ("us", "cpu_us")):
        raise ValueError(f"invalid measurement: {path}")
    return rows


def settings_summary(directory):
    for run in (1, 2):
        baseline = {}
        for variant in range(5):
            path = directory / f"{run}-{variant}.csv"
            if "window, QML and plugin evidence passed" not in path.with_suffix(".log").read_text():
                if variant == 0:
                    raise ValueError(f"failed reference fixture: {path}")
                yield {"run": run, "variant": variant, "rejected": "functional check failed"}
                continue
            rows = read_cycles(path, variant)
            for operation in ("broad", "wheel", "page", "end", "home", "search", "clear", "total"):
                for metric in ("us", "cpu_us"):
                    times = []
                    for cycle in range(6):
                        values = [
                            float(r[metric])
                            for r in rows
                            if int(r["cycle"]) == cycle and operation in ("total", r["operation"])
                        ]
                        times.append(sum(values))
                    base = baseline.setdefault((operation, metric), times)
                    yield {
                        "run": run,
                        "variant": variant,
                        "operation": operation,
                        "metric": metric,
                        "median": median(times),
                        "p95": p95(times),
                        **compare(list(zip(base, times, strict=True))),
                    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    launch = commands.add_parser("dispatch", help="launch true via the real user manager")
    launch.add_argument("--helper", type=Path, default=ROOT / "stage/bin/holonight-shortcut")
    mode = launch.add_mutually_exclusive_group()
    mode.add_argument("--diagnostic", action="store_true")
    mode.add_argument("--candidate", type=Path)
    mode.add_argument("--acceptance", action="store_true", help="one independent 30-launch PA-15 batch")
    sample = commands.add_parser("idle")
    sample.add_argument("state", choices=["managed", "unmanaged", "restored", "diagnostic"])
    sample.add_argument("shell", type=int)
    sample.add_argument("compositor", type=int)
    sample.add_argument("--settle", type=float, default=60)
    sample.add_argument("--duration", type=float, default=600)
    info = commands.add_parser("inventory")
    info.add_argument("programs", nargs="+")
    summary = commands.add_parser("settings-report")
    summary.add_argument("directory", type=Path)
    frames = commands.add_parser("frames")
    frames.add_argument("source", choices=["presented", "submitted", "callback"])
    frames.add_argument("hz", type=float)
    frames.add_argument("intervals", type=Path, help="one interval in milliseconds per line")
    args = parser.parse_args()
    if args.command == "idle" and (not 0 < args.duration < math.inf or not 0 <= args.settle < math.inf):
        parser.error("invalid observation duration")
    ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=ROOT, prefix=args.command + "-", suffix=".jsonl", mode="w", buffering=1, delete=False
    ) as output:
        print(output.name, flush=True)
        if args.command == "dispatch":
            dispatch(args.helper.resolve(), output, args.diagnostic, args.candidate, args.acceptance)
        elif args.command == "idle":
            idle(args, output)
        elif args.command == "settings-report":
            for row in settings_summary(args.directory):
                output.write(json.dumps(row) + "\n")
        elif args.command == "frames":
            intervals = list(map(float, args.intervals.read_text().splitlines()))
            output.write(
                json.dumps(
                    {
                        "source": args.source,
                        "hz": args.hz,
                        "ms": intervals,
                        **frame_budgets(intervals, args.hz),
                    }
                )
                + "\n"
            )
        else:
            output.write(json.dumps(inventory(args.programs)) + "\n")


if __name__ == "__main__":
    main()
