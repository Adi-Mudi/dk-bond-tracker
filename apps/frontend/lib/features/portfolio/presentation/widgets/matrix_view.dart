import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/features/portfolio/domain/entities/cashflow.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/usecases/holding_filter.dart';
import 'package:app/features/portfolio/presentation/state/holding_view.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:app/features/portfolio/presentation/widgets/choice_box.dart';
import 'package:app/features/portfolio/presentation/widgets/find_tools.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/scroll_page.dart';
import 'package:app/features/portfolio/presentation/widgets/matrix_table.dart';
import 'package:app/l10n/app_localizations.dart';

/// The parts of the tab Payout Details.
List<Widget> matrixView(
  BuildContext context,
  StateReader ref,
  List<HeldBond> bonds,
  CashflowYear year, {
  required DateTime today,
  required ValueChanged<int> onYear,
}) {
  final words = AppLocalizations.of(context);
  final view = ref.watch(holdingViewProvider);
  final rows = {for (final row in year.rows) row.bondId: row};
  final shown = [
    for (final bond in bonds)
      if (rows[bond.id] case final row? when view.lets(bond)) (bond, row),
  ];
  return [
    FindTools(
      shown: shown.length,
      all: bonds.length,
      hasSort: false,
      onFilter: () =>
          openFilter(context, bonds, group: HoldingGroup.all).ignore(),
    ),
    if (shown.isEmpty)
      const NoneFound()
    else ...[
      Ends(
        Semantics(
          header: true,
          child: Text(words.portfolioMatrix, style: PortfolioText.bodyBold),
        ),
        Row(
          mainAxisSize: MainAxisSize.min,
          spacing: AppSpace.s,
          children: [
            Flexible(
              child: Pill(
                words.portfolioBonds(shown.length, counted(shown.length)),
                Tone.grey,
              ),
            ),
            Flexible(
              child: ChoiceBox(
                name: words.portfolioYear,
                text: words.portfolioCalendarYear('${year.year}'),
                chosen: year.year,
                isShort: true,
                onChosen: onYear,
                choices: [
                  for (final one in year.years)
                    (one, words.portfolioCalendarYear('$one')),
                ],
              ),
            ),
          ],
        ),
      ),
      const SizedBox(height: 6),
      Text(words.portfolioMatrixHelp, style: PortfolioText.hint),
      Row(
        spacing: AppSpace.xs,
        children: [
          Container(
            width: 22,
            height: 12,
            decoration: BoxDecoration(
              color: PortfolioColor.notOwned,
              border: Border.all(color: AppColor.slate),
              borderRadius: BorderRadius.circular(3),
            ),
          ),
          Flexible(
            child: Text(words.portfolioDimHelp, style: PortfolioText.hint),
          ),
        ],
      ),
      const SizedBox(height: 10),
      WidePart(
        child: MatrixTable(
          key: ValueKey(year.year),
          rows: shown,
          months: year.months,
          thisMonth: DateTime.utc(today.year, today.month),
          money: Money.watch(ref),
          onBond: ref.read(portfolioPlaceProvider.notifier).openBond,
        ),
      ),
    ],
  ];
}
