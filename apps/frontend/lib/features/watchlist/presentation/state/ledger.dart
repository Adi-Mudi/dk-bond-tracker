import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';

@immutable
class LedgerView {
  const LedgerView({
    this.rows,
    this.watching = 0,
    this.lowered = 0,
    this.fresh = 0,
    this.next,
    this.groups = const {},
    this.group,
    this.sort = LedgerSort.monthsLeft,
    this.alerts = const [],
    this.failed = false,
    this.loadingMore = false,
    this.undo,
  });

  /// The view that belongs to one page of the engine.
  LedgerView.of(
    LedgerPage page, {
    required this.rows,
    required this.group,
    this.alerts = const [],
    this.undo,
  }) : watching = page.watching,
       lowered = page.lowered,
       fresh = page.fresh,
       next = page.next,
       groups = page.groups,
       sort = page.sort,
       failed = false,
       loadingMore = false;

  /// Null until the list was read once.
  final List<WatchedBond>? rows;
  final int watching;
  final int lowered;

  /// Bonds with new details since the owner last opened them.
  final int fresh;
  final String? next;

  /// How many bonds stand in each group.
  final Map<BondTier, int> groups;

  /// The chosen group; null shows all. Every start of the app begins with all.
  final BondTier? group;
  final LedgerSort sort;
  final List<RatingAlert> alerts;
  final bool failed;
  final bool loadingMore;

  /// The newest dismissed alert that still has time for Undo; the engine does
  /// not know it yet.
  final RatingAlert? undo;

  LedgerView _with({
    List<RatingAlert>? alerts,
    bool? failed,
    bool? loadingMore,
    RatingAlert? Function()? undo,
  }) => LedgerView(
    rows: rows,
    watching: watching,
    lowered: lowered,
    fresh: fresh,
    next: next,
    groups: groups,
    group: group,
    sort: sort,
    alerts: alerts ?? this.alerts,
    failed: failed ?? this.failed,
    loadingMore: loadingMore ?? this.loadingMore,
    undo: undo == null ? this.undo : undo(),
  );
}

class LedgerController extends Notifier<LedgerView> {
  static const undoTime = Duration(seconds: 5);

  var _reading = 0;

  /// What the owner chose since the start; null is the order the engine kept.
  LedgerSort? _sort;

  /// Every dismissed alert with its own time for Undo, the newest last.
  final _waiting = <String, ({RatingAlert alert, Timer end})>{};

  /// All open alerts of the engine, and those the owner dismissed meanwhile.
  List<RatingAlert> _open = const [];
  final _gone = <String>{};

  @override
  LedgerView build() {
    ref.onDispose(() {
      for (final one in _waiting.values) {
        one.end.cancel();
      }
    });
    Future.microtask(read).ignore();
    return const LedgerView();
  }

  WatchlistRepository get _store => ref.read(watchlistRepositoryProvider);

  /// Reads as many rows as were on the screen; the old ones stay until then.
  Future<void> read() async {
    if (!ref.mounted) return;
    await _load(state.group, _sort, shown: state.rows?.length ?? 0);
  }

  /// Shows one group, or all of them.
  Future<void> choose(BondTier? group) => _load(group, _sort);

  /// The next start of the app has the same order.
  Future<void> sortBy(LedgerSort sort) async {
    _sort = sort;
    await _load(state.group, sort);
    try {
      await _store.keepSort(sort);
    } on WatchlistFault {
      // The list is sorted; only the next start does not know it.
    }
  }

