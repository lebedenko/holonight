#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare an isolated copy of the pinned Settings acceptance fixture."""

import argparse
import subprocess as sp
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--diagnostic", action="store_true")
parser.add_argument("--revision", help="Settings commit used to prepare this disposable source tree")
args = parser.parse_args()
revision = (
    args.revision or sp.check_output(["git", "rev-parse", "HEAD:holonight-settings"], text=True).strip()
)
revision = sp.check_output(
    [
        "git",
        "-C",
        "holonight-settings",
        "rev-parse",
        "--verify",
        "--end-of-options",
        f"{revision}^{{commit}}",
    ],
    text=True,
).strip()
root = Path("build/m13d") / f"settings-src-{revision[:7]}"
if not root.is_dir():
    parser.error(f"extract the Settings archive to {root} first")

driver = Path("tests/settings_controls_acceptance.cpp")
wrapper = Path("tests/check_settings_startup.py")
qml = Path("apps/settings/qml/ShortcutList.qml")


def original(path):
    return sp.check_output(["git", "-C", "holonight-settings", "show", f"{revision}:{path}"], text=True)


def insert(text, marker, addition):
    if text.count(marker) != 1:
        raise ValueError(marker)
    return text.replace(marker, marker + addition)


probe = r"""
  const auto variant = qEnvironmentVariableIntValue("M13D_VARIANT");
  require(variant >= 0 && variant <= 4, "Invalid variant");
  auto configure = [&] {
    if (variant == 1 || variant == 4) set(shortcuts, "reuseItems", true);
    if (variant >= 2) {
      const bool fixed = variant == 2 || (variant == 4 && qEnvironmentVariable("M13D_BUFFER") == "640");
      set(shortcuts, "cacheBuffer", fixed ? 640 : int(shortcuts->height()));
    }
  };
  configure();
  auto* searchProbe = named(window, "shortcutSearch");
  shortcuts->forceActiveFocus();
  QTest::qWait(150);
  QFile report(qEnvironmentVariable("M13D_REPORT"));
  require(report.open(QIODevice::WriteOnly | QIODevice::NewOnly), "Expected a new report path");
  QTextStream rows(&report);
  rows << "variant,cycle,operation,us,cpu_us,y,created,destroyed,reused,layouts" << Qt::endl;
  auto timed = [&](int cycle, const char* name, auto action) {
    QElapsedTimer timer;
    const auto cpu = std::clock();
    timer.start();
    action();
    invoke(shortcuts, "forceLayout");
    const auto elapsed = timer.nsecsElapsed();
    const auto used = std::clock() - cpu;
    const auto offset = shortcuts->property("contentY").toReal() - shortcuts->property("originY").toReal();
    rows << variant << ',' << cycle << ',' << name << ',' << elapsed / 1000 << ','
         << used * 1000000.0 / CLOCKS_PER_SEC << ',' << offset;
    for (const char* key : {"created", "destroyedCount", "reused", "layouts"})
      rows << ',' << shortcuts->property(key).toString();
    rows << Qt::endl;
    QTest::qWait(20);
  };
  for (int cycle = 0; cycle < 6; ++cycle) {
    timed(cycle, "broad", [&] { set(searchProbe, "text", "a"); });
    shortcuts->forceActiveFocus();
    timed(cycle, "wheel", [&] {
      QTest::wheelEvent(window, shortcuts->mapToScene(shortcuts->boundingRect().center()), QPoint(0, -120));
    });
    QTest::qWait(180);
    for (int step = 0; step < 6; ++step)
      timed(cycle, "page", [&] { QTest::keyClick(window, Qt::Key_PageDown); });
    require(shortcuts->property("currentIndex").toInt() > 0, "Keyboard navigation");
    timed(cycle, "end", [&] { invoke(shortcuts, "positionViewAtEnd"); });
    require(shortcuts->property("contentY").toReal() > shortcuts->property("originY").toReal(), "Scroll");
    timed(cycle, "home", [&] { QTest::keyClick(window, Qt::Key_Home); });
    timed(cycle, "search", [&] { set(searchProbe, "text", "launcher"); });
    require(count() == 2, "Search after scrolling");
    timed(cycle, "clear", [&] { set(searchProbe, "text", ""); });
    require(count() == initialRows, "Restore after scrolling");
    shortcuts->forceActiveFocus();
  }
  report.close();


"""
diagnostics = """
        property int created: 0
        property int destroyedCount: 0
        property int reused: 0
        property int layouts: 0
"""
hooks = """
            Component.onCompleted: view.created++
            Component.onDestruction: view.destroyedCount++
            ListView.onReused: view.reused++
            onHeightChanged: view.layouts++
"""
source = insert(original(driver), "  const int initialRows = count();", probe)
source = insert(
    source,
    '  require(count() < initialRows, "Restore collapsed category");',
    r"""
  if (qEnvironmentVariableIsSet("M13D_RETENTION")) {
    QFile samples(qEnvironmentVariable("M13D_REPORT") + ".rss");
    require(samples.open(QIODevice::WriteOnly | QIODevice::NewOnly), "New RSS report required");
    for (int visit = 0; visit <= 20; ++visit) {
      if (visit) {
        page("about");
        page("shortcuts");
      }
      QTest::qWait(100);
      QFile status("/proc/self/status");
      require(status.open(QIODevice::ReadOnly), "Read process status");
      for (const auto& line : status.readAll().split('\n'))
        if (line.startsWith("VmRSS:")) QTextStream(&samples) << visit << ' ' << line << Qt::endl;
    }
  }
""",
)
source = insert(
    source, '  shortcuts = qobject_cast<QQuickItem*>(named(window, "shortcutList"));', "\n  configure();"
)
# Measure fixture endpoints separately from layout samples. Keep output out of Qt diagnostics.
for label, start, end in [
    ("navigate", '  page("shortcuts");', '  origin(named(window, "shortcutSearch")'),
    (
        "expand",
        '  require(count() < initialRows, "Remember collapsed categories across visits");',
        '  require(count() == initialRows, "Expand category");',
    ),
    (
        "editor",
        '  auto* editDialog = named(window, "shortcutEditor");',
        "  auto* background = objectProperty(editDialog",
    ),
    ("recorder", '  invoke(named(window, "addShortcut"), "click");', '  capture(window, "record-light");'),
    ("chooser", '  choose("Launch application");', '  capture(window, "apps");'),
    ("comparison", '  write("Shortcut test (disk)");', '  require(!find("Before: Shortcut test (external)")'),
]:
    if label == "editor":
        start = "  QTest::keyClick(window, Qt::Key_Return);\n" + start
    pos = source.index(start)
    stop = source.index(end, pos)
    if label == "expand":
        pos += len(start)
    source = (
        source[:pos]
        + f"  QElapsedTimer {label}Timer; {label}Timer.start();\n"
        + source[pos:stop]
        + f'  recordProbe("{label}", {label}Timer.nsecsElapsed());\n'
        + source[stop:]
    )
source = insert(
    source,
    "#include <QTextStream>",
    r"""
static void recordProbe(const char* name, qint64 ns) {
  QFile report(qEnvironmentVariable("M13D_REPORT") + ".actions");
  if (!report.open(QIODevice::WriteOnly | QIODevice::Append)) qFatal("Cannot open actions report");
  QTextStream(&report) << name << ',' << ns / 1000 << Qt::endl;
}
""",
)
(root / driver).write_text("#include <ctime>\n" + source)
source = original(qml)
if args.diagnostic:
    source = insert(insert(source, "        id: view\n", diagnostics), "            id: entry\n", hooks)
(root / qml).write_text(source)
# Keep fixture setup and functional assertions, exclude QML import tracing from timings.
source = (
    original(wrapper)
    .replace("QML_IMPORT_TRACE='1'", "QML_IMPORT_TRACE='0'")
    .replace("qt.qml.import.debug=true", "qt.qml.import.debug=false")
    .replace("process.wait(timeout=30)", 'process.wait(timeout=60 if "M13D_RETENTION" in env else 30)')
)
# The upstream import-origin regex requires tracing. Preserve all diagnostic checks.
source = source[: source.index("    style_path =")] + source[source.index("    modules =") :]
(root / wrapper).write_text(source)
