#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Check declared software submodules' standalone analysis helpers for drift."""
from pathlib import Path
import subprocess
import sys

from install_catalog import ASSET_ONLY_SUBMODULES, WM

root = Path(__file__).resolve().parents[1]
paths = subprocess.check_output(['git', 'config', '--file', str(root / '.gitmodules'),
                                 '--get-regexp', r'^submodule\..*\.path$'], text=True)
helpers = {name: (root / 'scripts' / name).read_bytes()
           for name in ('quality.py', 'test-quality.py')}
drift = False
for line in paths.splitlines():
    component = line.split(maxsplit=1)[1]
    if component in (*ASSET_ONLY_SUBMODULES, WM):
        continue
    for name, expected in helpers.items():
        relative = Path(component) / 'scripts' / name
        target = root / relative
        if not target.is_file() or target.read_bytes() != expected:
            print(f'Quality helper drift: {relative}', file=sys.stderr)
            drift = True
if drift:
    sys.exit(1)
print('Quality helper copies match all declared software submodules')
