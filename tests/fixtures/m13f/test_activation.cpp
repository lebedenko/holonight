// SPDX-License-Identifier: GPL-3.0-or-later
#include "ApplicationActivationService.h"
#include "CompositorBackend.h"

#include <QTemporaryDir>

#include <gtest/gtest.h>

namespace {
class Backend final : public CompositorBackend {
 public:
  void start() override {}
  void activateWorkspace(const QString&) override { ADD_FAILURE(); }
  QStringList calls;
  bool reject = false;
  bool stale = false;
  WindowCommandResult requestWindowCommand(const QString& id, WindowCommand op) override {
    calls << id;
    if (stale && op == WindowCommand::Restore)
      emit snapshotReady({.connected = true, .diagnostic = "enumerated", .capabilities = {.window_listing = true}});
    return reject ? WindowCommandResult::Failed : WindowCommandResult::Accepted;
  }
};

TEST(Activation, ExactIdentityBeforeHistory) {
  WindowCatalog catalog;
  Identity target{"Trial", "Class", "Alias"};
  catalog.replace({{.id = "0", .title = "Trial", .app_id = "trial", .activated = true}});
  EXPECT_EQ(selectWindow(catalog, target), nullptr);
  catalog.replace({{.id = "1", .app_id = "Alias", .activated = true}, {.id = "2", .app_id = "Class"}});
  EXPECT_EQ(selectWindow(catalog, target)->id, "2");
  catalog.replace({{.id = "1", .app_id = "Alias"},
                   {.id = "2", .app_id = "Class", .activated = true},
                   {.id = "3", .app_id = "Trial"},
                   {.id = "4", .app_id = "Trial"}});
  EXPECT_EQ(selectWindow(catalog, target)->id, "3");
  catalog.replace({{.id = "3", .app_id = "Trial"}, {.id = "4", .app_id = "Trial", .activated = true}});
  catalog.replace({{.id = "3", .app_id = "Trial"}, {.id = "4", .app_id = "Trial"}});
  EXPECT_EQ(selectWindow(catalog, target)->id, "4");
}

TEST(Activation, ReadinessRejectionAndStaleRestore) {
  QTemporaryDir home;
  ASSERT_TRUE(home.isValid());
  const auto saved = qgetenv("XDG_CONFIG_HOME");
  qputenv("XDG_CONFIG_HOME", home.path().toUtf8());
  ASSERT_TRUE(QDir(home.path()).mkdir("holonight"));
  QFile profile(home.filePath("holonight/shortcuts.toml"));
  ASSERT_TRUE(profile.open(QIODevice::WriteOnly));
  profile.write(
      "version=1\nenabled=true\napproved=[]\nactions=[{id=\"app.c0\",keys=[\"Super+a\"],desktop=\"Trial.desktop\"}]\n");
  profile.close();
  QFile entry(home.filePath("Trial.desktop"));
  ASSERT_TRUE(entry.open(QIODevice::WriteOnly));
  auto backend = std::make_unique<Backend>();
  auto* fake = backend.get();
  CompositorService compositor(std::move(backend));
  LauncherService launcher(DesktopEntryScanner(), std::make_unique<ProcessLauncherBackend>());
  static_cast<LauncherModel*>(launcher.results())->setEntries({{.name = "Trial", .desktop_file = entry.fileName()}});
  ApplicationActivationService service(&compositor, &launcher, nullptr);
  auto request = [&] { return service.Activate("app.c0", {}, {}); };
  CompositorSnapshot snapshot{.connected = true, .capabilities = {.window_listing = true}};
  compositor.publishSnapshotForTest(snapshot);
  EXPECT_EQ(request(), "Unavailable");
  snapshot.diagnostic = "enumerated";
  snapshot.windows = {{.id = "other-monitor",
                       .app_id = "Trial",
                       .outputs = {"2"},
                       .operations = {WindowCommand::Activate, WindowCommand::Restore}}};
  compositor.publishSnapshotForTest(snapshot);
  fake->reject = true;
  EXPECT_EQ(request(), "Failed");
  fake->reject = false;
  EXPECT_EQ(request(), "FocusAccepted");
  compositor.publishSnapshotForTest({});
  EXPECT_EQ(request(), "Unavailable");
  snapshot.windows[0].minimized = true;
  fake->stale = true;
  compositor.publishSnapshotForTest(snapshot);
  EXPECT_EQ(request(), "Failed");
  EXPECT_EQ(fake->calls.size(), 3);
  snapshot.windows[0].operations.clear();
  compositor.publishSnapshotForTest(snapshot);
  EXPECT_EQ(request(), "Failed");
  if (saved.isNull())
    qunsetenv("XDG_CONFIG_HOME");
  else
    qputenv("XDG_CONFIG_HOME", saved);
}
}  // namespace
