import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/filter_chips.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/usecases/holding_filter.dart';
import 'package:app/features/portfolio/presentation/state/holding_view.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:app/features/portfolio/presentation/widgets/buttons.dart';
import 'package:app/features/portfolio/presentation/widgets/find_tools.dart';
import 'package:app/features/portfolio/presentation/widgets/holding_card.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/notices.dart';
import 'package:app/l10n/app_localizations.dart';

/// The parts of the tab Holdings.
List<Widget> holdingsView(
  BuildContext context,
  StateReader ref,
  List<HeldBond> bonds, {
  required VoidCallback onAddBond,
  required VoidCallback onWatchlist,
}) {
  final words = AppLocalizations.of(context);
  final view = ref.watch(holdingViewProvider);
  final money = Money.watch(ref);
  final shown = [
    for (final bond in bonds)
      if (inGroup(bond, view.group) && view.lets(bond)) bond,
  ];
  final chips = Wrap(
    spacing: AppSpace.s,
    runSpacing: AppSpace.s,
    children: [
      for (final group in HoldingGroup.values)
        if (words.portfolioChip(
              _nameOf(words, group),
              bonds.where((bond) => inGroup(bond, group)).length,
            )
            case final text)
          FilterChoice(
            text,
            spoken: text,
            chosen: view.group == group,
            onTap: () => ref.read(holdingViewProvider.notifier).choose(group),
          ),
    ],
  );
  if (bonds.isEmpty) {
    return [
      chips,
      Text(words.portfolioShowing(0, 0), style: PortfolioText.hint),
      const SizedBox(height: 12),
      NoHoldings(onAddBond: onAddBond, onWatchlist: onWatchlist),
    ];
  }
  return [
    chips,
    const SizedBox(height: AppSpace.s),
    FindTools(
      shown: shown.length,
      all: bonds.length,
      hasSort: true,
      onFilter: () => openFilter(context, bonds, group: view.group).ignore(),
    ),
    if (shown.isEmpty) const NoneFound(),
    for (final bond in shown)
      Padding(
        key: ValueKey(bond.id),
        padding: const EdgeInsets.only(bottom: AppCard.gap),
        child: HoldingCard(
          bond,
          money: money,
          onOpen: () =>
              ref.read(portfolioPlaceProvider.notifier).openBond(bond.id),
        ),
      ),
  ];
}

String _nameOf(AppLocalizations words, HoldingGroup group) => switch (group) {
  HoldingGroup.all => words.portfolioAllHoldings,
  HoldingGroup.danger => words.portfolioDanger,
  HoldingGroup.onGoing => words.portfolioOnGoing,
  HoldingGroup.maturing => words.portfolioMaturingOrMatured,
};

/// No bond was bought yet. Payout Details leads to the Watchlist only.
class NoHoldings extends StatelessWidget {
  const NoHoldings({required this.onWatchlist, this.onAddBond, super.key});

  final VoidCallback? onAddBond;
  final VoidCallback onWatchlist;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return EmptyBox(
      icon: Icons.pie_chart_outline,
      title: words.portfolioEmptyTitle,
      text: words.portfolioEmptyText,
      buttons: [
        if (onAddBond case final add?)
          WideButton(words.addFirstBond, onTap: add),
        WideButton(
          words.portfolioGoToWatchlist,
          isMain: onAddBond == null,
          onTap: onWatchlist,
        ),
      ],
    );
  }
}
