#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Headless Wayland mapping, capture and directory probes on a private Sway socket."""

import json
import os
import subprocess as sp
import tempfile
import time
from pathlib import Path

from m13d import PROFILE, ROOT, inventory


def wait_for(check, timeout=10):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if result := check():
            return result
        time.sleep(0.005)
    raise TimeoutError(check)


def mapped(node, pid):
    return node.get("pid") == pid or any(
        mapped(child, pid) for child in node["nodes"] + node["floating_nodes"]
    )


def startup(command, env):
    start = time.monotonic_ns()
    with sp.Popen(command, env=env) as app:

        def ready():
            if app.poll() is not None:
                raise RuntimeError(f"{command[0]} exited before mapping")
            return mapped(json.loads(sp.check_output(["swaymsg", "-rt", "get_tree"], env=env)), app.pid)

        try:
            wait_for(ready)
            elapsed = (time.monotonic_ns() - start) / 1e6
            proc = Path("/proc") / str(app.pid)
            stat = (proc / "stat").read_text().rsplit(")", 1)[1].split()
            return {
                "map_ms": elapsed,
                "cpu_ticks": int(stat[11]) + int(stat[12]),
                "rss_kib": int((proc / "statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE") // 1024,
            }
        finally:
            if app.poll() is None:
                app.terminate()


def run(root, env, output):
    small, large = root / "small", root / "large"
    for directory, size in [(small, 20), (large, 12000)]:
        directory.mkdir()
        for i in range(size):
            (directory / f"{i}.txt").touch()
    image = root / "image.png"
    sp.run(["magick", "-size", "3840x2160", "gradient:blue-yellow", image], check=True, env=env)
    profile = Path(env["XDG_CONFIG_HOME"]) / "holonight/shortcuts.toml"
    profile.parent.mkdir(exist_ok=True)
    programs = {
        "unmanaged": ["holonight-settings"],
        "managed": ["holonight-settings"],
        "small": ["hn-files", small],
        "large": ["hn-files", large],
        "viewer": ["hn-viewer", image],
        "launcher": ["holonight-screenshot"],
    }
    for cycle in range(7):
        for label in list(programs) if cycle % 2 == 0 else reversed(programs):
            profile.write_text(PROFILE if label == "managed" else PROFILE.replace("true\n", "false\n"))
            cache = root / ("cache-" + label)
            cache.mkdir(exist_ok=True)
            sample = startup(programs[label], dict(env, XDG_CACHE_HOME=str(cache)))
            print(json.dumps({"cycle": cycle, "workload": label, **sample}), file=output, flush=True)
        path = root / f"capture-{cycle}.png"
        start = time.monotonic_ns()
        sp.run(
            ["holonight-screenshot", "--target", "screen", "--output", path], check=True, env=env, timeout=15
        )
        elapsed = (time.monotonic_ns() - start) / 1e6
        size = sp.check_output(["magick", "identify", "-format", "%wx%h", path], text=True, env=env)
        if size != "1920x1080":
            raise ValueError(size)
        print(
            json.dumps({"cycle": cycle, "workload": "screen", "export_ms": elapsed}), file=output, flush=True
        )
    sp.run(
        [
            ROOT / "files/tests/files-smoke",
            "--gtest_filter=DirectoryPerformance.*",
            "--gtest_output=json:" + output.name + ".directory.json",
        ],
        check=True,
        env=dict(env, FILES_BROWSE_BENCHMARK="1"),
        timeout=180,
    )


def main():
    if (
        not Path.home().name.startswith("uqc102-tests-")
        or Path(os.environ["XDG_RUNTIME_DIR"]).parent != Path.home()
    ):
        raise RuntimeError("use the Shell isolated test runner")
    ROOT.mkdir(parents=True, exist_ok=True)
    with (
        tempfile.TemporaryDirectory() as home,
        tempfile.NamedTemporaryFile(
            mode="w", dir=ROOT, prefix="wayland-", suffix=".jsonl", delete=False
        ) as output,
    ):
        print(output.name, flush=True)
        root = Path(home)
        env = {
            "HOME": home,
            "XDG_RUNTIME_DIR": home,
            "PATH": "/usr/bin:/bin",
            "LANG": "C.UTF-8",
            "DBUS_SESSION_BUS_ADDRESS": os.environ["DBUS_SESSION_BUS_ADDRESS"],
            "DBUS_SYSTEM_BUS_ADDRESS": "unix:path=" + home + "/none",
            "PULSE_SERVER": "unix:" + home + "/none",
            "XDG_CURRENT_DESKTOP": "sway",
            "QT_QPA_PLATFORM": "wayland",
            "QT_QUICK_BACKEND": "software",
            "WLR_BACKENDS": "headless",
            "WLR_RENDERER": "pixman",
            "WLR_LIBINPUT_NO_DEVICES": "1",
        }
        for key in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME"):
            env[key] = str(root / key)
            Path(env[key]).mkdir()
        config = root / "config"
        config.write_text("swaybg_command -\noutput * mode 1920x1080\ndefault_border none\n")
        with sp.Popen(["sway", "-c", config], env=env) as wm:
            try:
                env["SWAYSOCK"] = str(wait_for(lambda: next(root.glob("sway-ipc*.sock"), None)))
                env["WAYLAND_DISPLAY"] = wait_for(
                    lambda: next((p.name for p in root.glob("wayland-*") if p.is_socket()), None)
                )
                meta = inventory(
                    [
                        "/usr/bin/" + x
                        for x in (
                            "sway",
                            "hn-files",
                            "hn-viewer",
                            "holonight-settings",
                            "holonight-screenshot",
                            "grim",
                        )
                    ]
                    + [ROOT / "files/tests/files-smoke"]
                )
                meta.update(
                    clock_ticks_per_second=os.sysconf("SC_CLK_TCK"),
                    environment={k: env.get(k) for k in meta["environment"]},
                    display=json.loads(sp.check_output(["swaymsg", "-rt", "get_outputs"], env=env)),
                    backend="private Sway, pixman, Qt Quick software",
                )
                print(json.dumps(meta), file=output, flush=True)
                run(root, env, output)
            finally:
                wm.terminate()


if __name__ == "__main__":
    main()
