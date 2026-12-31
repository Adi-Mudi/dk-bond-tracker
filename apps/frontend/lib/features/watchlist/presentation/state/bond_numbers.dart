import 'dart:async';

import 'package:app/core/utils/state.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/presentation/state/india_day.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';
import 'package:app/features/watchlist/presentation/state/nse_days.dart';

/// Months left and payments for the values that stand in the form.
final payoutPlanProvider = loadedFor<PayoutPlan, PlanQuestion>((ref, question) {
  // A new day changes the days that are left.
  ref.watch(indiaDayProvider);
  return ref.watch(watchlistRepositoryProvider).plan(question);
});

/// The stored NSE days of one bond. While a reading that the owner started
/// runs, the box looks again; this never asks a website.
class LiquidityController extends LoadingStore<Liquidity> {
  LiquidityController(this.isin);

  static const pause = Duration(seconds: 10);

  final String isin;
  Timer? _again;

  @override
  Future<Liquidity> build() async {
    ref.onDispose(() => _again?.cancel());
    final now = await ref.watch(watchlistRepositoryProvider).liquidity(isin);
    if (ref.mounted && now.reading) _again = Timer(pause, _look);
    return now;
  }

  Future<void> _look() async {
    try {
      final now = await ref.read(watchlistRepositoryProvider).liquidity(isin);
      if (!ref.mounted) return;
      state = LoadedValue(now);
      if (now.reading) {
        _again = Timer(pause, _look);
      } else {
        // The cards show the grade too, and NSE may have answered.
        ref.read(nseDaysProvider.notifier).look().ignore();
        await ref.read(ledgerProvider.notifier).read();
      }
    } on WatchlistFault {
      return;
    }
  }
}

final liquidityProvider = storeFor<LiquidityController, Liquidity, String>(
  LiquidityController.new,
);
