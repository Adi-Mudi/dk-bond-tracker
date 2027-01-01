import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/usecases/payment_parts.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/l10n/app_localizations.dart';

const greyBox = BoxDecoration(
  color: AppColor.canvas,
  border: Border.fromBorderSide(BorderSide(color: AppColor.hairline)),
  borderRadius: BorderRadius.all(Radius.circular(AppRadius.button)),
);

/// The typed amount in its parts: interest + TDS + principal = total.
class Breakdown extends StatelessWidget {
  const Breakdown(
    this.month,
    this.split, {
    required this.type,
    required this.isTyped,
    required this.money,
    super.key,
  });

  final PaymentMonth month;

  /// Null while there is no proper amount.
  final PaymentSplit? split;
  final PaymentType type;
  final bool isTyped;
  final Money money;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final parts = split;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 11, vertical: AppSpace.s),
      decoration: greyBox,
      child: parts == null
          ? Text(
              isTyped ? words.portfolioEnterNumber : words.portfolioEnterFirst,
              style: PortfolioText.hint,
            )
          : parts.problem != null
          ? Semantics(
              liveRegion: true,
              child: Text(
                _problem(words, parts),
                style: PortfolioText.hint.copyWith(color: AppColor.error),
              ),
            )
          : _parts(words, parts),
    );
  }

  String _problem(AppLocalizations words, PaymentSplit parts) =>
      switch (parts.problem) {
        SplitProblem.noPrincipal => words.portfolioNoPrincipalIn,
        SplitProblem.tooHigh => words.portfolioTooHigh(
          money(month.principalMinor),
        ),
        _ when type == PaymentType.maturity => words.portfolioBelowPrincipal(
          money(month.principalMinor),
        ),
        _ => words.portfolioBelowInterest(money(parts.interestMinor)),
      };

  Widget _parts(AppLocalizations words, PaymentSplit parts) {
    final isUnplanned =
        parts.principalMinor > 0 && (month.planned?.principalMinor ?? 0) == 0;
    final isRight = reconciled(parts, month);
    final away = money(parts.moreMinor.abs());
    final boxes = [
      if (parts.interestMinor > 0) ...[
        _Part(words.portfolioPartInterest, money(parts.interestMinor)),
        _Part(
          parts.tdsMinor > 0 ? words.portfolioPartTds : words.portfolioTds,
          money(parts.tdsMinor),
          color: AppColor.error,
        ),
      ],
      if (parts.principalMinor > 0)
        _Part(words.portfolioPrincipalRow, money(parts.principalMinor)),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        CardTitle(
          words.portfolioBreakdown,
          beside: isUnplanned
              ? Pill(words.portfolioNotPlanned, Tone.amber)
              : isRight
              ? Pill(words.portfolioReconciled, Tone.green)
              : Pill(
                  parts.moreMinor > 0
                      ? words.portfolioMorePlanned(away)
                      : words.portfolioLessPlanned(away),
                  Tone.amber,
                ),
        ),
        const SizedBox(height: AppSpace.s),
        _Sum([
          ...boxes,
          _Part(
            words.portfolioPartTotal,
            money(parts.totalMinor),
            isTotal: true,
          ),
        ]),
        const SizedBox(height: 5),
        Text(words.portfolioTdsOnly, style: PortfolioText.hint),
        if (isUnplanned)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(
              [
                if (!isRight)
                  parts.moreMinor > 0
                      ? words.portfolioInterestMore(away)
                      : words.portfolioInterestLess(away),
                switch (month.endsOn) {
                  final day? => words.portfolioPaysBackOn(plainDay(day)),
                  null => words.portfolioPaysBackNoDay,
                },
              ].join(' '),
              style: PortfolioText.hint.copyWith(color: AppColor.warning),
            ),
          ),
      ],
    );
  }
}

/// "a + b = c" over the whole width, in as many lines as it needs.
class _Sum extends StatelessWidget {
  const _Sum(this.parts);

  /// The last one is the sum.
  final List<_Part> parts;

  /// The smallest part with the sign behind it, at normal letters.
  static const double _room = 104;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, space) {
      final room = MediaQuery.textScalerOf(context).scale(_room);
      final inLine = (space.maxWidth / room).floor().clamp(1, parts.length);
      return Column(
        spacing: 6,
        children: [
          for (var first = 0; first < parts.length; first += inLine)
            Row(
              spacing: 6,
              children: [
                for (final (at, part)
                    in parts.indexed.skip(first).take(inLine)) ...[
                  Expanded(child: part),
                  if (at < parts.length - 1)
                    Text(
                      at == parts.length - 2 ? '=' : '+',
                      style: PortfolioText.hint,
                    ),
                ],
              ],
            ),
        ],
      );
    },
  );
}

class _Part extends StatelessWidget {
  const _Part(this.name, this.amount, {this.color, this.isTotal = false});

  final String name;
  final String amount;
  final Color? color;
  final bool isTotal;

  @override
  Widget build(BuildContext context) => MergeSemantics(
    child: Container(
      padding: const EdgeInsets.symmetric(horizontal: AppSpace.xs, vertical: 6),
      decoration: BoxDecoration(
        color: isTotal ? AppColor.accentSoft : AppColor.surface,
        border: Border.all(
          color: isTotal ? AppColor.accent : AppColor.hairline,
        ),
        borderRadius: BorderRadius.circular(AppSpace.s),
      ),
      child: Column(
        children: [
          Text(
            name,
            style: PortfolioText.micro.copyWith(
              color: color ?? (isTotal ? AppColor.ink : AppColor.slate),
            ),
          ),
          Text(
            amount,
            style: PortfolioText.tag.copyWith(
              color: color,
              fontWeight: FontWeight.w700,
            ),
          ),
        ],
      ),
    ),
  );
}
