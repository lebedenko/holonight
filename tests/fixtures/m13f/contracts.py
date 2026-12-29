# SPDX-License-Identifier: GPL-3.0-or-later
"""Guest-only lifecycle and desktop contract checks."""

import json
import os
import subprocess as sp
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from verify import gaps


def prepare(desktop):
    Path("work dir").mkdir()
    Path("events").touch()
    Path(".config/xdg-terminals.list").write_text("term.desktop\n")
    desktop(
        "term", "/opt/term", "Categories=System;TerminalEmulator;\nX-TerminalArgExec=-e"
    )
    for name in ["normal", "wrapped"]:
        desktop(
            name,
            f'/opt/probe {name} %c %k %i %% %F "two words"',
            f"Path=/home/test/work dir\nIcon=test-icon\nTerminal={str(name == 'wrapped').lower()}",
        )
        p = Path(".local/share/applications") / (name + ".desktop")
        p.write_text(p.read_text().replace("Name=" + name, "Name=Test App"))
    desktop("Slow", "/opt/fixture Slow 3500")
    desktop("Bad", "/opt/missing")


def run(g):
    call, record, ctl, configure, until, state, close, output, targets = [
        g[k]
        for k in (
            "call",
            "record",
            "ctl",
            "configure",
            "until",
            "state",
            "close",
            "output",
            "targets",
        )
    ]

    def request():
        return output(
            "busctl",
            "--user",
            "call",
            "org.holonight.Shell",
            "/org/holonight/Shell/Experiment",
            "org.holonight.Shell.Experiment",
            "Activate",
            "sss",
            "app.c0",
            "",
            "",
        )

    def check(case, r, expected):
        record(case=case, response=r)
        assert r["result"] == expected

    def restart():
        old = ctl("show", "trial", "-p", "MainPID", "--value")
        ctl("stop", "trial")
        g["catalog"].write_text("")
        g["start"]()
        new = ctl("show", "trial", "-p", "MainPID", "--value")
        assert old != new
        until(lambda: "ready" in state(), 10)
        record(case="restart", old=old, new=new)

    check("collision", call("D", 6), "Ambiguous")
    check("missing", call("C", 9), "Failed")
    configure(enabled=False)
    assert call("C")["status"] == 1 and request() == 's "Failed"'
    g["profile"].write_text("version=1\nenabled=true\napproved=[]\nactions=[]\n")
    assert call("D")["status"] == 1 and request() == 's "Failed"'
    configure()
    check(
        "oversize",
        call("D", env=dict(os.environ, XDG_ACTIVATION_TOKEN="x" * 513)),
        "Failed",
    )
    # Two clients advertise exactly the same application ID. Confirm which
    # one regained focus by its independent fixture event, never by title.
    first = sp.Popen(["/opt/fixture", "Trial0"])
    until(lambda: "Trial0:10" in state())
    recent = sp.Popen(["/opt/fixture", "Trial0"])
    until(lambda: "Trial0:10" in state() and "Trial0:00" in state())
    other = sp.Popen(["/opt/fixture", "Other"])
    until(lambda: "Other:10" in state())
    offset = g["events"].stat().st_size
    check("multiple", call("C"), "FocusAccepted")
    until(lambda: "Trial0:10" in state())
    transitions = until(
        lambda: [e for e in g["lines"](g["events"], offset) if e[-1] == "active"]
    )
    record(case="recent", expected=recent.pid, transitions=transitions)
    assert [e[2] for e in transitions] == [str(recent.pid)]
    for child in [first, recent, other]:
        child.terminate()
        child.wait(timeout=3)
    until(lambda: not any(w.startswith(("Trial0:", "Other:")) for w in state()))
    for i, name in [(5, "AlternateFixture"), (8, "Mismatch")]:
        check("launch " + name, call("D", i), "LaunchAccepted")
        until(lambda name=name: name + ":10" in state())
        check("reuse " + name, call("C", i), "AlreadyFocused")
        close([name])
    env = dict(
        os.environ,
        QT_QPA_PLATFORM="xcb",
        DISPLAY=next(
            (
                s[8:]
                for s in ctl("show-environment").splitlines()
                if s.startswith("DISPLAY=")
            ),
            ":0",
        ),
    )
    x = sp.Popen(["/opt/fixture", "XClass"], env=env)
    time.sleep(0.8)
    record(case="XWayland", catalog=state(), code=x.poll())
    assert "XClass:10" in state()
    check("StartupWMClass", call("C", 7), "AlreadyFocused")
    close(["XClass"])
    x.wait(timeout=3)
    for v in "ABCD":
        names = targets.copy()
        names[0] = "TrueFixture"
        configure(names)
        if v == "D":
            restart()
        record(case="true", response=call(v))
        if v in "CD":
            check("pending", call(v), "Pending")
    # No window for true. Expiry only permits a fresh explicit request.
    time.sleep(15.2)
    check("expired", call("D"), "LaunchAccepted")
    names = targets.copy()
    names[2] = "Bad"
    configure(names)
    for backend in "CD":
        barrier = threading.Barrier(4)
        with ThreadPoolExecutor(4) as pool:
            futures = [pool.submit(call, backend, i, barrier) for i in range(4)]
            responses = [f.result() for f in futures]
        record(case="mixed", responses=responses)
        assert [r["result"] for r in responses] == [
            "LaunchAccepted",
            "LaunchAccepted",
            "Failed",
            "LaunchAccepted",
        ]
        mapped = ["Trial0", "Trial1", "Trial3"]
        until(
            lambda mapped=mapped: all(
                any(w.startswith(n + ":") for w in state()) for n in mapped
            )
        )
        close(mapped)
    names[0] = "Bad"
    configure(names)
    check("failure", call("D"), "Failed")
    check("failure released", call("D"), "Failed")
    names[0] = "Slow"
    configure(names)
    check("slow", call("D"), "LaunchAccepted")
    check("coalesced", call("C"), "Pending")
    restart()
    until(lambda: "Slow:10" in state(), 8)
    assert g["events"].read_text().count(" Slow ") >= 2
    assert (
        sum(
            " Slow " in l and l.endswith("started")
            for l in g["events"].read_text().splitlines()
        )
        == 1
    )
    check("survived", call("C"), "AlreadyFocused")
    close(["Slow"])
    configure()
    ctl("stop", "trial")
    check("absent", call("C"), "Unavailable")
    assert call("B", 4)["status"] == 0
    g["start"]()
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
    units = []
    for v in "ABCD":
        if v == "D":
            restart()
            time.sleep(1)
        for case in ["normal", "wrapped"]:
            names[0] = case
            configure(names)
            n = len(Path("events").read_text().splitlines())
            response = call(v, env=env)
            time.sleep(0.6)
            captures = [
                json.loads(l) for l in Path("events").read_text().splitlines()[n:]
            ]
            differences = (
                list(gaps(v, case, captures[0]))
                if len(captures) == 1
                else ["execution count"]
            )
            record(
                case=case, v=v, response=response, captures=captures, gaps=differences
            )
            for event in captures:
                unit = (
                    Path(f"/proc/{event['pid']}/cgroup")
                    .read_text()
                    .strip()
                    .split("/")[-1]
                )
                record(
                    unit=unit,
                    properties=ctl(
                        "show",
                        unit,
                        "-p",
                        "Type,ExitType,Slice,CollectMode,PartOf,After,WorkingDirectory,ControlGroup",
                    ),
                )
                units.append(unit)
    restart()
    survived = ctl("is-active", *units).split()
    ctl("start", "wayland-session-shutdown.target")
    time.sleep(1)
    logout = [
        ctl("show", u, "-p", "ActiveState", "--value")
        for u in units + ["wayland-wm@labwc.service", "graphical-session.target"]
    ]
    record(survived=survived, logout=logout)
    assert survived == ["active"] * 8 and logout == ["inactive"] * 10
