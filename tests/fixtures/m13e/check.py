# SPDX-License-Identifier: GPL-3.0-or-later
import fcntl
import json
import os
import subprocess as sp
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Never exercise shutdown or fault injection on a developer session.
if (
    "m13e.guest=full" not in Path("/proc/cmdline").read_text().split()
    or Path.cwd() != Path("/home/test")
    or Path.home() != Path.cwd()
    or os.environ["DBUS_SESSION_BUS_ADDRESS"] != "unix:path=/run/user/1000/bus"
    or sp.check_output(["systemd-detect-virt", "--vm"], text=True).strip() != "kvm"
):
    raise SystemExit("Requires the disposable M13e guest")


def ctl(*args):
    return sp.check_output(["systemctl", "--user", *args], text=True).strip()


def record(**kw):
    print("CHECK", json.dumps(kw))


def unit(pid):
    return Path(f"/proc/{pid}/cgroup").read_text().strip().split("/")[-1]


def shell():
    pid = int(ctl("show", "trial.service", "-p", "MainPID", "--value"))
    assert pid and Path(f"/proc/{pid}/exe").resolve().name == "holonight-shell"
    return pid


app = Path(".local/share/applications")
app.mkdir(exist_ok=True, parents=True)
Path("work dir").mkdir()
(app / "term.desktop").write_text(
    "[Desktop Entry]\nType=Application\nName=Test terminal\nExec=/opt/term\nCategories=System;TerminalEmulator;\nX-TerminalArgExec=-e\n"
)
Path(".config/xdg-terminals.list").write_text("term.desktop\n")


def entry(name, terminal=False):
    (app / (name + ".desktop")).write_text(f"""[Desktop Entry]
Type=Application
Name=Test App
Exec=/opt/probe {name} %c %k %i %% %F "two words"
Path=/home/test/work dir
Icon=test-icon
Terminal={str(terminal).lower()}
Actions=Inspect;

[Desktop Action Inspect]
Name=Inspect App
Exec=/opt/probe action %c %k %i %%
""")


entry("normal")
entry("wrapped", True)
ctl("set-environment", "M13E_APP=manager")
sp.run(
    [
        "systemd-run",
        "--user",
        "--unit=trial",
        "--property=Type=exec",
        "--setenv=QT_QUICK_BACKEND=software",
        "/usr/bin/holonight-shell",
    ],
    check=True,
)
time.sleep(2)
env = dict(
    os.environ,
    TERMINAL="/opt/term",
    M13E_APP="caller",
    XDG_ACTIVATION_TOKEN="fixture",
    DESKTOP_STARTUP_ID="start",
    NOTIFY_SOCKET="/tmp/fixture",
    LISTEN_FDS="42",
    INVOCATION_ID="fake",
    SYSTEMD_EXEC_PID="123",
)
args = ["two words", "雪", "", "$HOME", "$USER", "a;b", "$(true)", "*", "%c", "end"]


def profile(argv=None, desktop=None):
    rows = []
    for i, cmd in enumerate(argv or [None]):
        field = (
            'name="Test",argv=' + json.dumps(cmd, ensure_ascii=False)
            if cmd
            else f'desktop="{desktop}.desktop"'
        )
        rows.append(
            '{id="'
            + ("custom" if cmd else "app")
            + f'.p{i}",keys=["Super+{chr(97 + i)}"],'
            + field
            + "}"
        )
    Path(".config/holonight/shortcuts.toml").write_text(
        "version=1\nenabled=true\napproved=[]\nactions=[" + ",".join(rows) + "]\n"
    )


def run(name, key="custom.p0", e=env):
    start = time.monotonic_ns()
    result = sp.run(
        ["/opt/" + name, "dispatch", key],
        check=False,
        env=e,
        timeout=22,
        capture_output=True,
        text=True,
    )
    return [result.returncode, time.monotonic_ns() - start]


def captures():
    time.sleep(0.5)
    return [json.loads(line) for line in Path("events").read_text().splitlines()]


Path("events").touch()
units = []
for name in ["holonight-shortcut", "daemon", "native"]:
    for case in [
        "custom",
        "normal",
        "action",
        "wrapped",
        "missing",
        "unavailable",
        "rejected",
        "concurrent",
    ]:
        n = len(captures())
        if case in ["normal", "action", "wrapped"]:
            profile(desktop="normal" if case == "action" else case)
            status = run(name + ("-action" if case == "action" else ""), "app.p0")
        elif case == "concurrent":
            profile([["/opt/probe", name + str(i)] if i != 2 else ["/missing"] for i in range(4)])
            with ThreadPoolExecutor(4) as pool:
                status = list(pool.map(lambda i, name=name: run(name, f"custom.p{i}"), range(4)))
        else:
            profile(
                [
                    {"missing": ["/missing"], "rejected": ["/opt/bad"]}.get(
                        case, ["/opt/probe", name, *args]
                    )
                ]
            )
            status = run(
                name,
                e=dict(env, DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent")
                if case == "unavailable"
                else env,
            )
        events = captures()[n:]
        record(name=name, case=case, status=status, events=events)
        if case == "custom" and events:
            target = unit(events[0]["pid"])
            units.append(target)
            record(
                unit=target,
                props=ctl(
                    "show",
                    target,
                    "-p",
                    "Type,ExitType,Slice,CollectMode,PartOf,After,WorkingDirectory,ControlGroup",
                ).splitlines(),
            )
try:
    old = shell()
    ctl("restart", "trial.service")
    time.sleep(2)
    record(old=old, new=shell(), survived=ctl("is-active", *units))
except (AssertionError, sp.CalledProcessError, OSError) as e:
    record(shell_error=str(e))
d = "wayland-wm-app-daemon.service"
profile([["/opt/probe", "interrupted"]])
n = len(captures())
with (
    (Path(os.environ["XDG_RUNTIME_DIR"]) / "uwsm-app.lock").open("a") as lock,
    ThreadPoolExecutor(2) as pool,
):
    fcntl.flock(lock, fcntl.LOCK_EX)
    wait = pool.submit(run, "daemon")
    direct = pool.submit(run, "native")
    time.sleep(1)
    record(blocked=not wait.done(), native_finished=direct.done())
    fcntl.flock(lock, fcntl.LOCK_UN)
    record(unlocked=wait.result(), direct=direct.result(), events=captures()[n:])
n = len(captures())
ctl("kill", "--signal=STOP", d)
with ThreadPoolExecutor(1) as pool:
    f = pool.submit(run, "daemon")
    time.sleep(0.5)
    ctl("kill", "--signal=KILL", d)
    record(interrupted=f.result(), events=captures()[n:])
n = len(captures())
ctl("stop", d)
ctl("mask", "--runtime", d)
record(masked=run("daemon"), events=captures()[n:])
ctl("unmask", "--runtime", d)
n = len(captures())
record(recovery=run("daemon"), events=captures()[n:])
ctl("start", "wayland-session-shutdown.target")
time.sleep(1)
record(
    logout=[
        ctl("show", u, "-p", "ActiveState", "--value")
        for u in [*units, "wayland-wm@labwc.service", "graphical-session.target"]
    ]
)
