// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "ApplicationLaunchService.h"
#include "CompositorService.h"
#include "Experiment.h"
#include "LauncherService.h"

#include <QDBusContext>
#include <QFileInfo>
#include <QPointer>
#include <QTimer>

#include <holonight/config/shortcuts.h>

struct Identity {
  QString id;
  QString wm;
  QString alias;
  int rank(const QString& name) const {
    if (name.isEmpty()) return 0;
    if (name == id) return 3;
    if (name == wm) return 2;
    return name == alias ? 1 : 0;
  }
};
inline Identity identity(const DesktopEntry& entry) {
  auto id = QFileInfo(entry.desktop_file).completeBaseName();
  return {id, entry.startup_wm_class, id == "AliasFixture" ? "AlternateFixture" : ""};
}
inline const CompositorWindow* selectWindow(const WindowCatalog& catalog, const Identity& target) {
  const CompositorWindow* best = nullptr;
  int level = 0;
  for (const auto& w : catalog.windows()) {
    const int rank = target.rank(w.app_id);
    if (!rank || rank < level) continue;
    if (rank > level || catalog.activationOrder(w.id) > catalog.activationOrder(best->id)) {
      level = rank;
      best = &w;
    }
  }
  return best;
}

class ApplicationActivationService final : public QObject, protected QDBusContext {
  Q_OBJECT
  Q_CLASSINFO("D-Bus Interface", "org.holonight.Shell.Experiment")
  CompositorService* compositor_;
  LauncherModel* model_;
  struct Pending {
    Identity identity;
    QTimer* timer;
  };
  QHash<QString, Pending> pending_;
  ApplicationLaunchService launch_;

  bool ready() const {
    return compositor_->connected() && compositor_->canListWindows() &&
           compositor_->snapshot().diagnostic == "enumerated";
  }
  void forget(const QString& id) {
    if (auto* timer = pending_.take(id).timer) timer->deleteLater();
  }
  QString focus(const CompositorWindow& target) {
    const auto& catalog = compositor_->windowCatalog();
    auto command = [&](WindowCommand op) {
      auto* current = catalog.find(target.id);
      return ready() && current && current->app_id == target.app_id &&
             compositor_->commandWindow(target.id, static_cast<int>(op)) ==
                 static_cast<int>(WindowCommandResult::Accepted);
    };
    if (target.activated && !target.minimized) return "AlreadyFocused";
    if (!target.operations.contains(WindowCommand::Activate)) return "Failed";
    if (target.minimized && !command(WindowCommand::Restore)) return "Failed";
    return command(WindowCommand::Activate) ? "FocusAccepted" : "Failed";
  }

 public:
  ApplicationActivationService(CompositorService* compositor, LauncherService* launcher, QObject* parent)
      : QObject(parent), compositor_(compositor), model_(static_cast<LauncherModel*>(launcher->results())) {
    connect(compositor_, &CompositorService::revisionChanged, this, [this] {
      if (!ready()) return;
      for (const auto& id : pending_.keys())
        if (selectWindow(compositor_->windowCatalog(), pending_.value(id).identity)) forget(id);
    });
    QDBusConnection::sessionBus().registerObject(path, this, QDBusConnection::ExportAllSlots);
  }
 public slots:
  QString Activate(const QString& action, const QString& token, const QString& startup) {
    phase("receive");
    const auto mode = modeFor(action);
    if (mode.isEmpty() || token.size() > 512 || startup.size() > 512) return "Failed";
    const auto profile = HoloNight::Config::readShortcuts();
    if (!profile || !profile.value->enabled) return "Failed";
    const auto& p = *profile.value;
    const auto key = action.toStdString();
    if (!p.applications.contains(key) || !p.bindings.contains(key) || p.bindings.at(key).empty() ||
        p.commands.contains(key))
      return "Failed";
    if (!ready() || !model_->allEntriesCount()) return "Unavailable";
    const auto file = QString::fromStdString(p.applications.at(key));
    const DesktopEntry* entry = nullptr;
    for (int i = 0; i < model_->allEntriesCount(); ++i) {
      auto* candidate = model_->allEntryAt(i);
      if (QFileInfo(candidate->desktop_file).fileName() != file) continue;
      if (entry) return "Ambiguous";
      entry = candidate;
    }
    if (!entry || !QFileInfo::exists(entry->desktop_file)) return "Failed";
    const auto target = identity(*entry);
    for (int i = 0; i < model_->allEntriesCount(); ++i) {
      auto* candidate = model_->allEntryAt(i);
      if (candidate == entry) continue;
      auto other = identity(*candidate);
      if (other.rank(target.id) || other.rank(target.wm) || other.rank(target.alias)) return "Ambiguous";
    }
    phase("resolved");
    if (auto* window = selectWindow(compositor_->windowCatalog(), target)) {
      CompositorWindow copy = *window;
      auto result = focus(copy);
      phase("submitted");
      return result;
    }
    if (pending_.contains(target.id)) return "Pending";
    auto* timer = new QTimer(this);
    timer->setSingleShot(true);
    timer->setTimerType(Qt::PreciseTimer);
    pending_.insert(target.id, {target, timer});
    connect(timer, &QTimer::timeout, this, [this, id = target.id] { forget(id); });
    timer->start(15000);
    auto request = message();
    setDelayedReply(true);
    launch_.native = mode == "d";
    launch_.token = token;
    launch_.startup = startup;
    phase("launch");
    launch_.launchDesktop(
        *entry, {}, this,
        [this, request, id = target.id, guard = QPointer<QTimer>(timer)](const QString&, const QString& error) {
          const bool uncertain = error.contains("timed out");
          if (guard && pending_.value(id).timer == guard && !error.isEmpty() && !uncertain) forget(id);
          phase("ack");
          QString result = error.isEmpty() ? "LaunchAccepted" : uncertain ? "Timeout" : "Failed";
          QDBusConnection::sessionBus().send(request.createReply(result));
        });
    return {};
  }
};

// Test harness only. No caller-selected window handles.
class GuestObserver final : public QObject {
  Q_OBJECT
  Q_CLASSINFO("D-Bus Interface", "org.holonight.Guest")
  CompositorService* service_;

 public:
  GuestObserver(CompositorService* service, QObject* parent) : QObject(parent), service_(service) {
    connect(service, &CompositorService::revisionChanged, this, &GuestObserver::snapshot);
    QDBusConnection::sessionBus().registerObject("/Guest", this, QDBusConnection::ExportAllSlots);
    snapshot();
  }
  void snapshot() {
    const auto time = nowNs();
    const auto& s = service_->snapshot();
    QStringList row{QString::number(time), s.diagnostic == "enumerated" && s.connected ? "ready" : "waiting"};
    for (const auto& w : s.workspaces)
      if (w.active) row << "ws" + QString::number(w.stable_order);
    for (const auto& w : s.windows) row << w.app_id + ":" + QString::number(w.activated) + QString::number(w.minimized);
    QFile log("/tmp/catalog");
    if (log.open(QIODevice::Append)) log.write((row.join(' ') + "\n").toUtf8());
  }
 public slots:
  bool Switch() {
    for (const auto& w : service_->snapshot().workspaces)
      if (!w.active) return service_->tryActivateWorkspace(w.id);
    return false;
  }
};
