# SPDX-License-Identifier: GPL-3.0-or-later
"""Additional probes for the disposable managed guest only."""

import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from verify import gaps


def associate(name):
    Path(".config/mimeapps.list").write_text(
        "[Default Applications]\n"
        + (f"application/x-terminal-emulator={name}.desktop;\n" if name else "")
    )


def custom(profile, argv):
    profile.write_text(
        'version=1\nenabled=true\napproved=[]\nactions=[{id="custom.p0",keys=["Super+a"],name="Test",argv='
        + json.dumps(argv, ensure_ascii=False)
        + "}]\n"
    )


def approved(historical, captures):
    issues = [gap for gap in historical if gap != "caller override"]
    if len(captures) != 1 or captures[0]["env"][4] != "manager":
        issues.append("manager precedence")
    return issues


def prepare(desktop):
    desktop(
        "action",
        "/usr/bin/false",
        'Actions=Inspect;\nPath=/home/test/work dir\n[Desktop Action Inspect]\nName=Inspect\nExec=/opt/probe action %c %k %i %% %u %d %D %n %N %v %m "" "two words"',
    )
    apps = Path(".local/share/applications")
    (apps / "with spaces").mkdir()
    (apps / "action.desktop").rename(apps / "with spaces/action.desktop")
    desktop("invalid", "/opt/probe %Z")
    desktop("recursive", "/opt/term", "Terminal=true")
    desktop(
        "alternate",
        '/opt/alternate "two words"',
        "X-TerminalArgExec=--run\nCategories=System;TerminalEmulator;",
    )
    for i in range(4):
        desktop(f"Context{i}", f"/opt/probe context{i}")
        desktop(f"Wrap{i}", f"/opt/probe wrap{i}", "Terminal=true")
    associate("term")


def run(g, env):
    ctl, call, record = g["ctl"], g["call"], g["record"]
    events = Path("events")

    def captures(n):
        return [json.loads(line) for line in events.read_text().splitlines()[n:]]

    def configure(*names):
        g["configure"]([*names, *g["targets"][len(names) :]])

    def check(label, v, expected, **kwargs):
        n = len(captures(0))
        response = call(v, env=env, **kwargs)
        time.sleep(0.35)
        rows = captures(n)
        record(case=label, v=v, response=response, captures=rows)
        assert response["status"] == int(expected is None)
        assert [r["args"] for r in rows] == ([] if expected is None else [expected])
        return rows[0] if rows else None

    literals = [
        "native",
        "two words",
        "雪",
        "",
        "$HOME",
        "$USER",
        "a;b",
        "$(true)",
        "*",
        "%c",
        "end",
    ]
    for args in (literals, ['a"b', "  ", "${HOME}", "$$", "%n", "a'b", "a\\b", ""]):
        custom(g["profile"], ["/opt/probe", *args])
        event = check("literal", "B", args, custom=True)
        if args == literals:
            historical = list(gaps("native", "custom", event))
            record(
                case="custom",
                historical=historical,
                approved=approved(historical, [event]),
            )
            assert not approved(historical, [event])
    configure("action")
    action = check(
        "action",
        "B",
        [
            "action",
            "action",
            str(g["apps"].absolute() / "with spaces/action.desktop"),
            "%",
            "",
            "two words",
        ],
        action="Inspect",
    )
    assert action["cwd"] == "/home/test/work dir"
    check("unknown action", "B", None, action="Missing")
    configure("invalid")
    for v in "BD":
        check("invalid", v, None)
    ctl("set-environment", "XDG_ACTIVATION_TOKEN=old", "DESKTOP_STARTUP_ID=old")
    configure(*(f"Context{i}" for i in range(4)))
    for v in "BD":
        n = len(captures(0))
        barrier = threading.Barrier(4)

        def invoke(i, v=v, barrier=barrier):
            context = dict(
                env, PATH="/usr/bin:/caller", LANG="C", WAYLAND_DISPLAY="wrong"
            )
            for key, value in (("XDG_ACTIVATION_TOKEN", 1), ("DESKTOP_STARTUP_ID", 2)):
                context.pop(key, None)
                if i & value:
                    context[key] = v + str(i)
            return call(v, i, barrier, context)

        with ThreadPoolExecutor(4) as pool:
            responses = list(pool.map(invoke, range(4)))
        time.sleep(0.5)
        rows = sorted(captures(n), key=lambda row: row["args"])
        record(case="contexts", v=v, responses=responses, captures=rows)
        assert len(rows) == len({e["env"][8] for e in rows}) == 4
        for i, event in enumerate(rows):
            assert responses[i]["status"] == 0 and event["args"] == [f"context{i}"]
            assert event["env"][2:4] == [
                v + str(i) if i & bit else None for bit in (1, 2)
            ]
            assert event["env"][0] == os.environ["WAYLAND_DISPLAY"]
            assert event["env"][4:8] == ["manager", None, None, str(event["pid"])]
            assert "/caller" not in event["path"]
    ctl("unset-environment", "XDG_ACTIVATION_TOKEN", "DESKTOP_STARTUP_ID")
    ctl("set-environment", "TERMINAL=/opt/preferred")
    for i, (name, flag) in enumerate(
        [
            ("term", "-e"),
            ("alternate", "configured"),
            ("", "preferred"),
            ("", "fallback"),
        ]
    ):
        associate(name)
        if i == 3:
            ctl("unset-environment", "TERMINAL")
            ctl("set-environment", "PATH=/opt:/usr/bin")
        configure(f"Wrap{i}")
        for v in "BD":
            assert check("terminal " + flag, v, [f"wrap{i}"])["env"][-1] == flag
    associate("recursive")
    check("recursive", "B", None)
    associate("")
    ctl("set-environment", "TERMINAL=lab-sensible-terminal")
    check("recursive preference", "B", None)
    ctl("unset-environment", "TERMINAL")
    ctl("set-environment", "PATH=/nonexistent")
    check("missing terminal", "B", None)
    ctl("set-environment", "PATH=/usr/bin")
    associate("term")
