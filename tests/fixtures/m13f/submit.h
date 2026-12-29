// SPDX-License-Identifier: GPL-3.0-or-later
#include "Experiment.h"

#include <QCoreApplication>
#include <QDBusError>
#include <QDBusPendingCallWatcher>
#include <QDBusPendingReply>

inline int activate(QCoreApplication& app, const QString& action) {
  auto call = QDBusMessage::createMethodCall("org.holonight.Shell", path, interfaceName, "Activate");
  call.setAutoStartService(false);
  call << action << qEnvironmentVariable("XDG_ACTIVATION_TOKEN") << qEnvironmentVariable("DESKTOP_STARTUP_ID");
  phase("send");
  QDBusPendingCallWatcher watcher(QDBusConnection::sessionBus().asyncCall(call, 15000));
  QObject::connect(&watcher, &QDBusPendingCallWatcher::finished, &app, [&] {
    phase("reply");
    QDBusPendingReply<QString> reply = watcher;
    auto result = reply.value();
    if (reply.isError()) {
      auto type = reply.error().type();
      result = type == QDBusError::NoReply || type == QDBusError::Timeout ? "Timeout" : "Unavailable";
    }
    QTextStream(stdout) << result << '\n';
    app.exit(result == "LaunchAccepted" || result == "AlreadyFocused" || result == "FocusAccepted" ||
                     result == "Pending"
                 ? 0
                 : 1);
  });
  return app.exec();
}
