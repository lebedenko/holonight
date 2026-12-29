#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run a staged Shell in a disposable HoloNight Desktop. Use run-isolated-test.py."""

import argparse
import json
import os
import subprocess as sp
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from m13d import PROFILE, ROOT


@contextmanager
def running(command, env, log, stdout=None):
    with sp.Popen(command, env=env, stdout=stdout or log, stderr=log) as child:
        try:
            yield child
        finally:
            child.terminate()
            try:
                child.wait(timeout=5)
            except sp.TimeoutExpired:
                child.kill()
                raise


def wait_for_display(runtime, wm):
    for _ in range(100):
        sockets = [p for p in runtime.glob("wayland-*") if p.is_socket()]
        if len(sockets) == 1 and wm.poll() is None:
            return sockets[0].name
        time.sleep(0.05)
    raise RuntimeError("private compositor did not start")


def diagnose(command, session, directory, log, state, profile, shell, pid):
    watch = [
        "inotifywait",
        "-m",
        "--timefmt",
        "%s",
        "--format",
        "%T %e",
        "-e",
        "open,access,delete_self,move_self",
        profile,
    ]
    with (
        (directory / f"{state}-profile.log").open("w") as access,
        running(watch, session, log, access) as monitor,
    ):
        sp.run([*command, "--settle", "5", "--duration", "20"], env=session, check=True)
        if monitor.poll() is not None:
            raise RuntimeError("profile watch stopped early")

    def request(option):
        start = time.monotonic_ns()
        sp.run([shell, option], env=session, check=True, timeout=5, stdout=log, stderr=log)
        print(state, option, "CLI ms", (time.monotonic_ns() - start) / 1e6, flush=True)
        time.sleep(0.6)

    status = Path("/proc") / str(pid) / "status"
    for cycle in range(11):
        if cycle:
            request("--toggle-launcher")
            request("--toggle-launcher")
        rss = next(line for line in status.read_text().splitlines() if line.startswith("VmRSS:"))
        print(state, cycle, rss, flush=True)
    request("--open-sidebar")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path)
    parser.add_argument("state", choices=["managed", "unmanaged", "restored"])
    parser.add_argument("--diagnostic", action="store_true")
    args = parser.parse_args()
    home = Path.home()
    runtime = Path(os.environ["XDG_RUNTIME_DIR"])
    if not home.name.startswith("uqc102-tests-") or runtime.parent != home or "WAYLAND_DISPLAY" in os.environ:
        parser.error("requires the Shell isolated test runner")
    prefix = args.prefix.resolve()
    directory = Path(tempfile.mkdtemp(dir=ROOT, prefix="shell-"))
    print(directory, flush=True)
    config = home / "labwc"
    config.mkdir()
    (config / "rc.xml").write_bytes((prefix / "share/holonight/session/labwc/rc.xml").read_bytes())
    effective = runtime / "holonight-session-test/rc.xml"
    effective.parent.mkdir(mode=0o700)
    profile = Path(os.environ["XDG_CONFIG_HOME"]) / "holonight/shortcuts.toml"
    profile.parent.mkdir()
    appearance = profile.with_name("appearance.toml")
    appearance.write_text("version = 2\n[theme]\nscheme = 'holonight-dark'\n")
    env = dict(
        os.environ,
        PATH=f"{prefix}/bin:/usr/bin",
        XDG_DATA_DIRS=f"{prefix}/share:/usr/share",
        XDG_CURRENT_DESKTOP="HoloNight-Labwc:HoloNight:labwc",
        HOLONIGHT_LABWC_CONFIG_DIR=str(config),
        HOLONIGHT_LABWC_EFFECTIVE_CONFIG=str(effective),
        HOLONIGHT_APPEARANCE_FILE=str(appearance),
        LABWC_UPDATE_ACTIVATION_ENV="0",
        WLR_BACKENDS="headless",
        WLR_RENDERER="pixman",
        WLR_HEADLESS_OUTPUTS="1",
        QT_QPA_PLATFORM="wayland",
    )
    if args.diagnostic:
        env.update(HOLONIGHT_SHELL_PROFILE_SECONDS="50", HOLONIGHT_LOG_LEVEL="info")
    shell = prefix / "bin/holonight-shell"
    compositor = ["build/wm/labwc", "-C", config, "-c", effective]
    with (directory / "session.log").open("w") as log:
        state = args.state
        fixture = PROFILE.replace("Super+a", "Super+Ctrl+F12")
        profile.write_text(fixture.replace("true\n", "false\n") if state == "unmanaged" else fixture)
        rendered = sp.run(
            ["holonight-appearance-adapter", "labwc-render", "--appearance", appearance],
            env=env,
            check=True,
            stdout=sp.PIPE,
            stderr=log,
            text=True,
        )
        print(rendered.stdout, file=log, flush=True)
        if json.loads(rendered.stdout)["degraded"]:
            raise RuntimeError("invalid shortcut fixture")
        if ("custom.perf" in effective.read_text()) != (state != "unmanaged"):
            raise RuntimeError("unexpected shortcut projection")
        with running(compositor, env, log) as wm:
            session = dict(env, WAYLAND_DISPLAY=wait_for_display(runtime, wm), LABWC_PID=str(wm.pid))
            with running([shell, "--no-log-file"], session, log) as process:
                command = [
                    sys.executable,
                    "scripts/m13d.py",
                    "idle",
                    state,
                    str(process.pid),
                    str(wm.pid),
                ]
                if args.diagnostic:
                    diagnose(command, session, directory, log, state, profile, shell, process.pid)
                else:
                    sp.run(command, env=session, check=True)


if __name__ == "__main__":
    main()
