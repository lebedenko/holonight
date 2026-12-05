#include "session_pool.h"

#include <QDir>

// ...
// The value type that crosses the worker->UI queued connection. Only PreviewService's own
// dispatch()/applyResult() (and the free runPreviewJob() worker function below) ever touch one.
struct PreviewResult {
  HolonightImages::RuntimeStatus runtime = HolonightImages::RuntimeStatus::Success;
  QString diagnostic;
  quint64 generation = 0;
  bool final = true;
  bool deferred = false;
  QString mime_type;
  QString mime_type_description;
  // MIME used only for Quick Look gating: the sniffed type, or an extension-only guess when the file

// ...
      stage(ThumbnailService::Stage::OriginalDecode);
    }
    selected = transaction.decodeSource({.limits = kPreviewImageLimits, .bound = bound});
    decodedSource = true;
    if (stage) {
      stage(ThumbnailService::Stage::OriginalDecoded);
    }
    return selected;
  };
  const auto reply = [&]() -> HolonightImages::SessionResult<HolonightImages::DecodeResult> {
    if (session) {
      return session->sourceTransaction(file, kPreviewImageLimits, *cancel, coordinate);
    }
    auto client =
        generation ? HolonightImages::IsolatedClient(generation) : HolonightImages::IsolatedClient(options.directory);
    auto oneShot = client.sourceTransaction(file, kPreviewImageLimits, *cancel, coordinate);
    return {.runtime = oneShot.runtime, .result = std::move(oneShot.result), .diagnostic = oneShot.diagnostic};
  }();
  result.runtime = reply.runtime;
  result.diagnostic = reply.diagnostic;
  if (reply.runtime != HolonightImages::RuntimeStatus::Success || !reply.result) {
    return result;
  }
  const auto& inspection = reply.result->inspection;
  result.raster_outcome = reply.result->outcome;
  result.source_pixel_size = inspection.orientedSize;
  result.document_size = inspection.orientedSize;
  result.image = reply.result->image;
  if (cancel->load() || result.image.isNull()) {
    return result;
  }
  if (decodedSource && tier && result.raster_outcome == HolonightImages::Outcome::Success &&
      unchangedSource(file, identity)) {
    ThumbnailService::storeRaster(file, path, identity, *tier, needed, result.image, *cancel, stage, nativePath);
  }
  if (cancel->load()) {
    return result;
  }
  const auto image = result.image;
  result.final = false;
  if (cancel->load()) {
    return result;
  }
  publish(result);
  result.final = true;
  result.image = {};  // EXIF completion updates metadata without replacing pixels.
  if (cancel->load()) {
    return result;
  }
  if (result.mime_type == QLatin1String("image/jpeg") || result.mime_type == QLatin1String("image/png")) {
    result.exif = ExifReader::format(inspection.metadata);

// ...
PreviewResult runPreviewJob(const QString& path, const QByteArray& nativePath, quint64 generation,
                            const std::shared_ptr<std::atomic_bool>& cancel, QSize requestedSize,
                            PreviewWorkerCache& cache, const std::function<void(const PreviewResult&)>& publish,
                            const std::function<void()>& beforeFullDecode, const ThumbnailService::StageCallback& stage,
                            const ImageRuntimeOptions& options, bool textOnly = false,
                            const std::function<void()>& memoryCheckpoint = {},
                            const std::function<bool(QFile&, const QString&, const PreviewResult&)>& defer = {}) {
  PreviewResult result;
  result.generation = generation;
  if (cancel->load()) {
    return result;
  }
  if (!HolonightFileBrowser::absoluteNativePath(nativePath)) {
    result.error = {.kind = PreviewService::PreviewErrorKind::IoFailure,
                    .message = QObject::tr("Preview path must be an absolute local path")};
    return result;
  }

// ...
    : PreviewService(HolonightFileBrowser::defaultImageRuntimeOptions(), parent) {}

PreviewService::PreviewService(ImageRuntimeOptions options, QObject* parent)
    : QObject(parent),
      runtime_options_(std::move(options)),
      worker_(new QObject),
      cache_(std::make_shared<PreviewWorkerCache>()) {
  worker_->moveToThread(&thread_);
  connect(&thread_, &QThread::finished, worker_, &QObject::deleteLater);
  connect(&thread_, &QThread::finished, this, &PreviewService::shutdownFinished);
  timeout_timer_.setSingleShot(true);
  connect(&timeout_timer_, &QTimer::timeout, this, [this] {

// ...

void PreviewService::startJob() {
  if (!pending_job_ || stopping_) {
    return;
  }
  pending_job_ = false;
  active_job_ = true;
  const auto generation = generation_;
  const auto cancel = cancellation_;
  const auto path = path_;
  const auto nativePath = native_path_;
  const auto size = requested_size_.isValid() && !requested_size_.isEmpty() ? requested_size_ : QSize(1024, 1024);
  dispatched_size_ = ThumbnailService::requiredSize(document_size_, size, image_kind_);
  const auto beforeDispatch = before_dispatch_for_test_;
  const auto stage = thumbnail_stage_for_test_;
  const auto beforeFull = before_full_decode_for_test_;
  const auto memoryCheckpoint = memory_lookup_for_test_;
  const auto options = runtime_options_;
  QMetaObject::invokeMethod(
      worker_,
      [this, path, nativePath, generation, cancel, size, beforeDispatch, beforeFull, stage, options, memoryCheckpoint] {
        const auto publish = [this](const PreviewResult& result) {
          QMetaObject::invokeMethod(this, [this, result] { applyResult(result); }, Qt::QueuedConnection);
        };
        if (!cancel->load() && beforeDispatch) {
          beforeDispatch();

// ...
          const auto transferred = std::shared_ptr<int>(new int(descriptor), [](const int* value) {
            ::close(*value);
            delete value;
          });
          const auto failure = [publish, initial, cancel](HolonightImages::RuntimeStatus status,
                                                          const QString& diagnostic) mutable {
            if (cancel->load()) {
              return;
            }
            auto failed = initial;
            failed.runtime = status;
            failed.diagnostic = diagnostic;
            qWarning() << "Preview runtime failure" << static_cast<int>(status) << diagnostic;
            publish(failed);
          };
          sessions_->submit(makeRasterJob(*cache_, path, nativePath, cancel, size, publish, beforeFull, stage, options,
                                          identity, initial, transferred),
                            cancel, failure);
          return true;
        };
        auto result = runPreviewJob(path, nativePath, generation, cancel, size, *cache_, publish, beforeFull, stage,
                                    options, false, memoryCheckpoint, defer);
        if (result.runtime != HolonightImages::RuntimeStatus::Success &&
            result.runtime != HolonightImages::RuntimeStatus::Cancelled) {
          qWarning() << "Preview runtime failure" << static_cast<int>(result.runtime) << result.diagnostic;
        }
        if (!cancel->load() && !result.deferred) {
          publish(result);
        }

// ...
  busy_ = !result.final;
  mime_type_ = result.mime_type;
  mime_type_description_ = result.mime_type_description;
  gate_mime_ = result.gate_mime;
  if (!result.image.isNull() && (display_image_.isNull() || (result.image.width() >= display_image_.width() &&
                                                             result.image.height() >= display_image_.height()))) {
    display_image_ = result.image;
  }
  source_pixel_size_ = result.source_pixel_size;
  document_size_ = result.document_size;
  image_kind_ = result.image_kind;
  exif_ = result.exif;
  if (result.runtime != HolonightImages::RuntimeStatus::Success) {
    error_ = runtimeError(result.runtime);
  } else {
    error_ = result.raster_outcome ? rasterError(*result.raster_outcome) : result.error;
  }
  quick_look_error_ = error_;
  if (result.final && quick_look_active_) {
    if (quickLookEligibility() == QuickLookEligibility::Unsupported && error_.kind == PreviewErrorKind::None) {
      quick_look_error_ = {.kind = PreviewErrorKind::Unsupported, .message = tr("No preview available")};
    }
    dispatchText();
  }
  notifyChanged();
  if (result.final && mime_type_.startsWith(QStringLiteral("image/")) && !display_image_.isNull()) {
    resize_debounce_timer_.start(kResizeDebounceMs);
  }
}
