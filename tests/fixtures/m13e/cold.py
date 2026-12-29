# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import subprocess as sp
import time
from pathlib import Path

if not any(
    x.startswith("m13e.guest=") for x in Path("/proc/cmdline").read_text().split()
) or Path.cwd() != Path("/home/test"):
    raise SystemExit("Requires the disposable M13e guest")
profile = Path(".config/holonight/shortcuts.toml")
profile.parent.mkdir(exist_ok=True)
profile.write_text(
    'version=1\nenabled=true\napproved=[]\nactions=[{id="custom.perf",name="Test",keys=["Super+a"],argv=["/usr/bin/true"]}]\n'
)
assert sp.call(["systemctl", "--user", "is-active", "wayland-wm-app-daemon.service"]) == 3
assert not list(Path(os.environ["XDG_RUNTIME_DIR"]).glob("uwsm-app-daemon-*"))
for name in (
    ("daemon", "native") if "daemonfirst" in Path("/proc/cmdline").read_text() else ("native", "daemon")
):
    t = time.monotonic_ns()
    status = sp.call(["/opt/" + name, "dispatch", "custom.perf"], timeout=20)
    print("COLD", json.dumps({"name": name, "ns": time.monotonic_ns() - t, "status": status}))