  Future<void> _load(
    BondTier? wanted,
    LedgerSort? sort, {
    int shown = 0,
  }) async {
    final turn = ++_reading;
    var group = wanted;
    try {
      var page = await _store.bonds(group: group, sort: sort);
      if (group != null && (page.groups[group] ?? 0) == 0) {
        group = null;
        page = await _store.bonds(sort: sort);
      }
      final rows = [...page.rows];
      while (page.next != null && rows.length < shown) {
        page = await _store.bonds(
          after: page.next,
          group: group,
          sort: page.sort,
        );
        rows.addAll(page.rows);
      }
      final alerts = await _store.alerts();
      if (!ref.mounted || turn != _reading) return;
      _open = alerts;
      _show(LedgerView.of(page, rows: rows, group: group, undo: state.undo));
    } on WatchlistFault {
      if (!ref.mounted || turn != _reading) return;
      state = state._with(failed: true, loadingMore: false);
    }
  }

  void _show(LedgerView view) {
    final alerts = [
      for (final alert in _open)
        if (!_gone.contains(alert.id)) alert,
    ];
    state = view._with(alerts: alerts);
    ref.read(frameProvider.notifier)
      ..alerts(alerts.length)
      ..bonds(view.watching);
  }

  Future<void> more() async {
    final after = state.next;
    if (after == null || state.loadingMore) return;
    final turn = _reading;
    state = state._with(loadingMore: true, failed: false);
    try {
      final page = await _store.bonds(
        after: after,
        group: state.group,
        sort: state.sort,
      );
      if (!ref.mounted || turn != _reading) return;
      state = LedgerView.of(
        page,
        rows: [...?state.rows, ...page.rows],
        group: state.group,
        alerts: state.alerts,
        undo: state.undo,
      );
    } on WatchlistFault {
      if (!ref.mounted || turn != _reading) return;
      state = state._with(failed: true, loadingMore: false);
    }
  }

  void forgetFailure() => state = state._with(failed: false);

  /// Takes the alert away; the engine hears of it after [undoTime].
  void dismiss(RatingAlert alert) {
    final id = alert.id;
    if (_waiting.containsKey(id)) return;
    _gone.add(id);
    _waiting[id] = (alert: alert, end: Timer(undoTime, () => _timeOver(id)));
    _show(state._with(undo: _newest));
  }

  RatingAlert? _newest() => _waiting.values.lastOrNull?.alert;

  /// The newest one comes back; the engine never heard of it. An older one
  /// keeps the rest of its time.
  void undoDismiss() {
    final alert = _newest();
    if (alert == null) return;
    _waiting.remove(alert.id)?.end.cancel();
    _gone.remove(alert.id);
    _show(state._with(undo: _newest));
  }

  void _timeOver(String id) {
    final one = _waiting.remove(id);
    if (one == null) return;
    one.end.cancel();
    state = state._with(undo: _newest);
    _tell(one.alert).ignore();
  }

  /// The page or the app was left: the time of all of them is over.
  void finishDismiss() => _waiting.keys.toList().forEach(_timeOver);

  Future<void> _tell(RatingAlert alert) async {
    final gone = await _store.dismiss(alert.id);
    if (!ref.mounted || gone) return;
    _gone.remove(alert.id);
    _show(state._with(failed: true));
  }
}

final ledgerProvider = NotifierProvider<LedgerController, LedgerView>(
  LedgerController.new,
);

/// One saved bond with everything the websites and the owner said about it.
// The type of a family has no public name.
// ignore: specify_nonobvious_property_types
final savedBondProvider = FutureProvider.autoDispose.family<SavedBond, String>(
  (ref, id) => ref.watch(watchlistRepositoryProvider).bond(id),
  retry: (_, _) => null,
);

/// Details are open: the owner sees the changes, so the list loses its "New".
// The type of a family has no public name.
// ignore: specify_nonobvious_property_types
final changesSeenProvider = FutureProvider.autoDispose.family<void, String>((
  ref,
  id,
) async {
  final ledger = ref.watch(ledgerProvider.notifier);
  final store = ref.watch(watchlistRepositoryProvider);
  try {
    final bond = await ref.watch(savedBondProvider(id).future);
    if (!bond.hasNews) return;
    await store.changesSeen(id);
    await ledger.read();
  } on WatchlistFault {
    // It stays new until the Details are opened again.
  }
}, retry: (_, _) => null);
