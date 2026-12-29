#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Recompile two translation units from the pinned Ninja build for diagnostics only."""

import shlex
import subprocess as sp
from pathlib import Path

build = Path("build/m13d/shell")
commands = sp.check_output(
    ["ninja", "-t", "commands", "holonight-shortcut"], cwd=build, text=True
).splitlines()
header = """
#include <cstdio>
#include <time.h>
static void mark(const char *phase) {
  timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  fprintf(stderr, "%s %lld\\n", phase, 1000000000LL*t.tv_sec+t.tv_nsec);
}
"""
markers = {
    "main.cpp": [
        ("QCoreApplication app(argc, argv);", "main"),
        ("const auto args = QCoreApplication::arguments();", "qt_ready"),
        ("const auto profile = HoloNight::Config::readShortcuts();", "read"),
        ("if (!profile) return failure", "validated"),
        ("service.launch(std::move(request)", "launch"),
    ],
    "ApplicationLaunchService.cpp": [
        ("auto bus = QDBusConnection::sessionBus();", "bus"),
        ("QDBusInterface manager(", "manager"),
        ("const auto units = manager.call", "discover"),
        ("const auto backend = backendFor", "discovered"),
        ('helper.start("uwsm"', "uwsm"),
        ("const QString error = QString::fromLocal8Bit(helper", "uwsm_exit"),
        ("return executeSystemd(command", "systemd"),
        ("(*callback)(request_id, result);", "ack"),
    ],
}
for name, edits in markers.items():
    suffix = "apps/shortcut/main.cpp" if name == "main.cpp" else "/" + name
    (command,) = [shlex.split(line) for line in commands if " -c " in line and line.endswith(suffix)]
    source = Path(command[-1])
    text = source.read_text()
    for match, phase in edits:
        if match not in text:
            raise ValueError(match)
        text = text.replace(match, f'mark("{phase}"); {match}', 2 if phase == "ack" else 1)
    probe = "probe-" + name
    (build / probe).write_text(header + text)
    sp.run(
        command[: command.index("-MD")] + ["-I", source.parent, "-c", probe, "-o", probe + ".o"],
        check=True,
        cwd=build,
    )

link = shlex.split(commands[-1].split(" && ")[1])
link = [
    x for x in link if not x.startswith("-Wl,--dependency-file") and not x.endswith("shortcut/main.cpp.o")
]
link[link.index("-o") + 1] = "dispatch-probe"
sp.run(link[:1] + ["probe-" + name + ".o" for name in markers] + link[1:], cwd=build, check=True)
