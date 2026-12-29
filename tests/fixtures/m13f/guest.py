# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import json
import os
import subprocess as sp
import time
from pathlib import Path


def output(*args):
    return sp.check_output(args, text=True).strip()


if not __debug__:
    raise SystemExit("Guest checks require assertions")
(mode,) = [
    v[5:] for v in Path("/proc/cmdline").read_text().split() if v.startswith("m13f=")
]
assert Path.home() == Path.cwd() == Path("/home/test")
assert os.environ["DBUS_SESSION_BUS_ADDRESS"] == "unix:path=/run/user/1000/bus"
assert output("systemd-detect-virt", "--vm") == "kvm"
session = Path("/proc/sys/kernel/random/boot_id").read_text().strip()


def record(**kw):
    print(
        "DATA", json.dumps(dict(mode=mode, session=session, load=os.getloadavg(), **kw))
    )


def ctl(*args):
    return output("systemctl", "--user", *args)


def start():
    output(
        "systemd-run",
        "--user",
        "--unit=trial",
        "--property=Type=exec",
        "--setenv=QT_QUICK_BACKEND=software",
        "--setenv=TERMINAL=/opt/term",
        *([] if mode in ("baseline", "idle") else ["--setenv=M13F_OBSERVE=1"]),
        "/opt/holonight-shell",
    )


def idle():
    time.sleep(15)
    pid = ctl("show", "trial", "-p", "MainPID", "--value")

    def sample():
        proc = Path("/proc") / pid
        assert (proc / "exe").resolve().name == "holonight-shell"
        fields = (proc / "stat").read_text().split()
        wakeups = [
            int(line.split()[-1])
            for p in proc.glob("task/*/sched")
            for line in p.read_text().splitlines()
            if line.split(":")[0].strip().split(".")[-1] == "nr_wakeups"
        ]
        assert wakeups, (proc / "sched").read_text()
        return {
            "wakeups": sum(wakeups),
            "ticks": sum(map(int, fields[13:15])),
            "rss": int(fields[23]) * os.sysconf("SC_PAGE_SIZE"),
            "switches": sum(
                int(line.split()[-1])
                for p in proc.glob("task/*/status")
                for line in p.read_text().splitlines()
                if "ctxt_switches" in line
            ),
            "processes": len(list(Path("/proc").glob("[0-9]*"))),
        }

    for i in range(3):
        with open("traffic", "w") as log:
            monitor = sp.Popen(
                ["stdbuf", "-oL", "dbus-monitor", "--session", "--profile"], stdout=log
            )
            time.sleep(0.1)
            before = sample()
            record(begin=i, sample=before)
            time.sleep(60)
            after = sample()
            monitor.send_signal(2)
            monitor.wait()
        record(
            idle=i,
            before=before,
            after=after,
            bus=len(Path("traffic").read_text().splitlines()),
            hz=os.sysconf("SC_CLK_TCK"),
        )


if Path("/opt/manifest.json").exists():
    meta = json.loads(Path("/opt/manifest.json").read_text())
    record(
        pins=meta["pins"],
        packages=meta["packages"],
        guest="qemu host 4 vCPU 2048MiB read-only /usr headless pixman",
    )
record(
    kernel=os.uname().release,
    cpu=os.cpu_count(),
    memory=Path("/proc/meminfo").read_text().splitlines()[:3],
    display=output("wlr-randr")
    if Path("/usr/bin/wlr-randr").exists()
    else os.getenv("WAYLAND_DISPLAY"),
    hashes={
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in Path("/opt").rglob("*")
        if p.is_file()
    },
)
if mode in ("baseline", "idle"):
    start()
    idle()
    print("DONE")
    raise SystemExit(0)

import threading
from concurrent.futures import ThreadPoolExecutor

apps = Path(".local/share/applications")
profile = Path(".config/holonight/shortcuts.toml")
catalog = Path("/tmp/catalog")
events = Path("/tmp/fixture")
phases = Path("/tmp/phases")
for p in [catalog, events, phases]:
    p.touch()


def desktop(name, exe, extra=""):
    (apps / (name + ".desktop")).write_text(
        f"[Desktop Entry]\nType=Application\nName={name}\nExec={exe}\n{extra}\n"
    )


for i in range(4):
    desktop(f"Trial{i}", f"/opt/fixture Trial{i} 120")
desktop("TrueFixture", "/usr/bin/true")
desktop("AliasFixture", "/opt/fixture AlternateFixture")
desktop("Collision", "/opt/fixture Shared", "StartupWMClass=Shared")
desktop("OtherCollision", "/opt/fixture Shared", "StartupWMClass=Shared")
desktop("XFixture", "/opt/fixture XClass", "StartupWMClass=XClass")
desktop("Mismatch", "/opt/fixture Mismatch", "StartupWMClass=NotHere")
targets = [
    "Trial0",
    "Trial1",
    "Trial2",
    "Trial3",
    "TrueFixture",
    "AliasFixture",
    "Collision",
    "XFixture",
    "Mismatch",
    "Missing",
]


def configure(names=targets, enabled=True):
    rows = []
    for prefix in "cd":
        for i, name in enumerate(names):
            rows.append(
                '{id="app.'
                + prefix
                + str(i)
                + '",keys=["Super+'
                + chr(97 + len(rows))
                + '"],desktop="'
                + name
                + '.desktop"}'
            )
    for index in [0, 4]:
        rows.append(
            '{id="app.a'
            + str(index)
            + '",keys=["Super+'
            + chr(97 + len(rows))
            + '"],desktop="'
            + names[index]
            + '.desktop"}'
        )
    profile.write_text(
        "version=1\nenabled="
        + str(enabled).lower()
        + "\napproved=[]\nactions=["
        + ",".join(rows)
        + "]\n"
    )


