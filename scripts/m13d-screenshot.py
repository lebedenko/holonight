#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare diagnostic slots in an archived Screenshot test tree only."""

from pathlib import Path

tests = Path("build/m13d/screenshot-src/tests")
editor = tests / "editor_test.cpp"
overlay = tests / "region_overlay_test.cpp"
slot = r"""
  void measureHistory() {
    QImage original(3840, 2160, QImage::Format_ARGB32_Premultiplied);
    original.fill(Qt::black);
    EditorDocument document;
    QElapsedTimer timer;
    for (int cycle = 0; cycle < 12; ++cycle) {
      document.reset(original);
      timer.start();
      draw(document, EditorDocument::Rectangle, {200, 200}, {800, 800});
      document.setTool(EditorDocument::Select);
      document.begin({500, 500}, 1);
      document.finish({500, 500});
      document.setPropertyValue("fill", QColor(Qt::green));
      for (int width = 1; width <= 40; ++width) document.setPropertyValue("width", width);
      document.undo();
      document.redo();
      const auto edits = timer.nsecsElapsed();
      timer.start();
      const auto image = document.render();
      const auto render = timer.nsecsElapsed();
      QCOMPARE(image.pixelColor(500, 500), QColor(Qt::green));
      QBuffer bytes;
      QVERIFY(bytes.open(QIODevice::WriteOnly));
      timer.start();
      QVERIFY(image.save(&bytes, "PNG"));
      const auto png = timer.nsecsElapsed();
      QCOMPARE(QImage::fromData(bytes.data()).convertToFormat(image.format()), image);
      qInfo("M13D editor %d %lld %lld %lld", cycle, edits, render, png);
    }
  }
"""
source = editor.read_text()
if "void measureHistory()" in source or source.count(" private slots:") != 1:
    raise ValueError("use a fresh pinned test archive")
source = "#include <QBuffer>\n#include <QElapsedTimer>\n" + source.replace(
    " private slots:", " private slots:" + slot
)
editor.write_text(source)

# Keep the upstream acquisition mock, readiness conditions and selection checks.
source = overlay.read_text()
start = source.index("  void selectionActions()")
stop = source.index("    auto* preview = view->rootObject();", start)
section = source[start:stop]
for marker, replacement in [
    ("    overlay.openViews();", "    QElapsedTimer timer;\n    timer.start();\n    overlay.openViews();"),
    (
        "    QTRY_VERIFY(overlay.ready_);",
        "    QTRY_VERIFY(overlay.ready_);\n    const auto ready = timer.nsecsElapsed();",
    ),
    ("    const QPoint start(40, 50);", "    timer.start();\n    const QPoint start(40, 50);"),
    (
        "    QVERIFY(!hint->isVisible());\n    for (const auto& point",
        '    qInfo("M13D overlay %lld %lld", ready, timer.nsecsElapsed());\n    QVERIFY(!hint->isVisible());\n    for (const auto& point',
    ),
]:
    if section.count(marker) != 1:
        raise ValueError(marker)
    section = section.replace(marker, replacement)
overlay.write_text("#include <QElapsedTimer>\n" + source[:start] + section + source[stop:])
