import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';
import 'package:app/features/watchlist/presentation/state/nse_days.dart';
import 'package:app/features/watchlist/presentation/state/sync.dart';
import 'package:app/features/watchlist/presentation/state/watchlist_view.dart';
import 'package:app/features/watchlist/presentation/widgets/coming_soon.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_cards.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_empty.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_order.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/features/watchlist/presentation/widgets/nse_silent_box.dart';
import 'package:app/features/watchlist/presentation/widgets/problem_strip.dart';
import 'package:app/features/watchlist/presentation/widgets/share_sheet.dart';
import 'package:app/l10n/app_localizations.dart';

/// The list of the watched bonds, one card for each company.
class Ledger extends ReadingStatefulWidget {
  const Ledger({this.start = 0, this.onMoved, super.key});

  /// Where the list stands when it opens.
  final double start;
  final ValueChanged<double>? onMoved;

  @override
  ReadingState<Ledger> createState() => _LedgerState();
}

class _LedgerState extends ReadingState<Ledger> {
  late final _scroll = ScrollController(initialScrollOffset: widget.start);
  var _far = false;

  @override
  void initState() {
    super.initState();
    _scroll.addListener(_look);
    if (widget.start > 0) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted && _scroll.hasClients) _look();
      });
    }
  }

  @override
  void dispose() {
    _scroll.dispose();
    super.dispose();
  }

  /// TOP comes after one full screen.
  void _look() {
    widget.onMoved?.call(_scroll.offset);
    final far = _scroll.offset > _scroll.position.viewportDimension;
    if (far != _far) setState(() => _far = far);
  }

  void _top() {
    if (MediaQuery.disableAnimationsOf(context)) return _scroll.jumpTo(0);
    _scroll
        .animateTo(
          0,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeOut,
        )
        .ignore();
  }

  static List<List<WatchedBond>> _companies(List<WatchedBond> rows) {
    final cards = <String, List<WatchedBond>>{};
    for (final row in rows) {
      (cards[row.companyKey] ??= []).add(row);
    }
    return cards.values.toList();
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final view = ref.watch(ledgerProvider);
    final store = ref.read(ledgerProvider.notifier);
    final place = ref.read(watchlistPlaceProvider.notifier);
    final saved = ref.watch(watchlistPlaceProvider.select((p) => p.saved));
    final rows = view.rows;
    final before = [
      if (saved)
        Semantics(
          liveRegion: true,
          child: MessageBox.rows(tone: MessageTone.good, title: words.saved),
        ),
      const _SyncNote(),
      if (view.failed)
        ProblemStrip(
          title: words.loadFailed,
          text: words.loadFailedHelp,
          onAgain: () => store.read().ignore(),
          onDismiss: rows == null ? null : store.forgetFailure,
        ),
      if (rows == null && !view.failed) const LoadingCards(),
      if (rows != null)
        StatTiles(watching: view.watching, lowered: view.lowered),
      for (final alert in view.alerts)
        AlertCard(
          alert,
          onDetails: () => place.details(alert.bondId),
          onDismiss: () => store.dismiss(alert),
        ),
      if (rows != null && view.fresh > 0)
        MessageBox.rows(
          tone: MessageTone.news,
          title: words.newDetails(view.fresh),
        ),
      if (rows != null && view.watching > 0)
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            GroupChips(
              watching: view.watching,
              groups: view.groups,
              chosen: view.group,
              onChoose: (group) => store.choose(group).ignore(),
            ),
            SortMenu(view.sort, onSort: (sort) => store.sortBy(sort).ignore()),
          ],
        ),
      if (rows != null && rows.isEmpty)
        EmptyLedger(onAdd: () => place.show(WatchlistView.form)),
    ];
    final cards = _companies(rows ?? const []);
    final after = [
      if (cards.isNotEmpty) ...[
        if (view.next != null || _far)
          Wrap(
            alignment: WrapAlignment.center,
            spacing: AppSpace.s,
            children: [
              if (view.next != null)
                _EndButton(
                  words.loadMore,
                  onTap: view.loadingMore ? null : () => store.more().ignore(),
                ),
              if (_far)
                _EndButton(
                  '↑ ${words.top}',
                  spoken: words.backToTop,
                  onTap: _top,
                ),
            ],
          ),
        Padding(
          padding: const EdgeInsetsDirectional.only(end: 72),
          child: SoonButton(words.browseNsdl),
        ),
      ],
    ];
    return ListView.separated(
      controller: _scroll,
      padding: const EdgeInsets.fromLTRB(
        AppSpace.m,
        AppSpace.m,
        AppSpace.m,
        AppSize.fabBottom,
      ),
      itemCount: before.length + cards.length + after.length,
      separatorBuilder: (_, item) => SizedBox(
        height: item >= before.length && item < before.length + cards.length - 1
            ? AppCard.gap
            : 12,
      ),
      itemBuilder: (context, item) => Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 600),
          child: item < before.length
              ? before[item]
              : item < before.length + cards.length
              ? CompanyCard(
                  cards[item - before.length],
                  onDetails: place.details,
                  onFill: place.fill,
                  onShare: (id) => showShareSheet(context, id).ignore(),
                )
              : after[item - before.length - cards.length],
        ),
      ),
    );
  }
}

class _EndButton extends StatelessWidget {
  const _EndButton(this.text, {required this.onTap, this.spoken});

  final String text;
  final String? spoken;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) => OutlinedButton(
    style: OutlinedButton.styleFrom(
      minimumSize: const Size.square(AppSize.touch),
      backgroundColor: AppColor.surface,
      foregroundColor: AppColor.accent,
      side: const BorderSide(color: AppColor.accent),
      textStyle: AppText.button,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
    ),
    onPressed: onTap,
    child: Text(text, semanticsLabel: spoken),
  );
}

class _SyncNote extends ReadingWidget {
  const _SyncNote();

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    final view = ref.watch(syncProvider);
    final store = ref.read(syncProvider.notifier);
    if (view.failure case final failure?) {
      if (view.dismissed) return const SizedBox.shrink();
      return ProblemStrip(
        title: words.syncProblem,
        text: failure.offline ? words.syncOffline : words.syncNoAnswer,
        onAgain: () => store.start().ignore(),
        onDismiss: store.dismiss,
        wait: view.left,
      );
    }
    final nse = ref.watch(nseDaysProvider);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (view.left > 0)
          MessageBox.rows(
            tone: MessageTone.caution,
            title: words.syncWait(view.left),
          ),
        if (nse.silent) NseSilentBox(nse.latest),
      ],
    );
  }
}
