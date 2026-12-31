import 'dart:async';

import 'package:flutter/foundation.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/frame_state.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/presentation/state/bond_numbers.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';
import 'package:app/features/watchlist/presentation/state/nse_days.dart';
import 'package:app/features/watchlist/presentation/state/watchlist_view.dart';

@immutable
class SyncView {
  const SyncView({
    this.running = false,
    this.failure,
    this.dismissed = false,
    this.left = 0,
  });

  final bool running;

  /// Why the last Sync failed; it stays until a Sync works.
  final SyncFailed? failure;

  /// The owner closed the red box; the red sign stays.
  final bool dismissed;

  /// Seconds until the next Sync; 0 when Sync can be tapped.
  final int left;
}

class SyncController extends Store<SyncView> {
  Timer? _minute;
  Timer? _second;
  DateTime? _last;

  @override
  SyncView build() {
    ref.onDispose(() {
      _minute?.cancel();
      _second?.cancel();
    });
    Future.microtask(_readLast).ignore();
    return const SyncView();
  }

  WatchlistRepository get _store => ref.read(watchlistRepositoryProvider);

  Future<void> _readLast() async {
    if (!ref.mounted) return;
    try {
      final last = await _store.lastSync();
      if (!ref.mounted || state.running) return;
      _last = last.at;
      if (last.failure case final failure?) {
        _fail(failure);
      } else if (last.at != null) {
        _showAge(SyncStatus.idle);
      }
    } on WatchlistFault {
      return;
    }
  }

  void _fail(SyncFailed failure) {
    _showAge(SyncStatus.failed);
    _wait(failure.wait, failure);
  }

  /// The age in the top bar grows while the app is open.
  void _showAge(SyncStatus status) {
    final last = _last;
    final since = last == null
        ? null
        : ref.read(nowProvider)().difference(last);
    ref
        .read(frameProvider.notifier)
        .synced(
          status,
          since: since == null || !since.isNegative ? since : Duration.zero,
        );
    _minute?.cancel();
    if (last == null) return;
    _minute = Timer.periodic(
      const Duration(minutes: 1),
      (_) => _showAge(status),
    );
  }

  Future<void> start() async {
    if (state.running || state.left > 0) return;
    final before = state.failure;
    ref.read(watchlistPlaceProvider.notifier).forgetSaved();
    _second?.cancel();
    state = const SyncView(running: true);
    _showAge(SyncStatus.running);
    final outcome = await _store.sync();
    if (!ref.mounted) return;
    switch (outcome) {
      case SyncDone(:final at):
        _last = at;
        state = const SyncView();
        _showAge(SyncStatus.idle);
      case SyncTooEarly(:final seconds):
        // Too early after a Sync that failed is still a failed Sync.
        _showAge(before == null ? SyncStatus.idle : SyncStatus.failed);
        _wait(seconds, before);
        return;
      case SyncFailed():
        _fail(outcome);
    }
    ref
      ..invalidate(savedBondProvider)
      ..invalidate(liquidityProvider);
    ref.read(nseDaysProvider.notifier).look().ignore();
    await ref.read(ledgerProvider.notifier).read();
  }

  void _wait(int seconds, SyncFailed? failure) {
    _second?.cancel();
    state = SyncView(failure: failure, left: seconds);
    if (seconds <= 0) return;
    _second = Timer.periodic(const Duration(seconds: 1), (timer) {
      state = SyncView(
        failure: state.failure,
        dismissed: state.dismissed,
        left: state.left - 1,
      );
      if (state.left <= 0) timer.cancel();
    });
  }

  void dismiss() => state = SyncView(
    running: state.running,
    failure: state.failure,
    dismissed: true,
    left: state.left,
  );
}

final syncProvider = StoreProvider<SyncController, SyncView>(
  SyncController.new,
);

class WatchlistSync implements SyncAction {
  const WatchlistSync();

  @override
  void start(StateReader ref) =>
      ref.read(syncProvider.notifier).start().ignore();

  @override
  void follow(StateReader ref) => ref
    ..listen(syncProvider, (_, _) {})
    ..listen(ledgerProvider, (_, _) {});
}