def until(f, timeout=4):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = f()
        if value:
            return value
        time.sleep(0.004)
    raise RuntimeError((catalog.read_text()[-400:], events.read_text()[-240:]))


def state():
    return (catalog.read_text().splitlines() or [""])[-1].split()


def call(v, i=0, barrier=None, env=None):
    args = [
        "/opt/native" if v == "B" else "/opt/holonight-shortcut",
        "dispatch",
        "app." + ("a" if v in "AB" else v.lower()) + str(i),
    ]
    if barrier:
        barrier.wait()
    start = time.monotonic_ns()
    r = sp.run(args, check=False, capture_output=True, text=True, env=env, timeout=18)
    return {
        "v": v,
        "index": i,
        "start": start,
        "ns": time.monotonic_ns() - start,
        "status": r.returncode,
        "result": r.stdout.strip(),
        "error": r.stderr.strip(),
    }


def lines(path, offset):
    with path.open() as f:
        f.seek(offset)
        return [row.split() for row in f.read().splitlines()]


def close(names):
    for name in names:
        output("wlrctl", "toplevel", "close", "app_id:" + name)
    until(
        lambda: (
            "ready" in state()
            and all(not any(w.startswith(n + ":") for w in state()) for n in names)
        )
    )


def measure(kind, v, batch=0, seq=0):
    offset = catalog.stat().st_size
    fixture = events.stat().st_size
    phases.write_text("")
    if kind in ("same", "distinct"):
        barrier = threading.Barrier(4)
        with ThreadPoolExecutor(4) as pool:
            responses = list(
                pool.map(
                    lambda i: call(v, i if kind == "distinct" else 0, barrier), range(4)
                )
            )
    else:
        responses = [call(v)]
    t = min(r["start"] for r in responses)
    names = ["Trial" + str(i) for i in range(4 if kind == "distinct" else 1)]
    row = {"kind": kind, "batch": batch, "seq": seq, "v": v, "responses": responses}
    try:
        if kind != "already":
            until(
                lambda: all(any(w.startswith(n + ":") for w in state()) for n in names)
            )
            if kind != "distinct":
                until(lambda: "Trial0:10" in state())
                until(
                    lambda: any(
                        e[-1] == "active" and e[1] == "Trial0"
                        for e in lines(events, fixture)
                    )
                )
        if kind in ("same", "distinct"):
            time.sleep(0.2)
        obs = lines(catalog, offset)
        ev = lines(events, fixture)
        row.update(observations=obs, events=ev, phases=lines(phases, 0))
        if kind not in ("already", "distinct"):
            row["focus"] = next(int(r[0]) - t for r in obs if "Trial0:10" in r)
            row["client"] = next(
                int(r[0]) - t for r in ev if r[1] == "Trial0" and r[-1] == "active"
            )
            row["appearance"] = next(
                int(r[0]) - t for r in obs if any(w.startswith("Trial0:") for w in r)
            )
    except Exception as exc:
        record(**row, failure=str(exc))
        raise
    record(**row)
    if kind in ("new", "paired", "same", "distinct", "cold", "warm"):
        close(names)
    return responses


def reuse(count):
    other = sp.Popen(["/opt/fixture", "Other"])
    until(lambda: "Other:10" in state())
    assert call("D")["status"] == 0
    until(lambda: "Trial0:10" in state())
    for batch in (1, 2):
        for kind in ["existing", "minimized", "workspace", "already"]:
            for seq in range(count):
                original = state()
                if kind == "existing":
                    output("wlrctl", "toplevel", "focus", "app_id:Other")
                    until(lambda: "Other:10" in state())
                if kind == "minimized":
                    output("wlrctl", "toplevel", "minimize", "app_id:Trial0")
                    until(lambda: "Trial0:01" in state())
                if kind == "workspace":
                    assert (
                        output(
                            "busctl",
                            "--user",
                            "call",
                            "org.holonight.Shell",
                            "/Guest",
                            "org.holonight.Guest",
                            "Switch",
                        )
                        == "b true"
                    )
                    until(
                        lambda original=original: (
                            "Trial0:00" in state() and state()[2] != original[2]
                        )
                    )
                measure(kind, "C", batch, seq)
                assert state()[2] == original[2] and "Trial0:10" in state()
    close(["Trial0", "Other"])
    other.wait(timeout=3)


if mode == "contracts":
    import contracts

    contracts.prepare(desktop)
    ctl("set-environment", "M13E_APP=manager")
configure()
start()
until(lambda: "ready" in state(), 10)
if mode.startswith("cold"):
    measure("cold", mode[-1])
else:
    time.sleep(2)
    if mode == "contracts":
        contracts.run(globals())
    if mode in ["smoke", "diagnostic", "full"]:
        for v in "ABCD":
            measure("warm", v)
        if mode == "full":
            for kind in ("new", "paired"):
                for b, order in enumerate(["ABCD", "DCBA"], 1):
                    for i in range(120):
                        measure(
                            kind,
                            order[i // 30 if kind == "new" else i % 4],
                            b,
                            i % 30 if kind == "new" else i // 4,
                        )
        reuse(30 if mode == "full" else 1)
        for v in "CD" if mode != "diagnostic" else "":
            for kind in ["same", "distinct"]:
                for seq in range(10 if mode == "full" else 1):
                    measure(kind, v, 0, seq)
print("DONE")
