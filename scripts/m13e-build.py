#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Link disposable M13e helpers from one native Release Ninja build."""

import shlex
import subprocess as sp
from pathlib import Path

build = Path("build/m13e/shell")
target = "holonight-shortcut"
sp.run(
    [
        "cmake",
        "-S",
        "holonight-shell",
        "-B",
        build,
        "-G",
        "Ninja",
        "-DCMAKE_BUILD_TYPE=Release",
        "-DBUILD_TESTS=ON",
    ],
    check=True,
)
sp.run(["cmake", "--build", build, "--target", target], check=True)
commands = sp.check_output(["ninja", "-t", "commands", target], cwd=build, text=True).splitlines()
(compile_cmd,) = [
    shlex.split(line)
    for line in commands
    if " -c " in line and line.endswith("/ApplicationLaunchService.cpp")
]
source = Path(compile_cmd[-1])
link = [
    arg
    for arg in shlex.split(commands[-1].split(" && ")[1])
    if not arg.startswith("-Wl,--dependency-file")
]

variants = {
    "daemon": [
        ('args{"app", "-t"', 'args{"-t"'),
        ('helper.start("uwsm"', 'helper.start("uwsm-app"'),
    ],
    "native": [
        (
            "capabilities.uwsm_active ? Backend::Uwsm : Backend::Systemd",
            "Backend::Systemd",
        ),
        (
            'add("Slice", "app.slice");',
            'add("Slice", "app-graphical.slice");\n  add("ExitType", "cgroup");',
        ),
        (
            'if (!command.working_dir.isEmpty()) {\n    add("WorkingDirectory", command.working_dir);\n  }',
            'add("WorkingDirectory", command.working_dir.isEmpty() ? QDir::currentPath() : command.working_dir);',
        ),
    ],
}
for name, edits in variants.items():
    code = source.read_text()
    for old, new in edits:
        if code.count(old) != 1:
            raise ValueError(f"unexpected Shell source for {old}")
        code = code.replace(old, new)
    cpp = name + ".cpp"
    (build / cpp).write_text(code)
    obj = name + ".o"
    sp.run(
        compile_cmd[: compile_cmd.index("-MD")] + ["-I", source.parent, "-c", cpp, "-o", obj],
        cwd=build,
        check=True,
    )
    # Resolve the service from the experimental object before the static archive.
    link[link.index("-o") + 1] = name
    sp.run([link[0], obj, *link[1:]], cwd=build, check=True)

# The shortcut CLI has no action argument. Only the guest fixture uses this
# second entry point to submit the same desktop file with an explicit action.
(main,) = [
    shlex.split(line) for line in commands if " -c " in line and line.endswith("/apps/shortcut/main.cpp")
]
entry = Path(main[-1])
call = "service.launchDesktop(entry, {}, &app, done);"
if call not in entry.read_text():
    raise ValueError("shortcut desktop submission changed")
(build / "action.cpp").write_text(
    entry.read_text().replace(call, 'service.launchDesktop(entry, "Inspect", &app, done);')
)
sp.run(
    main[: main.index("-MD")] + ["-I", entry.parent, "-c", "action.cpp", "-o", "action.o"],
    cwd=build,
    check=True,
)
action_link = [arg for arg in link if not arg.endswith("shortcut/main.cpp.o")]
for name in ["holonight-shortcut", *variants]:
    action_link[action_link.index("-o") + 1] = name + "-action"
    extra = [name + ".o"] if name in variants else []
    sp.run([link[0], "action.o", *extra, *action_link[1:]], cwd=build, check=True)
