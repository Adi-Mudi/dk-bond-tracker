import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/router/app_router.dart';

/// What Watchlist shows: its first page, or one of the two tabs that come with "+".
enum WatchlistView { first, form, ledger }

class WatchlistViewController extends Notifier<WatchlistView> {
  @override
  WatchlistView build() => WatchlistView.first;

  void show(WatchlistView view) => state = view;
}

final watchlistViewProvider =
    NotifierProvider<WatchlistViewController, WatchlistView>(
      WatchlistViewController.new,
    );

class WatchlistAddBond implements AddBond {
  const WatchlistAddBond();

  void _show(WidgetRef ref, WatchlistView view) =>
      ref.read(watchlistViewProvider.notifier).show(view);

  @override
  void open(WidgetRef ref) => _show(ref, WatchlistView.form);

  @override
  void close(WidgetRef ref) => _show(ref, WatchlistView.first);

  @override
  bool back(WidgetRef ref) {
    final view = ref.read(watchlistViewProvider);
    if (view == WatchlistView.first) return false;
    _show(
      ref,
      view == WatchlistView.form ? WatchlistView.ledger : WatchlistView.first,
    );
    return true;
  }

  @override
  bool isOpen(WidgetRef ref) =>
      ref.watch(watchlistViewProvider) != WatchlistView.first;
}
