#include "lookup.h"

#include <QCryptographicHash>
#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QSaveFile>
#include <QStandardPaths>

#include <array>
#include <holonight_thumbnails/cache.h>

// ...
}

bool store(const Request& request, const QImage& image, const std::atomic_bool& cancelled, const StageCallback& stage) {
  if (cancelled.load() || !validRequest(request) || image.isNull()) {
    return false;
  }
  const int tier = selectedTier(request);
  if (image.width() > tier || image.height() > tier || image.width() < request.required.width() ||
      image.height() < request.required.height()) {
    return false;
  }
  const auto path = cachePath(request.uri, tier);
  if (!ensureDirectory(QFileInfo(path).absolutePath()) || cancelled.load()) {
    return false;
  }
  QImage tagged = image;
  tagged.setText(QStringLiteral("Thumb::URI"), canonicalUri(request.uri));
  tagged.setText(QStringLiteral("Thumb::MTime"), QString::number(request.modified.toSecsSinceEpoch()));
  tagged.setText(QStringLiteral("Thumb::Size"), QString::number(request.size));
  tagged.setText(QStringLiteral("X-HoloNight::MTimeMsec"), QString::number(request.modified.toMSecsSinceEpoch()));
  tagged.setText(QStringLiteral("X-HoloNight::OrientationPolicy"), QLatin1String(kOrientationPolicy));
  tagged.setText(QStringLiteral("Files::OrientationPolicy"), QLatin1String(kOrientationPolicy));
  tagged.setText(QStringLiteral("Files::Revision"), {});
  if (!request.revision.isEmpty()) {
    tagged.setText(QStringLiteral("Files::Revision"), request.revision);
  }
  if (request.kind == Kind::Svg) {
    tagged.setText(QStringLiteral("X-HoloNight::SvgPolicy"), QLatin1String(kSvgPolicy));
    tagged.setText(QStringLiteral("Files::SvgPolicy"), QLatin1String(kSvgPolicy));
  } else {
    tagged.setText(QStringLiteral("X-HoloNight::SvgPolicy"), {});
    tagged.setText(QStringLiteral("Files::SvgPolicy"), {});
  }
  QSaveFile file(path);
  if (!file.open(QIODevice::WriteOnly)) {
    return false;
  }
  if (!file.setPermissions(QFileDevice::ReadOwner | QFileDevice::WriteOwner)) {
    file.cancelWriting();
    return false;
  }
  if (cancelled.load() || !tagged.save(&file, "PNG")) {
    file.cancelWriting();
    return false;
  }
  if (stage) {
    stage(Stage::BeforeCommit);
  }
  if (cancelled.load()) {
    file.cancelWriting();
    return false;
  }
  if (!file.commit()) {
    return false;
  }
  QFile::setPermissions(path, QFileDevice::ReadOwner | QFileDevice::WriteOwner);
  return true;
}

}  // namespace HolonightThumbnails
