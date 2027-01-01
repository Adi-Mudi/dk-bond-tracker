import 'package:flutter/material.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/repositories/portfolio_repository.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_data.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:app/features/portfolio/presentation/state/today.dart';
import 'package:app/features/portfolio/presentation/widgets/bond_view.dart';
import 'package:app/features/portfolio/presentation/widgets/holdings_view.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/matrix_view.dart';
import 'package:app/features/portfolio/presentation/widgets/notices.dart';
import 'package:app/features/portfolio/presentation/widgets/scroll_page.dart';
import 'package:app/l10n/app_localizations.dart';

/// Holdings and Payout Details, and the page of one bond on top of them.
class PortfolioPage extends ReadingStatefulWidget {
  const PortfolioPage({
    required this.onAddBond,
    required this.onWatchlist,
    required this.onGoals,
    required this.onGoal,
    required this.onSync,
    super.key,
  });

  final VoidCallback onAddBond;
  final VoidCallback onWatchlist;
  final VoidCallback onGoals;
  final ValueChanged<String> onGoal;

  /// The Sync of the top bar.
  final VoidCallback onSync;

  @override
  ReadingState<PortfolioPage> createState() => _PortfolioPageState();
}

class _PortfolioPageState extends ReadingState<PortfolioPage> {
  final _bondScroll = ScrollController();
  int? _year;

  /// The error strip was sent away; another place shows it again.
  bool _isErrorGone = false;
  bool _isSyncErrorGone = false;

  /// The bond that is asked for now, and the one that got no answer.
  String? _refreshing;
  String? _notRefreshed;

  PortfolioPlaceController get _place =>
      ref.read(portfolioPlaceProvider.notifier);

  bool _isSeen = false;
  bool _wasSeen = false;

  /// A goal or a bought bond can change on another tab, so the page reads again
  /// each time it is opened. The old values stay until the new ones are there.
  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final isSeen = TickerMode.valuesOf(context).enabled;
    if (isSeen && !_isSeen && _wasSeen) Future.microtask(_readAgain).ignore();
    _isSeen = isSeen;
    _wasSeen |= isSeen;
  }

  void _readAgain() {
    if (mounted) reloadPortfolio(ref);
  }

  @override
  void dispose() {
    _bondScroll.dispose();
    super.dispose();
  }

  void _back() {
    final toGoal = ref.read(portfolioPlaceProvider).toGoal;
    _place.closeBond();
    toGoal?.call();
  }

  Future<void> _refresh(String id) async {
    final words = AppLocalizations.of(context);
    setState(() {
      _refreshing = id;
      _notRefreshed = null;
    });
    final outcome = await ref.read(portfolioRepositoryProvider).refresh(id);
    if (!mounted) return;
    setState(() {
      _refreshing = null;
      if (outcome is RefreshFailed) _notRefreshed = id;
    });
    final toast = ref.read(toastProvider.notifier);
    switch (outcome) {
      case Refreshed(:final changed):
        reloadPortfolio(ref);
        toast.show(
          changed ? words.portfolioSyncedChanged : words.portfolioSynced,
        );
      case RefreshTooEarly(:final seconds):
        toast.show(words.syncWait(seconds));
      case RefreshFailed():
        if (_bondScroll.hasClients) _bondScroll.jumpTo(0);
    }
  }

  @override
  Widget build(BuildContext context) {
    final place = ref.watch(portfolioPlaceProvider);
    ref
      ..listen(portfolioPlaceProvider, (_, _) {
        setState(() {
          _isErrorGone = false;
          _notRefreshed = null;
        });
      })
      ..listen(frameProvider.select((frame) => frame.sync), (was, now) {
        setState(() => _isSyncErrorGone = false);
        // The Sync brought new facts.
        if (was == SyncStatus.running && now == SyncStatus.idle) _readAgain();
      });
    final bondId = place.bondId;
    return PopScope(
      canPop: bondId == null,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _back();
      },
      child: bondId == null
          ? _tabs(place.tab)
          : _bond(bondId, fromGoal: place.toGoal != null),
    );
  }

  /// Told on top of every page while the last Sync did not work.
  List<Widget> _syncFailed(DateTime? factsOf, VoidCallback onRetry) {
    final words = AppLocalizations.of(context);
    return [
      ErrorStrip(
        words.portfolioSyncFailed,
        factsOf == null
            ? words.portfolioSyncFailedNoDay
            : words.portfolioSyncFailedHelp(plainDay(factsOf)),
        onRetry: onRetry,
        onDismiss: () => setState(() {
          _isSyncErrorGone = true;
          _notRefreshed = null;
        }),
      ),
    ];
  }

  bool get _hasSyncError =>
      !_isSyncErrorGone &&
      ref.watch(
        frameProvider.select((frame) => frame.sync == SyncStatus.failed),
      );

  List<Widget> _error(String title, String text, VoidCallback onRetry) => [
    if (!_isErrorGone)
      ErrorStrip(
        title,
        text,
        onRetry: onRetry,
        onDismiss: () => setState(() => _isErrorGone = true),
      ),
  ];

  Widget _tabs(PortfolioTab tab) {
    final words = AppLocalizations.of(context);
    final today = ref.watch(todayProvider)();
    final answer = ref.watch(holdingsProvider);
    // The value, unless the last reading failed.
    final bonds = answer.hasError ? null : answer.value;
    final since = ref.watch(frameProvider.select((frame) => frame.sinceSync));
    final isPayouts = tab == PortfolioTab.payouts;
    return Column(
      children: [
        _TabBar(
          tab,
          count: bonds?.length,
          onTap: ref.read(portfolioPlaceProvider.notifier).show,
        ),
        Expanded(
          child: ScrollPage(
            key: ValueKey(tab),
            name: tab.name,
            children: [
              if (_hasSyncError)
                ..._syncFailed(
                  since == null ? null : today.subtract(since),
                  widget.onSync,
                ),
              ...isPayouts
                  ? _payouts(bonds, today, isLoading: answer.isLoading)
                  : bonds != null
                  ? holdingsView(
                      context,
                      ref,
                      bonds,
                      onAddBond: widget.onAddBond,
                      onWatchlist: widget.onWatchlist,
                    )
                  : answer.isLoading
                  ? const [CardsLoading()]
                  : _error(
                      words.portfolioLoadFailed,
                      words.loadFailedHelp,
                      () => ref.invalidate(holdingsProvider),
                    ),
            ],
          ),
        ),
      ],
    );
  }

  List<Widget> _payouts(
    List<HeldBond>? bonds,
    DateTime today, {
    required bool isLoading,
  }) {
    final words = AppLocalizations.of(context);
    if (bonds != null && bonds.isEmpty) {
      return [NoHoldings(onWatchlist: widget.onWatchlist)];
    }
    final wanted = _year ?? today.year;
    final cashflow = ref.watch(cashflowProvider(wanted));
    final year = cashflow.hasError ? null : cashflow.value;
    if (bonds != null && year != null) {
      return matrixView(
        context,
        ref,
        bonds,
        year,
        today: today,
        onYear: (year) => setState(() => _year = year),
      );
    }
    if ((bonds == null && isLoading) || (year == null && cashflow.isLoading)) {
      return const [MatrixLoading()];
    }
    return _error(words.portfolioLoadFailed, words.loadFailedHelp, () {
      ref
        ..invalidate(holdingsProvider)
        ..invalidate(cashflowProvider(wanted));
    });
  }

  Widget _bond(String id, {required bool fromGoal}) {
    final words = AppLocalizations.of(context);
    final answer = ref.watch(bondPageProvider(id));
    final shown = answer.hasError ? null : answer.value;
    final failed = _notRefreshed == id;
    return Column(
      children: [
        _BackBar(
          fromGoal ? words.portfolioGoalBack : words.navPortfolio,
          onBack: _back,
        ),
        Expanded(
          child: ScrollPage(
            key: ValueKey(id),
            name: 'bond-$id',
            controller: _bondScroll,
            children: [
              if (failed || _hasSyncError)
                ..._syncFailed(
                  shown?.page.factsOf,
                  failed ? () => _refresh(id).ignore() : widget.onSync,
                ),
              if (shown != null)
                BondCards(
                  shown.page,
                  goals: shown.goals,
                  today: ref.watch(todayProvider)(),
                  onSync: _refreshing == null
                      ? () => _refresh(id).ignore()
                      : null,
                  onGoal: widget.onGoal,
                  onGoals: widget.onGoals,
                )
              else if (answer.isLoading)
                const CardsLoading()
              else
                ..._error(
                  words.bondFailed,
                  words.portfolioDataSafe,
                  () => ref.invalidate(bondPageProvider(id)),
                ),
            ],
          ),
        ),
      ],
    );
  }
}

