#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build only in ignored trees. Run from the umbrella checkout."""

import json
import shutil
import subprocess as sp
import sys
from pathlib import Path

root = Path("build/m13f")
fixtures = Path("tests/fixtures/m13f")
src = root / "src"
out = root / "out"
services = src / "libs/holonight-services/src"
app = src / "apps/shell/app"


def run(*args, **kwargs):
    sp.run(args, check=True, **kwargs)


def read(*args):
    return sp.check_output(args, text=True)


def write(file, text):
    if not file.exists() or file.read_text() != text:
        file.write_text(text)


def configure(source, build, *args):
    run(
        "cmake",
        "-G",
        "Ninja",
        "-S",
        source,
        "-B",
        build,
        "-DCMAKE_BUILD_TYPE=Release",
        *args,
    )


def build(*targets):
    run("ninja", "-C", out, "-j16", *targets)


root.mkdir(exist_ok=True, parents=True)
pins = {}
for repo, tree in [
    ("holonight-shell", src),
    ("holonight-system-services", root / "provider"),
]:
    pin = read("git", "rev-parse", "HEAD:" + repo).strip()
    pins[repo] = pin
    if not tree.exists():
        tree.mkdir()
        with sp.Popen(["git", "-C", repo, "archive", pin], stdout=sp.PIPE) as archive:
            run("tar", "-x", "-C", tree, stdin=archive.stdout)
        assert not archive.returncode
        (tree / ".revision").write_text(pin)
    assert (tree / ".revision").read_text().strip() == pin


def patch(file, *changes, suffix=""):
    tree = src if src in file.parents else root / "provider"
    repo = "holonight-shell" if tree == src else "holonight-system-services"
    text = read(
        "git", "-C", repo, "show", pins[repo] + ":" + str(file.relative_to(tree))
    )
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError((file, old))
        text = text.replace(old, new)
    write(file, text + suffix)


if not (root / "baseline").exists():
    configure(src, out, "-DBUILD_TESTS=ON")
    build("holonight-shell", "holonight-shortcut", "holonight_backend_labwc")
    shutil.copy(out / "holonight-shell", root / "baseline")
    shutil.copy(
        out / "holonight/backends/libholonight_backend_labwc.so", root / "baseline.so"
    )

patch(
    root / "provider/src/compositor/LabwcBackend.cpp",
    (
        "snapshot.capabilities.window_listing = available_;",
        """snapshot.capabilities.window_listing = available_;
  if (available_ && protocol_->enumerated() && windows_.size() == inventory.size())
    snapshot.diagnostic = "enumerated";""",
    ),
)
configure(root / "provider", root / "system")
run("ninja", "-C", root / "system", "-j12", "holonight_system_compositor")
# Only the disposable labwc plugin consumes the enumeration fence.
archive = (root / "system/src/compositor/libholonight_system_compositor.a").resolve()
patch(
    src / "integrations/labwc/CMakeLists.txt",
    (
        "PRIVATE holonight_labwc_implementation HoloNightSystem::Compositor)",
        f'PRIVATE holonight_labwc_implementation "{archive}" HoloNightSystem::Compositor)',
    ),
)
for name in ["ApplicationActivationService.h", "submit.h"]:
    write(app / name, (fixtures / name).read_text())
