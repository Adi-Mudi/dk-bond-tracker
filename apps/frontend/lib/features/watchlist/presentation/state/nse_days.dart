import 'dart:async';

import 'package:app/core/utils/state.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';

/// Whether NSE stayed silent at the last Sync, and of which day the liquidity
/// is. Asks the engine on the phone only, never a website.
class NseDaysController extends Store<NseDays> {
  static const pause = Duration(seconds: 10);

  Timer? _again;

  @override
  NseDays build() {
    ref.onDispose(() => _again?.cancel());
    Future.microtask(look).ignore();
    return (reading: false, silent: false, latest: null);
  }

  /// Looks now, and again while a reading runs.
  Future<void> look() async {
    if (!ref.mounted) return;
    _again?.cancel();
    try {
      final now = await ref.read(watchlistRepositoryProvider).nseDays();
      if (!ref.mounted) return;
      state = now;
      _again?.cancel();
      if (now.reading) _again = Timer(pause, () => look().ignore());
    } on WatchlistFault {
      if (!ref.mounted || !state.reading) return;
      _again = Timer(pause, () => look().ignore());
    }
  }
}

final nseDaysProvider = StoreProvider<NseDaysController, NseDays>(
  NseDaysController.new,
);
