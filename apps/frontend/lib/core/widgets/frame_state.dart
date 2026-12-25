import 'package:flutter/foundation.dart';

enum SyncStatus { idle, running, failed }

enum SyncAge { never, fresh, old, veryOld }

/// What the top bar shows. Features fill it in; the frame only draws it.
@immutable
class FrameState {
  const FrameState({
    this.sync = SyncStatus.idle,
    this.sinceSync,
    this.amountsHidden = true,
    this.unreadAlerts = 0,
    this.danger = false,
  });

  static const oldAfter = Duration(hours: 1);
  static const veryOldAfter = Duration(hours: 12);

  final SyncStatus sync;
  final Duration? sinceSync;
  final bool amountsHidden;
  final int unreadAlerts;
  final bool danger;

  SyncAge get age => switch (sinceSync) {
    null => SyncAge.never,
    final time when time >= veryOldAfter => SyncAge.veryOld,
    final time when time >= oldAfter => SyncAge.old,
    _ => SyncAge.fresh,
  };
}
