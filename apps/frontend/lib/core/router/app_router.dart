import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'package:app/core/widgets/app_frame.dart';

/// Addresses of the pages. The first four are the bottom menu, the others are behind "More".
abstract final class AppRoute {
  static const watchlist = '/watchlist';
  static const menu = ['/dashboard', '/portfolio', watchlist, '/goals'];
  static const search = '/search';
  static const more = ['/alerts', search, '/settings', '/about'];
}

/// What the top bar shows. Amounts are hidden at every start until the eye is tapped.
class FrameController extends Notifier<FrameState> {
  @override
  FrameState build() => const FrameState();

  void toggleAmounts() =>
      state = state.copyWith(amountsHidden: !state.amountsHidden);

  void synced(SyncStatus status, {Duration? since}) =>
      state = state.copyWith(sync: status, sinceSync: since);

  void bonds(int saved) => state = state.copyWith(bondsSaved: saved > 0);

  void alerts(int unread) =>
      state = state.copyWith(unreadAlerts: unread, danger: unread > 0);
}

final frameProvider = NotifierProvider<FrameController, FrameState>(
  FrameController.new,
);

/// The add form of Watchlist, as the menu, "+" and Back see it.
abstract interface class AddBond {
  void open(WidgetRef ref);
  void close(WidgetRef ref);

  /// One step back; false when only the first page is left.
  bool back(WidgetRef ref);
  bool isOpen(WidgetRef ref);
}

/// The Sync of the top bar, on every page.
abstract interface class SyncAction {
  void start(WidgetRef ref);

  /// Keeps the sign, the age and the number of alerts right while the app runs.
  void follow(WidgetRef ref);
}

/// Every item of the bottom menu keeps its own pages. Back goes to Dashboard first, then closes the app.
GoRouter createRouter(
  Map<String, WidgetBuilder> pages, {
  AddBond? addBond,
  SyncAction? sync,
}) => GoRouter(
  initialLocation: AppRoute.menu.first,
  // An unknown address opens the first page instead of an error page.
  onException: (context, state, router) => router.go(AppRoute.menu.first),
  routes: [
    StatefulShellRoute.indexedStack(
      builder: (context, state, shell) => _Frame(shell, addBond, sync),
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

class _Frame extends ConsumerWidget {
  const _Frame(this.shell, this.addBond, this.sync);

  static final _watchlist = AppRoute.menu.indexOf(AppRoute.watchlist);

  final StatefulNavigationShell shell;
  final AddBond? addBond;
  final SyncAction? sync;

  Future<void> _select(BuildContext context, WidgetRef ref, int item) async {
    if (item < AppRoute.menu.length) {
      if (item == _watchlist) addBond?.close(ref);
      // A tap on the open item goes back to its first page.
      shell.goBranch(item, initialLocation: item == shell.currentIndex);
      return;
    }
    final row = await showMoreSheet(context);
    if (row != null && context.mounted) context.go(AppRoute.more[row]);
  }

  /// "+" opens the add form of Watchlist; on Goals the goal form comes with its feature.
  void _add(WidgetRef ref) {
    if (shell.currentIndex > _watchlist) return;
    addBond?.open(ref);
    shell.goBranch(_watchlist);
  }

  void _back(WidgetRef ref) {
    if (shell.currentIndex == _watchlist && (addBond?.back(ref) ?? false)) {
      return;
    }
    shell.goBranch(0);
  }

  bool _hasAdd(WidgetRef ref) =>
      shell.currentIndex < AppRoute.menu.length &&
      !(shell.currentIndex == _watchlist && (addBond?.isOpen(ref) ?? false));

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    sync?.follow(ref);
    return _shown(context, ref);
  }

  Widget _shown(BuildContext context, WidgetRef ref) => PopScope(
    canPop: shell.currentIndex == 0,
    onPopInvokedWithResult: (didPop, _) {
      if (!didPop) _back(ref);
    },
    child: AppFrame(
      state: ref.watch(frameProvider),
      selected: shell.currentIndex,
      onSelect: (item) => _select(context, ref, item),
      onToggleAmounts: ref.read(frameProvider.notifier).toggleAmounts,
      onAlerts: () => context.go(AppRoute.more.first),
      onSearch: () => context.go(AppRoute.search),
      onSync: sync == null ? null : () => sync!.start(ref),
      onAdd: _hasAdd(ref) ? () => _add(ref) : null,
      child: shell,
    ),
  );
}
