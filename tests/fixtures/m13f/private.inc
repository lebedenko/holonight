// SPDX-License-Identifier: GPL-3.0-or-later
// Appended only to the disposable private-manager translation unit.
#include "ApplicationActivationService.h"

#include <QDBusPendingReply>
#include <QTemporaryDir>

TEST_F(ApplicationLaunchPrivateBus, ActivationTimeoutDoesNotReplay) {
  QTemporaryDir home;
  ASSERT_TRUE(home.isValid());
  const auto saved = qgetenv("XDG_CONFIG_HOME");
  qputenv("XDG_CONFIG_HOME", home.path().toUtf8());
  ASSERT_TRUE(QDir(home.path()).mkdir("holonight"));
  QFile profile(home.filePath("holonight/shortcuts.toml"));
  ASSERT_TRUE(profile.open(QIODevice::WriteOnly));
  profile.write(
      "version=1\nenabled=true\napproved=[]\nactions=[{id=\"app.d0\",keys=[\"Super+a\"],desktop=\"Trial.desktop\"}]\n");
  profile.close();
  QFile entry(home.filePath("Trial.desktop"));
  ASSERT_TRUE(entry.open(QIODevice::WriteOnly));
  CompositorService compositor;
  compositor.publishSnapshotForTest(
      {.connected = true, .diagnostic = "enumerated", .capabilities = {.window_listing = true}});
  LauncherService launcher(DesktopEntryScanner(), std::make_unique<ProcessLauncherBackend>());
  static_cast<LauncherModel*>(launcher.results())
      ->setEntries({{.name = "Trial", .exec = "/usr/bin/true", .desktop_file = entry.fileName()}});
  ApplicationActivationService activation(&compositor, &launcher, nullptr);
  auto client = QDBusConnection::connectToBus(QDBusConnection::SessionBus, "m13f-client");
  auto call = QDBusMessage::createMethodCall(bus.baseService(), path, interfaceName, "Activate");
  call << QString("app.d0") << QString() << QString();
  auto invoke = [&]() -> QDBusPendingReply<QString> { return client.asyncCall(call, 18000); };
  manager.reject = true;
  auto rejected = invoke();
  ASSERT_TRUE(QTest::qWaitFor([&] { return rejected.isFinished(); }, 3000));
  EXPECT_EQ(rejected.value(), "Failed");
  EXPECT_EQ(manager.starts, 1);
  manager.reject = false;
  manager.withholdResult = true;
  auto first = invoke();
  ASSERT_TRUE(QTest::qWaitFor([&] { return manager.starts == 2; }, 3000));
  auto duplicate = invoke();
  ASSERT_TRUE(QTest::qWaitFor([&] { return duplicate.isFinished(); }, 1000));
  EXPECT_EQ(duplicate.value(), "Pending");
  ASSERT_TRUE(QTest::qWaitFor([&] { return first.isFinished() && manager.stops == 1; }, 18000));
  EXPECT_EQ(first.value(), "Timeout") << first.error().message().toStdString();
  EXPECT_EQ(manager.starts, 2);
  if (saved.isNull())
    qunsetenv("XDG_CONFIG_HOME");
  else
    qputenv("XDG_CONFIG_HOME", saved);
}
