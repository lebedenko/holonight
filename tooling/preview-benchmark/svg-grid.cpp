// SPDX-License-Identifier: GPL-3.0-or-later
#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QGuiApplication>
#include <QQuickTextureFactory>
#include <QSocketNotifier>
#include <QThread>
#include <QTimer>

#include <HolonightFileBrowser/preview_quick/thumbnail_provider.h>
#include <cstdio>
#include <memory>
#include <unistd.h>
#include <vector>

struct Measurement {
  qint64 first = -1;
  qint64 full = -1;
  int failures = 0;
};

Measurement measure(ThumbnailProvider& provider, const QStringList& paths, bool cancelOnInput = false) {
  QEventLoop loop;
  QElapsedTimer timer;
  Measurement result;
  int remaining = paths.size();
  std::vector<std::unique_ptr<QQuickImageResponse>> responses;
  timer.start();
  for (const auto& path : paths) {
    auto* response = provider.requestImageResponse(ThumbnailProvider::idFor(path, 320, 0), {});
    responses.emplace_back(response);
    QObject::connect(response, &QQuickImageResponse::finished, &loop, [&, response] {
      const std::unique_ptr<QQuickTextureFactory> texture(response->textureFactory());
      if (texture && !texture->image().isNull()) {
        result.full = timer.nsecsElapsed();
        if (result.first < 0) {
          result.first = result.full;
        }
      } else if (++result.failures == 1) {
        qWarning() << response->errorString();
      }
      if (--remaining == 0) {
        loop.quit();
      }
    });
  }
  QSocketNotifier input(STDIN_FILENO, QSocketNotifier::Read);
  input.setEnabled(cancelOnInput);
  QObject::connect(&input, &QSocketNotifier::activated, &loop, [&] {
    input.setEnabled(false);
    for (const auto& response : responses) {
      response->cancel();
    }
  });
  QTimer::singleShot(60000, &loop, &QEventLoop::quit);
  loop.exec();
  result.failures += remaining;
  return result;
}

int main(int argc, char** argv) {
  QGuiApplication app(argc, argv);
  if (argc != 4 && argc != 5) {
    return 2;
  }
  const QDir fixtures(QString::fromLocal8Bit(argv[1]));
  QStringList paths;
  for (const auto& name : fixtures.entryList({"*.svg"}, QDir::Files, QDir::Name)) {
    paths.append(fixtures.absoluteFilePath(name));
  }
  const QString phase = QString::fromLocal8Bit(argv[3]);
  if (paths.isEmpty()) {
    return 2;
  }
  const HolonightFileBrowser::ImageRuntimeOptions runtime{.directory = QString::fromLocal8Bit(argv[2])};
  if (phase == "refresh") {
    const auto decode = makeGridThumbnailDecoder(runtime);
    const std::atomic_bool cancelled{false};
    int bound = 0;
    while (std::scanf("%d", &bound) == 1 && bound > 0) {
      const auto result = decode({.path = paths.front(), .box_pixels = bound}, cancelled);
      std::printf("%d %d\n", static_cast<int>(result.runtime), !result.image.isNull());
      std::fflush(stdout);
    }
    return 0;
  }
  ThumbnailProvider::Decoder control;
  if (argc == 5 && QByteArrayView(argv[4]) == "render-only") {
    control = [&](const ThumbnailRequest& request, const std::atomic_bool& cancelled) {
      QFile file(request.path);
      if (file.open(QIODevice::ReadOnly)) {
        const HolonightImages::IsolatedClient client(runtime.directory);
        auto rendered = client.rasterizeSvg(file, {.bound = {request.box_pixels, request.box_pixels}}, cancelled);
        if (rendered.result && !rendered.result->image.isNull()) {
          const auto size = rendered.result->image.size();
          return ThumbnailResult{.image = std::move(rendered.result->image), .source_size = size};
        }
      }
      return ThumbnailResult{.error = QStringLiteral("Isolated render failed")};
    };
  }
  auto provider =
      control ? std::make_unique<ThumbnailProvider>(std::move(control)) : std::make_unique<ThumbnailProvider>(runtime);
  if (phase == "memory") {
    const auto warm = measure(*provider, paths);
    if (warm.failures || warm.full < 0) {
      return 1;
    }
  }
  std::fprintf(stderr, "BEGIN %s\n", argv[3]);
  const auto result = measure(*provider, paths, phase == "cancel");
  if (phase == "cancel") {
    QElapsedTimer cleanup;
    cleanup.start();
    while (provider->pendingCount() && cleanup.elapsed() < 6000) {
      QThread::msleep(1);
    }
    if (provider->pendingCount()) {
      return 2;
    }
  }
  std::fprintf(stderr, "END %s %lld %lld %d %d\n", argv[3], result.first, result.full, result.failures,
               provider->maxThreadCount());
  return result.failures || result.full < 0;
}
