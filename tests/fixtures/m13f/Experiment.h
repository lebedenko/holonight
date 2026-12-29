// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <QDBusConnection>
#include <QDBusMessage>
#include <QFile>
#include <QTextStream>

#include <chrono>

inline constexpr auto path = "/org/holonight/Shell/Experiment";
inline constexpr auto interfaceName = "org.holonight.Shell.Experiment";
inline qint64 nowNs() {
  return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch())
      .count();
}
#ifdef PHASES
inline void phase(const char* name) {
  QFile log("/tmp/phases");
  if (log.open(QIODevice::Append)) QTextStream(&log) << name << " " << nowNs() << '\n';
}
#else
inline void phase(const char*) {}
#endif
// Fixture-only opt-in table. The backend is never a D-Bus parameter.
inline QString modeFor(const QString& action) {
  for (auto prefix : {QString("c"), QString("d")})
    for (int n = 0; n < 10; ++n)
      if (action == "app." + prefix + QString::number(n)) return prefix;
  return {};
}
