#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run paired, host-native SVG grid trials from a JSON configuration."""

import argparse
import json
import os
from pathlib import Path
import re
import statistics
import subprocess
import tempfile


def original_corpus(directory):
    directory.mkdir()
    for index in range(36):
        circles = []
        for step in range(420):
            x = 13 * (step % 29)
            y = 16 * (step // 29)
            color = (index * 0x180005 + step * 1597) & 0xffffff
            circles.append(f"<circle cx='{x}' cy='{y}' r='7' fill='#{color:06x}'/>")
        svg = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 394.5 238.5'>"
        (directory / f"{index:02}.svg").write_text(svg + ''.join(circles) + '</svg>')


def expensive_corpus(directory, count):
    directory.mkdir()
    for index in range(count):
        shapes = []
        for step in range(2400):
            x = (step * 13 + index) % 400
            y = (step * 19 + index) % 240
            color = (step * 1597 + index * 313) & 0xffffff
            shapes.append(f'<path d="M{x} {y} q20 -35 40 0 t40 0 z" fill="#{color:06x}"/>')
        svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 240">'
        (directory / f"{index:02}.svg").write_text(svg + ''.join(shapes) + '</svg>')


def run(variant, corpus, cache, phase, trace=None, diagnostics=None):
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", XDG_CACHE_HOME=str(cache))
    env.update(variant.get("environment", {}))
    if diagnostics is not None:
        env.update(QT_LOGGING_RULES="holonight.svg.grid.phases.debug=true",
                   QT_MESSAGE_PATTERN="%{threadid} %{message}", QT_FORCE_STDERR_LOGGING="1")
    command = [variant["probe"], str(corpus), variant["runtime"], phase, *variant.get("arguments", [])]
    if trace:
        command = ["strace", "-f", "-qq", "-s", "512", "-e", "trace=execve,write", "-o", str(trace), *command]
    result = subprocess.run(command, env=env, capture_output=True, text=True, timeout=90)
    match = re.search(r"END \w+ (\d+) (\d+) 0 (\d+)", result.stderr)
    if result.returncode or not match:
        raise RuntimeError(f"{command}: {result.stderr}")
    if diagnostics is not None:
        measured = result.stderr.split(f"BEGIN {phase}", 1)[1]
        candidate_time = {}
        for thread, name, ns in re.findall(r"^(\d+) ([-\w]+-ns) (\d+)$", measured, re.MULTILINE):
            duration = int(ns) / 1e6
            diagnostics.setdefault(name, []).append(duration)
            if name == "png-decode-ns":
                candidate_time[thread] = candidate_time.get(thread, 0) + duration
            if name == "disk-lookup-inclusive-ns":
                overhead = duration - candidate_time.pop(thread, 0)
                diagnostics.setdefault("disk-lookup-excluding-worker-ns", []).append(overhead)
        if phase == "cold" and not diagnostics:
            raise RuntimeError(f"{command[0]} emitted no SVG phase diagnostics")
    first, full, _ = map(int, match.groups())
    return [first / 1e6, full / 1e6]


def audit(trace, phase):
    source = trace.read_text(errors="replace")
    units = r'execve\("/usr/bin/systemd-run".*?"--unit=(holonight-images-[a-f0-9]+\.scope)"'
    measured = source.split(f'BEGIN {phase}', 1)[1]
    all_units = set(re.findall(units, source))
    groups = Path(f"/sys/fs/cgroup/user.slice/user-{os.getuid()}.slice")
    if not groups.is_dir():
        raise RuntimeError(f"cannot audit worker scopes under {groups}")
    residue = [path.name for path in groups.rglob("holonight-images-*.scope") if path.name in all_units]
    return [len(set(re.findall(units, measured))), len(residue)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("configuration", type=Path)
    parser.add_argument("--diagnostics", action="store_true")
    args = parser.parse_args()
    config = json.loads(args.configuration.read_text())
    variants = config["variants"]
    with tempfile.TemporaryDirectory(prefix="svg-grid-") as temporary:
        scratch = Path(temporary)
        original = scratch / "original"
        if "fixtures" in config:
            original = Path(config["fixtures"]).resolve()
            if len(list(original.glob("*.svg"))) != 36:
                parser.error("expected 36 original SVG fixtures")
        else:
            original_corpus(original)
        expensive = scratch / "expensive"
        expensive_corpus(expensive, 36)
        for name, corpus in (("original", original), ("expensive", expensive)):
            results = {key: {phase: [] for phase in variant["launches"]} for key, variant in variants.items()}
            if args.diagnostics:
                for key, variant in variants.items():
                    cache = scratch / f"{name}-{key}-diagnostics"
                    cache.mkdir()
                    for phase in variant["launches"]:
                        values = {}
                        run(variant, corpus, cache, phase, diagnostics=values)
                        print(json.dumps(dict(corpus=name, variant=key, phase=phase,
                                              phase_median_ms={p: statistics.median(v) for p, v in values.items()},
                                              phase_max_ms={p: max(v) for p, v in values.items()},
                                              phase_counts={p: len(v) for p, v in values.items()})), flush=True)
                continue
            for trial in range(5):
                keys = list(variants)
                order = keys[trial % len(keys):] + keys[:trial % len(keys)]
                for key in order:
                    cache = scratch / f"{name}-{key}-{trial}"
                    cache.mkdir()
                    for phase in results[key]:
                        results[key][phase].append(run(variants[key], corpus, cache, phase))
            for key, phases in results.items():
                cache = scratch / f"{name}-{key}-trace"
                cache.mkdir()
                trace = scratch / "worker.strace"
                for phase, samples in phases.items():
                    run(variants[key], corpus, cache, phase, trace)
                    counts = audit(trace, phase)
                    expected = [variants[key]["launches"][phase], 0]
                    if counts != expected:
                        raise RuntimeError(f"{key} {phase}: expected {expected}, observed {counts}")
                    print(json.dumps(dict(corpus=name, variant=key, phase=phase, samples_ms=samples,
                                          median_ms=list(map(statistics.median, zip(*samples))),
                                          launches=counts[0], remaining_scopes=counts[1])), flush=True)


if __name__ == "__main__":
    main()
