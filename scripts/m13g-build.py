#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Layer M13g on the pinned M13f export and isolated guest harness."""

import shutil
import subprocess
import sys
from pathlib import Path

root = Path("build/m13g")
fixtures = Path("tests/fixtures/m13g")
pins = {
    "holonight-shell": "4170c15544123afa217e5b1dc246784ff0096b6c",
    "holonight-system-services": "e0c1d6e7dc6137752e1b219eb4df6d30b8ab41d3",
}
guest = root / "guest"
guest.mkdir(parents=True, exist_ok=True)
shutil.copytree("tests/fixtures/m13f", guest, dirs_exist_ok=True)
for name in ("guest.py", "contracts.py"):
    subprocess.run(
        ["patch", "--fuzz=0", guest / name, fixtures / (name + ".patch")], check=True
    )
shutil.copy(fixtures / "qualification.py", guest)
vm = Path("scripts/m13f-vm.sh").read_text().replace("d=build/m13f", "d=build/m13g")
vm = vm.replace("f=tests/fixtures/m13f", "f=build/m13g/guest").replace(
    '"$f/contracts.py"', '"$f/contracts.py" "$f/qualification.py"'
)
vm = vm.replace(
    'extra=""',
    """for tool in alternate preferred lab-sensible-terminal; do
  install -m755 tests/fixtures/m13g/wrapper "$vm/opt/$tool"
done
sed -i '/"pid": os.getpid()/a\\                "path": os.getenv("PATH"), "locale": os.getenv("LANG"),' "$vm/opt/probe"
extra=""\n""",
)
(root / "vm.sh").write_text(vm)

# Insert after M13f recreates each file from git, before Ninja consumes it.
builder = Path("scripts/m13f-build.py").read_text().replace("build/m13f", "build/m13g")
for anchor, files in [
    (
        'variant = "diagnostic"',
        [
            "libs/holonight-services/src/ApplicationLaunchService.cpp",
            "apps/shortcut/main.cpp",
        ],
    ),
    (
        '    build("test_holonight_compositor", "test_holonight_services")',
        ["tests/test_application_launch_integration.cpp"],
    ),
]:
    assert builder.count(anchor) == 1
    indent = " " * (len(anchor) - len(anchor.lstrip()))
    commands = [
        f'{indent}run("patch", "--fuzz=0", src / "{file}", "tests/fixtures/m13g/{Path(file).name}.patch")'
        for file in files
    ]
    builder = builder.replace(anchor, "\n".join([*commands, anchor]))
if "--guest-only" not in sys.argv:
    # Keep the experiment reproducible after future gitlink changes.
    lookup = 'read("git", "rev-parse", "HEAD:" + repo).strip()'
    assert builder.count(lookup) == 1
    builder = builder.replace(lookup, f"{pins!r}[repo]")
    # First configure and export must precede copying into the source tree.
    builder = builder.replace(
        'variant = "diagnostic"',
        'write(services / "NativeDesktop.h", Path("tests/fixtures/m13g/NativeDesktop.h").read_text())\nvariant = "diagnostic"',
    )
    (root / "builder.py").write_text(builder)
    subprocess.run([sys.executable, root / "builder.py", *sys.argv[1:]], check=True)
