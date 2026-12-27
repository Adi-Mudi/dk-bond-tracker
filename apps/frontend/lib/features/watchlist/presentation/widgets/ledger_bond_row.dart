import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/coming_soon.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/liquidity_box.dart';
import 'package:app/features/watchlist/presentation/widgets/payout_box.dart';
import 'package:app/l10n/app_localizations.dart';

/// One broker of a watched bond: its yield, its facts and the two buttons.
class BondRow extends StatelessWidget {
  const BondRow(this.bond, {required this.onDetails, super.key});

  final WatchedBond bond;
  final VoidCallback onDetails;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final broker = bond.broker ?? words.noBroker;
    final facts = [
      ?words.payoutCycleName(bond.payoutCycle),
      if (bond.maturityDate case final day?)
        dayWords(day)
      else if (bond.noEndDate && bond.plan == null)
        words.noEndDate,
      if (bond.secured case final secured?)
        secured ? words.secured : words.unsecured,
      if (bond.grade case final grade?) words.gradeName(grade),
    ];
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: AppSpace.s),
      decoration: BoxDecoration(
        color: AppColor.canvas,
        border: Border.all(color: AppColor.hairline),
        borderRadius: BorderRadius.circular(AppRadius.button),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: AppSpace.xxs,
        children: [
          MergeSemantics(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              spacing: AppSpace.xxs,
              children: [
                Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  spacing: AppSpace.s,
                  children: [
                    Expanded(
                      child: Wrap(
                        spacing: AppSpace.s,
                        crossAxisAlignment: WrapCrossAlignment.center,
                        children: [
                          Text(
                            broker,
                            style: AppText.pill.copyWith(
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          if (bond.plan case final plan?) MonthsTag(plan),
                        ],
                      ),
                    ),
                    _Yield(bond.expectedYield),
                  ],
                ),
                if (facts.isNotEmpty)
                  Text(
                    facts.join(' · '),
                    style: AppText.caption.copyWith(color: AppColor.slate),
                  ),
              ],
            ),
          ),
          const SizedBox(height: AppSpace.xs),
          FactPair(
            SoonButton(words.moveToPortfolio),
            FilledButton(
              onPressed: onDetails,
              child: Text(
                words.details,
                semanticsLabel: words.detailsOf(bond.isin, broker),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _Yield extends StatelessWidget {
  const _Yield(this.rate);

  final double? rate;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final value = rate == null ? null : words.percentValue(percent(rate!));
    return Text(
      value ?? '—',
      semanticsLabel: '${words.expectedYieldRow} ${value ?? words.factMissing}',
      style: AppText.button.copyWith(
        color: value == null ? AppColor.slate : AppColor.success,
        fontWeight: FontWeight.w600,
      ),
    );
  }
}