patch(
    app / "ShellApplication.cpp",
    (
        '#include "ShellApplication.h"',
        '#include "ShellApplication.h"\n#include "ApplicationActivationService.h"',
    ),
    (
        "launcher_->start();",
        """launcher_->start();
  new ApplicationActivationService(compositor_, launcher_, this);
  if (qEnvironmentVariableIsSet("M13F_OBSERVE")) new GuestObserver(compositor_, this);""",
    ),
)
patch(
    src / "apps/shell/CMakeLists.txt",
    (
        "    app/ShellApplication.h",
        "    app/ShellApplication.h\n    app/ApplicationActivationService.h",
    ),
)
patch(
    src / "apps/shortcut/main.cpp",
    (
        '#include "MimeService.h"',
        '#include "MimeService.h"\n#include "../shell/app/submit.h"',
    ),
    ("const auto profile =", 'phase("profile");\n  const auto profile ='),
    ("if (!profile)", 'phase("validated");\n  if (!profile)'),
    (
        "if (const auto desktop = profile.applications.find(id); desktop != profile.applications.end()) {",
        """if (const auto desktop = profile.applications.find(id); desktop != profile.applications.end()) {
    if (!modeFor(QString::fromStdString(id)).isEmpty()) return activate(app, QString::fromStdString(id));
    service.native = QFileInfo(app.applicationFilePath()).fileName() == "native";""",
    ),
    (
        "      service.launchDesktop(entry, {}, &app, done);\n      return",
        '      phase("launch");\n      service.launchDesktop(entry, {}, &app, done);\n      return',
    ),
    (
        "  const auto done = [](const QString&, const QString& error) {\n    QCoreApplication",
        '  const auto done = [](const QString&, const QString& error) {\n    phase("ack");\n    QCoreApplication',
    ),
)
patch(
    services / "ApplicationLaunchService.h",
    (
        "  using Probe",
        "  bool native = false;\n  QString token, startup;\n  using Probe",
    ),
)
# Capture the two activation fields per request. Never change the Shell environment.
patch(
    services / "ApplicationLaunchService.cpp",
    (
        'add("Slice", "app.slice");',
        'add("Slice", "app-graphical.slice");\n  add("ExitType", "cgroup");',
    ),
    (
        'if (!command.working_dir.isEmpty()) {\n    add("WorkingDirectory", command.working_dir);\n  }',
        'add("WorkingDirectory", command.working_dir.isEmpty() ? QDir::currentPath() : command.working_dir);',
    ),
    (
        "probe = probe_, deadline",
        "probe = probe_, deadline, native=native, token=token, startup=startup",
    ),
    (
        "const auto backend = backendFor(capabilities);",
        """const auto backend = native && capabilities.manager_available && capabilities.error.isEmpty()
                             ? Backend::Systemd : backendFor(capabilities);
    auto env = QProcessEnvironment::systemEnvironment();
    if (!token.isEmpty()) env.insert("XDG_ACTIVATION_TOKEN", token);
    if (!startup.isEmpty()) env.insert("DESKTOP_STARTUP_ID", startup);""",
    ),
    (
        "execute(backend, command, desktop, action, deadline)",
        "execute(backend, command, desktop, action, deadline, env)",
    ),
    (
        "const QString& action, const QDeadlineTimer& deadline) {",
        "const QString& action, const QDeadlineTimer& deadline, const QProcessEnvironment& env) {",
    ),
    ("  QProcess helper;", "  QProcess helper;\n  helper.setProcessEnvironment(env);"),
    (
        "                    const QDeadlineTimer& deadline) {\n  QProcess",
        "                    const QDeadlineTimer& deadline, const QProcessEnvironment& env) {\n  QProcess",
    ),
    (
        "executeUwsm(command, entry, action, deadline)",
        "executeUwsm(command, entry, action, deadline, env)",
    ),
    ("executeSystemd(command, deadline)", "executeSystemd(command, deadline, env)"),
    (
        "executeSystemd(const LauncherCommand& command, const QDeadlineTimer& deadline)",
        "executeSystemd(const LauncherCommand& command, const QDeadlineTimer& deadline, const QProcessEnvironment& env)",
    ),
    (
        "systemdProperties(command, manager, bus)",
        "systemdProperties(command, manager, bus, env)",
    ),
    (
        "const QDBusConnection& bus) {",
        "const QDBusConnection& bus, const QProcessEnvironment& env) {",
    ),
    (
        "nativeEnvironment(QProcessEnvironment::systemEnvironment())",
        "nativeEnvironment(env)",
    ),
)
variant = "diagnostic" if "--phases" in sys.argv else "primary"
write(
    app / "Experiment.h",
    ("#define PHASES\n" if variant == "diagnostic" else "")
    + (fixtures / "Experiment.h").read_text(),
)
build("holonight-shell", "holonight-shortcut", "holonight_backend_labwc")
dest = root / variant
dest.mkdir(exist_ok=True)
for name in ["holonight-shell", "holonight-shortcut", "native"]:
    shutil.copy(out / ("holonight-shortcut" if name == "native" else name), dest / name)
run(
    "g++",
    "-fPIC",
    "-std=c++23",
    "-O3",
    "-DNDEBUG",
    fixtures / "fixture.cpp",
    "-o",
    dest / "fixture",
    *read("pkg-config", "--cflags", "--libs", "Qt6Gui", "Qt6DBus").split(),
)
write(
    dest / "manifest.json",
    json.dumps(
        {
            "pins": pins,
            "packages": read(
                "pacman", "-Q", "qt6-base", "uwsm", "systemd", "labwc", "linux"
            ),
            "dependencies": read("ldd", dest / "holonight-shell"),
        },
        indent=2,
    ),
)

if "--tests" in sys.argv:
    write(
        src / "tests/test_activation.cpp",
        (fixtures / "test_activation.cpp").read_text(),
    )
    patch(
        src / "tests/CMakeLists.txt",
        (
            "  test_application_launch_integration.cpp",
            "  test_application_launch_integration.cpp\n  test_activation.cpp\n  ../apps/shell/app/ApplicationActivationService.h",
        ),
        (
            "target_link_libraries(test_holonight_services PRIVATE",
            "target_include_directories(test_holonight_services PRIVATE ../apps/shell/app)\ntarget_link_libraries(test_holonight_services PRIVATE",
        ),
    )
    patch(
        src / "tests/test_application_launch_integration.cpp",
        ('"app.slice"', '"app-graphical.slice"'),
        suffix="\n" + (fixtures / "private.inc").read_text(),
    )
    build("test_holonight_compositor", "test_holonight_services")
