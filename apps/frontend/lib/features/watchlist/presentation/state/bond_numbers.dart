import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/presentation/state/india_day.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';

/// Months left and payments for the values that stand in the form.
// The type of a family has no public name.
// ignore: specify_nonobvious_property_types
final payoutPlanProvider = FutureProvider.autoDispose
    .family<PayoutPlan, PlanQuestion>((ref, question) {
      // A new day changes the days that are left.
      ref.watch(indiaDayProvider);
      return ref.watch(watchlistRepositoryProvider).plan(question);
    }, retry: (_, _) => null);

/// The stored NSE days of one bond. While a reading that the owner started
/// runs, the box looks again; this never asks a website.
class LiquidityController extends AsyncNotifier<Liquidity> {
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
      state = AsyncData(now);
      if (now.reading) {
        _again = Timer(pause, _look);
      } else {
        // The cards show the grade too.
        await ref.read(ledgerProvider.notifier).read();
      }
    } on WatchlistFault {
      return;
    }
  }
}

// The type of a family has no public name.
// ignore: specify_nonobvious_property_types
final liquidityProvider = AsyncNotifierProvider.autoDispose
    .family<LiquidityController, Liquidity, String>(
      LiquidityController.new,
      retry: (_, _) => null,
    );
