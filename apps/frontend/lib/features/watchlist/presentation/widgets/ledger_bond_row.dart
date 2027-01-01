import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/theme/page_look.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/liquidity_box.dart';
import 'package:app/features/watchlist/presentation/widgets/payout_box.dart';
import 'package:app/l10n/app_localizations.dart';

/// One broker of a watched bond: its yield and its facts; a tap opens Details.
class BondRow extends StatelessWidget {
  const BondRow(
    this.bond, {
    required this.onDetails,
    this.isDim = false,
    super.key,
  });

  final WatchedBond bond;

  /// On the grey card of a bond that is over.
  final bool isDim;
  final VoidCallback onDetails;

  /// The facts with their colour: red is a danger, orange means be careful.
  List<(String, Color)> _facts(AppLocalizations words) => [
    if (words.payoutCycleName(bond.payoutCycle) case final cycle?)
      (cycle, AppColor.cycle),
    if (bond.maturityDate case final day?)
      (dayWords(day), AppColor.slate)
    else if (bond.noEndDate && bond.plan == null)
      (words.noEndDate, AppColor.error),
    if (bond.secured case final secured?)
      secured
          ? (words.secured, AppColor.slate)
          : (words.unsecured, AppColor.error),
    if (bond.grade case final grade?) (words.gradeName(grade), grade.color),
  ];

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final broker = bond.broker ?? words.noBroker;
    final facts = _facts(words);
    final rate = switch (bond.expectedYield) {
      final rate? => words.percentValue(percent(rate)),
      null => null,
    };
    final time = switch (bond.plan) {
      final plan? => words.timeLeft(plan),
      null => null,
    };
    return Semantics(
      container: true,
      button: true,
      label: words.detailsOf(bond.isin, broker),
      value: [
        ?time,
        '${words.expectedYieldRow} ${rate ?? words.factMissing}',
        for (final (text, _) in facts) text,
      ].join(', '),
      onTap: onDetails,
      excludeSemantics: true,
      child: Material(
        color: isDim ? dimTag : AppColor.canvas,
        shape: RoundedRectangleBorder(
          side: const BorderSide(color: AppColor.hairline),
          borderRadius: BorderRadius.circular(AppRadius.button),
        ),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onDetails,
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: AppSize.touch),
            child: Padding(
              padding: const EdgeInsets.symmetric(
                horizontal: 12,
                vertical: AppSpace.s,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                mainAxisAlignment: MainAxisAlignment.center,
                mainAxisSize: MainAxisSize.min,
                spacing: AppSpace.xxs,
                children: [
                  Row(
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
                      _Yield(rate, isDim: isDim),
                      Icon(
                        Icons.chevron_right,
                        size: AppSize.icon,
                        color: isDim ? AppColor.slate : AppColor.accent,
                      ),
                    ],
                  ),
                  if (facts.isNotEmpty) _FactLine(facts, isDim: isDim),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

/// "Annual · 27 Feb 2027 · Secured · Thin"
class _FactLine extends StatelessWidget {
  const _FactLine(this.facts, {required this.isDim});

  final List<(String, Color)> facts;
  final bool isDim;

  @override
  Widget build(BuildContext context) => Text.rich(
    TextSpan(
      children: [
        for (final (at, (text, color)) in facts.indexed) ...[
          if (at > 0) const TextSpan(text: ' · '),
          TextSpan(
            text: text,
            style: isDim
                ? null
                : color == AppColor.cycle
                ? cycleStyle.copyWith(fontWeight: FontWeight.w600)
                : TextStyle(
                    color: color,
                    fontWeight: color == AppColor.slate
                        ? null
                        : FontWeight.w600,
                  ),
          ),
        ],
      ],
    ),
    style: AppText.caption.copyWith(color: AppColor.slate),
  );
}

class _Yield extends StatelessWidget {
  const _Yield(this.rate, {required this.isDim});

  final String? rate;
  final bool isDim;

  @override
  Widget build(BuildContext context) => Text(
    rate ?? '—',
    style: AppText.button.copyWith(
      color: rate == null || isDim ? AppColor.slate : AppColor.success,
      fontWeight: FontWeight.w600,
    ),
  );
}
