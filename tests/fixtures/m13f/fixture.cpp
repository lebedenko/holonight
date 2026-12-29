// SPDX-License-Identifier: GPL-3.0-or-later
#include "Experiment.h"

#include <QGuiApplication>
#include <QPainter>
#include <QRasterWindow>
#include <QTimer>
#include <QWindow>
class Surface : public QRasterWindow {
  void paintEvent(QPaintEvent*) override { QPainter(this).fillRect(QRect(QPoint(), size()), Qt::blue); }
};

#include <unistd.h>
int main(int argc, char** argv) {
  const QString name = argv[1];
  auto event = [&](QString state) {
    QFile log("/tmp/fixture");
    if (log.open(QIODevice::Append))
      log.write(
          (QString::number(nowNs()) + " " + name + " " + QString::number(getpid()) + " " + state + "\n").toUtf8());
  };
  event("started");
  QGuiApplication app(argc, argv);
  app.setDesktopFileName(name);
  app.setApplicationName(name);
  Surface window;
  window.setTitle(name);
  window.resize(240, 180);
  QObject::connect(&window, &QWindow::activeChanged, &app, [&] { event(window.isActive() ? "active" : "inactive"); });
  QTimer::singleShot(argc > 2 ? atoi(argv[2]) : 0, &window, &QWindow::show);
  return app.exec();
}
