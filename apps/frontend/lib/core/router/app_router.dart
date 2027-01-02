import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/l10n/app_localizations.dart';

/// Addresses of the pages. The first four are the bottom menu, the others are behind "More".
abstract final class AppRoute {
  static const portfolio = '/portfolio';
  static const watchlist = '/watchlist';
  static const goals = '/goals';
  static const menu = ['/dashboard', portfolio, watchlist, goals];
  static const search = '/search';
  static const settings = '/settings';
  static const more = ['/alerts', search, settings, '/about'];
}

/// The router of the app, for main.dart: only this file knows its library.
typedef AppRouter = GoRouter;

/// What the top bar shows. Amounts are hidden until the stored choice of the eye is known.
class FrameController extends Store<FrameState> {
  @override
  FrameState build() => const FrameState();

  void toggleAmounts() =>
      state = state.copyWith(amountsHidden: !state.amountsHidden);

  void hideAmounts({required bool hidden}) =>
      state = state.copyWith(amountsHidden: hidden);

  void synced(SyncStatus status, {Duration? since}) =>
      state = state.copyWith(sync: status, sinceSync: since);

  void bonds(int saved) => state = state.copyWith(bondsSaved: saved > 0);

  void alerts(int unread) =>
      state = state.copyWith(unreadAlerts: unread, danger: unread > 0);
}

final frameProvider = StoreProvider<FrameController, FrameState>(
  FrameController.new,
);

/// The add form of Watchlist or Goals, as the menu, "+" and Back see it.
abstract interface class AddBond {
  void open(StateReader ref);
  void close(StateReader ref);

  /// One step back; false when only the first page is left.
  bool back(StateReader ref);
  bool isOpen(StateReader ref);
}

/// The places inside the Portfolio, as the menu and "+" see them.
abstract interface class TabPlace {
  void toStart(StateReader ref);
  bool hasAdd(StateReader ref);
}

/// The eye of the top bar, with a memory.
abstract interface class Eye {
  /// Brings the stored choice in when the app starts.
  void follow(StateReader ref);
  void tap(StateReader ref);
}

/// The Sync of the top bar, on every page.
abstract interface class SyncAction {
  void start(StateReader ref);

  /// Keeps the sign, the age and the number of alerts right while the app runs.
  void follow(StateReader ref);
}

/// Every item of the bottom menu keeps its own pages. Back goes to Dashboard first, then closes the app.
GoRouter createRouter(
  Map<String, WidgetBuilder> pages, {
  AddBond? addBond,
  AddBond? addGoal,
  TabPlace? portfolio,
  SyncAction? sync,
  Eye? eye,
}) => GoRouter(
  initialLocation: AppRoute.menu.first,
  // An unknown address opens the first page instead of an error page.
  onException: (context, state, router) => router.go(AppRoute.menu.first),
  routes: [
    StatefulShellRoute.indexedStack(
      builder: (context, state, shell) => _Frame(
        shell,
        addBond: addBond,
        addGoal: addGoal,
        portfolio: portfolio,
        sync: sync,
        eye: eye,
      ),
      branches: [
        for (final path in AppRoute.menu)
          StatefulShellBranch(routes: [_page(path, pages)]),
        StatefulShellBranch(
          routes: [for (final path in AppRoute.more) _page(path, pages)],
        ),
      ],
    ),
  ],
);

GoRoute _page(String path, Map<String, WidgetBuilder> pages) =>
    GoRoute(path: path, builder: (context, state) => pages[path]!(context));

class _Frame extends ReadingWidget {
  const _Frame(
    this.shell, {
    required this.addBond,
    required this.addGoal,
    required this.portfolio,
    required this.sync,
    required this.eye,
  });

  final StatefulNavigationShell shell;
  final AddBond? addBond;
  final AddBond? addGoal;
  final TabPlace? portfolio;
  final SyncAction? sync;
  final Eye? eye;

  /// The open item of the menu; null on a page behind "More".
  String? get _open => AppRoute.menu.elementAtOrNull(shell.currentIndex);

  Future<void> _select(BuildContext context, StateReader ref, int item) async {
    if (item < AppRoute.menu.length) {
      final path = AppRoute.menu[item];
      // The Watchlist opens with its list; Portfolio and Goals remember their
      // page until their own item is tapped again.
      if (path == AppRoute.watchlist) addBond?.close(ref);
      if (path == _open && path == AppRoute.portfolio) portfolio?.toStart(ref);
      if (path == _open && path == AppRoute.goals) addGoal?.close(ref);
      // A tap on the open item goes back to its first page.
      shell.goBranch(item, initialLocation: item == shell.currentIndex);
      return;
    }
    final row = await showMoreSheet(context);
    if (row != null && context.mounted) context.go(AppRoute.more[row]);
  }

  /// "+" opens the goal form on Goals, and the add form of Watchlist elsewhere.
  void _add(StateReader ref) {
    if (_open == AppRoute.goals) {
      addGoal?.open(ref);
      return;
    }
    addBond?.open(ref);
    shell.goBranch(AppRoute.menu.indexOf(AppRoute.watchlist));
  }

  void _back(StateReader ref) {
    final form = switch (_open) {
      AppRoute.watchlist => addBond,
      AppRoute.goals => addGoal,
      _ => null,
    };
    if (!(form?.back(ref) ?? false)) shell.goBranch(0);
  }

  bool _hasAdd(StateReader ref) => switch (_open) {
    null => false,
    AppRoute.portfolio => portfolio?.hasAdd(ref) ?? true,
    AppRoute.watchlist => !(addBond?.isOpen(ref) ?? false),
    AppRoute.goals => !(addGoal?.isOpen(ref) ?? false),
    _ => true,
  };

  @override
  Widget build(BuildContext context, StateReader ref) {
    sync?.follow(ref);
    eye?.follow(ref);
    return _shown(context, ref);
  }

  Widget _shown(BuildContext context, StateReader ref) => PopScope(
    canPop: shell.currentIndex == 0,
    onPopInvokedWithResult: (didPop, _) {
      if (!didPop) _back(ref);
    },
    child: AppFrame(
      state: ref.watch(frameProvider),
      selected: shell.currentIndex,
      onSelect: (item) => _select(context, ref, item),
      onToggleAmounts: () => switch (eye) {
        final eye? => eye.tap(ref),
        null => ref.read(frameProvider.notifier).toggleAmounts(),
      },
      onAlerts: () => context.go(AppRoute.more.first),
      onSearch: () => context.go(AppRoute.search),
      onSync: sync == null ? null : () => sync!.start(ref),
      onAdd: _hasAdd(ref) ? () => _add(ref) : null,
      addName: _open == AppRoute.goals
          ? AppLocalizations.of(context).goalNew
          : null,
      child: shell,
    ),
  );
}
