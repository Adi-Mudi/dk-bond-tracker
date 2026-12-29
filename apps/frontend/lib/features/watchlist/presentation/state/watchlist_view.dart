import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/features/watchlist/presentation/state/own_values.dart';

/// What Watchlist shows: its first page, one of the two tabs that come with
/// "+", or one saved bond.
enum WatchlistView { first, form, ledger, details, edit }

@immutable
class WatchlistPlace {
  const WatchlistPlace(
    this.view, {
    this.bondId,
    this.from = WatchlistView.first,
    this.saved = false,
  });

  final WatchlistView view;

  /// The bond of Details and of Edit target.
  final String? bondId;

  /// Where Details goes back to.
  final WatchlistView from;

  /// A bond was saved just now; the ledger says it in green.
  final bool saved;

  bool get isLedger =>
      view == WatchlistView.first || view == WatchlistView.ledger;
}

class WatchlistPlaceController extends Notifier<WatchlistPlace> {
  static const savedTime = Duration(seconds: 5);

  Timer? _savedEnd;

  @override
  WatchlistPlace build() {
    ref.onDispose(() => _savedEnd?.cancel());
    return const WatchlistPlace(WatchlistView.first);
  }

  void show(WatchlistView view) => state = WatchlistPlace(view);

  void saved() {
    state = const WatchlistPlace(WatchlistView.ledger, saved: true);
    _savedEnd?.cancel();
    _savedEnd = Timer(savedTime, forgetSaved);
  }

  /// The green line goes away by itself, and at a Sync.
  void forgetSaved() {
    _savedEnd?.cancel();
    if (state.saved) show(state.view);
  }

  void details(String bondId) => state = WatchlistPlace(
    WatchlistView.details,
    bondId: bondId,
    from: state.isLedger ? state.view : state.from,
  );

  void edit() => state = WatchlistPlace(
    WatchlistView.edit,
    bondId: state.bondId,
    from: state.from,
  );

  /// Fill in: straight to the form of a saved bond.
  void fill(String bondId) {
    details(bondId);
    edit();
  }

  /// One step back; false when only the first page is left.
  bool back() {
    switch (state.view) {
      case WatchlistView.first:
        return false;
      case WatchlistView.form:
        show(WatchlistView.ledger);
      case WatchlistView.ledger:
        show(WatchlistView.first);
      case WatchlistView.details:
        show(state.from);
      case WatchlistView.edit:
        details(state.bondId!);
    }
    return true;
  }
}

final watchlistPlaceProvider =
    NotifierProvider<WatchlistPlaceController, WatchlistPlace>(
      WatchlistPlaceController.new,
    );

class WatchlistAddBond implements AddBond {
  const WatchlistAddBond();

  WatchlistPlaceController _place(WidgetRef ref) =>
      ref.read(watchlistPlaceProvider.notifier);

  @override
  void open(WidgetRef ref) => _place(ref).show(WatchlistView.form);

  @override
  void close(WidgetRef ref) => _place(ref).show(WatchlistView.first);

  @override
  bool back(WidgetRef ref) {
    if (ref.read(watchlistPlaceProvider).view == WatchlistView.form &&
        ref.read(ownValuesProvider).open != null) {
      ref.read(ownValuesProvider.notifier).leave();
      return true;
    }
    return _place(ref).back();
  }

  @override
  bool isOpen(WidgetRef ref) => !ref.watch(watchlistPlaceProvider).isLedger;
}
