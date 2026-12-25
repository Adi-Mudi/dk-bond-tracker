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

  void toggleAmounts() => state = FrameState(
    sync: state.sync,
    sinceSync: state.sinceSync,
    unreadAlerts: state.unreadAlerts,
    danger: state.danger,
    amountsHidden: !state.amountsHidden,
  );
}

final frameProvider = NotifierProvider<FrameController, FrameState>(
  FrameController.new,
);

/// Every item of the bottom menu keeps its own pages. Back goes to Dashboard first, then closes the app.
GoRouter createRouter(
  Map<String, WidgetBuilder> pages, {
  void Function(WidgetRef ref)? onAddBond,
}) => GoRouter(
  initialLocation: AppRoute.menu.first,
  // An unknown address opens the first page instead of an error page.
  onException: (context, state, router) => router.go(AppRoute.menu.first),
  routes: [
    StatefulShellRoute.indexedStack(
      builder: (context, state, shell) => _Frame(shell, onAddBond),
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
  const _Frame(this.shell, this.onAddBond);

  final StatefulNavigationShell shell;
  final void Function(WidgetRef ref)? onAddBond;

  Future<void> _select(BuildContext context, int item) async {
    if (item < AppRoute.menu.length) {
      // A tap on the open item goes back to its first page.
      shell.goBranch(item, initialLocation: item == shell.currentIndex);
      return;
    }
    final row = await showMoreSheet(context);
    if (row != null && context.mounted) context.go(AppRoute.more[row]);
  }

  /// "+" opens the add form of Watchlist; on Goals the goal form comes with its feature.
  void _add(WidgetRef ref) {
    final watchlist = AppRoute.menu.indexOf(AppRoute.watchlist);
    if (shell.currentIndex > watchlist) return;
    onAddBond?.call(ref);
    shell.goBranch(watchlist);
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) => PopScope(
    canPop: shell.currentIndex == 0,
    onPopInvokedWithResult: (didPop, _) {
      if (!didPop) shell.goBranch(0);
    },
    child: AppFrame(
      state: ref.watch(frameProvider),
      selected: shell.currentIndex,
      onSelect: (item) => _select(context, item),
      onToggleAmounts: ref.read(frameProvider.notifier).toggleAmounts,
      onAlerts: () => context.go(AppRoute.more.first),
      onSearch: () => context.go(AppRoute.search),
      onAdd: shell.currentIndex < AppRoute.menu.length ? () => _add(ref) : null,
      child: shell,
    ),
  );
}
