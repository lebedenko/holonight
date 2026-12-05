// SPDX-License-Identifier: GPL-3.0-or-later
#include "runtime.h"

#include "cleanup.h"
#include "generation.h"

// ...
  bool session = false;
  bool prepared = false;
  bool retired = false;
  bool cleanup_verified = true;
  bool dispatched = false;
  bool active = false;
  int transaction_id = 1;
  const std::atomic_bool* cancelled = nullptr;
  QDeadlineTimer deadline;
  QElapsedTimer elapsed;
  TransportResult result;
  std::function<void()> transaction_started;
  State(QString directory, GenerationLease lease)

// ...
    prepared = true;
  }
  // Keep wire sequencing and completion validation in transaction order.
  // NOLINTNEXTLINE(readability-function-cognitive-complexity)
  void transact(const Request& request, const QByteArray& input, const TransactionCoordinator& coordinate) {
    int sequence = 0;
    dispatched = false;
    if (held && !GenerationAccess::launchAllowed(held)) {
      throw Failure{.status = RuntimeStatus::Unavailable, .message = "owner disabled after cleanup failure"};
    }
    if (transaction_id == INT_MAX) {
