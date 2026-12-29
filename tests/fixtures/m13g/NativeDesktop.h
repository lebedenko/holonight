// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "mime/MimeService.h"

#include <QEventLoop>
#include <QFile>
#include <QStandardPaths>

namespace {
// The scanner has already decoded desktop string escapes. Parse Exec quoting
// and fields together so substituted text is never parsed a second time.
QStringList expandExec(const QString& line, const DesktopEntry* entry) {
  QStringList argv;
  bool input = false;
  for (qsizetype i = 0; i < line.size();) {
    if (line[i].isSpace()) {
      ++i;
      continue;
    }
    const bool quoted = line[i] == '"';
    if (quoted) ++i;
    QString word;
    bool icon = false;
    while (i < line.size() && (quoted ? line[i] != '"' : !line[i].isSpace())) {
      const auto ch = line[i++];
      if (ch == '\\' && quoted) {
        if (i == line.size() || !QStringLiteral("\"\\$\x60").contains(line[i])) return {};
        word += line[i++];
      } else if (ch == '%' && entry) {
        if (i == line.size()) return {};
        auto code = line[i++];
        if (code == '%') {
          word += '%';
          continue;
        }
        if (quoted || argv.isEmpty()) return {};
        if (QStringLiteral("fFuU").contains(code)) {
          if (input) return {};
          input = true;
        }
        if (QStringLiteral("iFU").contains(code) && (!word.isEmpty() || (i < line.size() && !line[i].isSpace())))
          return {};
        if (code == 'c')
          word += entry->name;
        else if (code == 'k')
          word += entry->desktop_file;
        else if (code == 'i')
          icon = true;
        else if (!QStringLiteral("fFuUdDnNvm").contains(code))
          return {};
      } else {
        if (!quoted && QStringLiteral("\"'\\><~|&;$*?#()\x60").contains(ch)) return {};
        word += ch;
      }
    }
    if (quoted && (i == line.size() || (++i < line.size() && !line[i].isSpace()))) return {};
    if (argv.isEmpty() && (word.isEmpty() || word.contains('='))) return {};
    if (icon && !entry->icon.isEmpty()) argv << "--icon" << entry->icon;
    if (quoted || !word.isEmpty()) argv << word;
  }
  return argv;
}

QString executable(const QString& name, const QStringList& paths) {
  if (!QDir::isAbsolutePath(name) && (paths.isEmpty() || name.contains('/'))) return {};
  return QStandardPaths::findExecutable(name, paths);
}

QString terminalFlag(const QString& path) {
  QFile file(path);
  if (!file.open(QIODevice::ReadOnly)) return {};
  bool main = false;
  while (!file.atEnd()) {
    const auto line = QString::fromUtf8(file.readLine()).trimmed();
    if (line.startsWith('[')) main = line == "[Desktop Entry]";
    if (main && line.section('=', 0, 0).trimmed() == "X-TerminalArgExec") return desktopEntryValue(line);
  }
  return "-e";
}

QStringList terminalPrefix(const QStringList& paths, const QString& preference, const QString& program) {
  QEventLoop loop;
  QString id;
  MimeService::queryDefaultTerminal([&](QString value) {
    id = value.trimmed();
    loop.quit();
  });
  loop.exec();
  QStringList wrapper;
  QString flag = "-e";
  if (!id.isEmpty()) {
    for (const auto& term : DesktopEntryScanner().scanForDefaultApps()) {
      if (QFileInfo(term.desktop_file).fileName() != id) continue;
      if (term.terminal) return {};
      wrapper = expandExec(term.exec, &term);
      flag = terminalFlag(term.desktop_file);
      if (wrapper.isEmpty() || flag.isEmpty() || flag.contains(QRegularExpression("\\s"))) return {};
      break;
    }
  }
  if (wrapper.isEmpty() || executable(wrapper.first(), paths).isEmpty()) {
    wrapper = expandExec(preference, nullptr);
    // The compatibility script execs TERMINAL when present. It cannot
    // recover from a malformed or missing preferred program.
    if (preference.isEmpty()) wrapper = {"lab-sensible-terminal"};
    if (wrapper.isEmpty()) return {};
    flag = "-e";
  }
  wrapper[0] = executable(wrapper.first(), paths);
  if (wrapper.first().isEmpty() || QFileInfo(wrapper.first()) == QFileInfo(program) ||
      QFileInfo(wrapper.first()) == QFileInfo(QCoreApplication::applicationFilePath()))
    return {};
  if (!preference.isEmpty() &&
      QFileInfo(QFileInfo(wrapper.first()).canonicalFilePath()).fileName() == "lab-sensible-terminal") {
    const auto preferred = expandExec(preference, nullptr);
    if (preferred.isEmpty()) return {};
    const auto target = executable(preferred.first(), paths);
    if (target.isEmpty() || QFileInfo(target) == QFileInfo(wrapper.first()) || QFileInfo(target) == QFileInfo(program))
      return {};
  }
  return wrapper << flag;
}
}  // namespace