class _TabBar extends StatelessWidget {
  const _TabBar(this.tab, {required this.count, required this.onTap});

  final PortfolioTab tab;

  /// Null while nobody knows it.
  final int? count;
  final ValueChanged<PortfolioTab> onTap;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpace.m,
        vertical: AppSpace.xs,
      ),
      decoration: const BoxDecoration(
        color: AppColor.canvas,
        border: Border(bottom: BorderSide(color: AppColor.hairline)),
      ),
      child: Row(
        children: [
          for (final one in PortfolioTab.values)
            Expanded(
              child: Semantics(
                container: true,
                button: true,
                selected: one == tab,
                child: Material(
                  color: one == tab ? AppColor.accent : AppColor.canvas,
                  borderRadius: BorderRadius.circular(AppRadius.button),
                  clipBehavior: Clip.antiAlias,
                  child: InkWell(
                    onTap: () => onTap(one),
                    child: Container(
                      constraints: const BoxConstraints(
                        minHeight: AppSize.touch,
                      ),
                      alignment: Alignment.center,
                      child: Text(
                        switch ((one, count)) {
                          (PortfolioTab.payouts, _) =>
                            words.portfolioTabPayouts,
                          (_, final count?) => words.portfolioTabHoldingsCount(
                            count,
                          ),
                          _ => words.portfolioTabHoldings,
                        },
                        textAlign: TextAlign.center,
                        style: PortfolioText.chip.copyWith(
                          color: one == tab
                              ? AppColor.onAccent
                              : AppColor.slate,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _BackBar extends StatelessWidget {
  const _BackBar(this.title, {required this.onBack});

  final String title;
  final VoidCallback onBack;

  @override
  Widget build(BuildContext context) => Container(
    constraints: const BoxConstraints(minHeight: 60),
    padding: const EdgeInsets.symmetric(horizontal: AppSpace.s, vertical: 6),
    decoration: const BoxDecoration(
      color: AppColor.raised,
      border: Border(bottom: BorderSide(color: AppColor.hairline)),
    ),
    child: Row(
      spacing: AppSpace.s,
      children: [
        IconButton(
          tooltip: AppLocalizations.of(context).back,
          onPressed: onBack,
          constraints: const BoxConstraints.tightFor(
            width: AppSize.touch,
            height: AppSize.touch,
          ),
          icon: const Icon(
            Icons.arrow_back,
            size: AppSize.icon,
            color: AppColor.accent,
          ),
        ),
        Expanded(
          child: Semantics(
            header: true,
            child: Text(title, style: PortfolioText.bar),
          ),
        ),
      ],
    ),
  );
}
