import 'package:flutter/foundation.dart';

enum SyncStatus { idle, running, failed }

/// What the top bar shows. Features fill it in; the frame only draws it.
@immutable
class FrameState {
  const FrameState({
    this.sync = SyncStatus.idle,
    this.lastFetched,
    this.amountsHidden = true,
    this.unreadAlerts = 0,
  });

  final SyncStatus sync;

  /// Words such as "2h ago"; null before the first fetch.
  final String? lastFetched;
  final bool amountsHidden;
  final int unreadAlerts;
}
