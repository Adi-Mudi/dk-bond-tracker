import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/presentation/state/bond_numbers.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/info_window.dart';
import 'package:app/features/watchlist/presentation/widgets/liquidity_window.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/l10n/app_localizations.dart';

extension LiquidityWords on AppLocalizations {
  String gradeName(LiquidityGrade grade) => switch (grade) {
    LiquidityGrade.liquid => gradeLiquid,
    LiquidityGrade.active => gradeActive,
    LiquidityGrade.thin => gradeThin,
    LiquidityGrade.noTrades => gradeNoTrades,
  };

  String someBonds(int count) => bondsCount(count, counted(count));
  String someTrades(int count) => tradesCount(count, counted(count));
}

extension LiquidityLook on LiquidityGrade {
  bool get isGood =>
      this == LiquidityGrade.liquid || this == LiquidityGrade.active;
  Color get color => switch (this) {
    LiquidityGrade.liquid || LiquidityGrade.active => AppColor.success,
    LiquidityGrade.thin => AppColor.warning,
    LiquidityGrade.noTrades => AppColor.error,
  };
  Color get background => switch (this) {
    LiquidityGrade.liquid || LiquidityGrade.active => AppColor.successSoft,
    LiquidityGrade.thin => AppColor.warningSoft,
    LiquidityGrade.noTrades => AppColor.errorSoft,
  };
}

/// The newest reading, else the one stored with the bond.
Liquidity knownLiquidity(WidgetRef ref, BondFacts facts) =>
    ref.watch(liquidityProvider(facts.isin)).value ??
    facts.liquidity ??
    const Liquidity();

class GradeTag extends StatelessWidget {
  const GradeTag(this.text, this.grade, {super.key});

  final String text;
  final LiquidityGrade grade;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(
      horizontal: AppSpace.s,
      vertical: AppSpace.xxs,
    ),
    decoration: BoxDecoration(
      color: grade.background,
      border: Border.all(color: grade.color),
      borderRadius: BorderRadius.circular(AppRadius.sheet),
    ),
    child: Text(
      text,
      style: AppText.micro.copyWith(
        color: grade.color,
        fontWeight: FontWeight.w600,
      ),
    ),
  );
}

/// How often the bond is traded (FEAT-248); it is never needed for Save.
class LiquidityBox extends ConsumerWidget {
  const LiquidityBox(
    this.facts, {
    this.quantity,
    this.saved = false,
    super.key,
  });

  final BondFacts facts;

  /// Details shows a bond that is saved already, and everything without More.
  final bool saved;

  /// Planned Quantity at the moment of a tap on More.
  final int? Function()? quantity;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final words = AppLocalizations.of(context);
    final known = knownLiquidity(ref, facts);
    final grade = known.grade;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Semantics(
          liveRegion: known.reading,
          child: FactBox(
            label: words.liquidity,
            fetched: true,
            mark: grade == LiquidityGrade.noTrades ? BoxMark.danger : null,
            value: grade == null
                ? _progress(words, known)
                : words.gradeName(grade),
            tag: grade == null
                ? null
                : GradeTag(
                    words.daysOf(known.daysTraded, known.daysKnown),
                    grade,
                  ),
          ),
        ),
        if (grade == null)
          MoreRow(_help(words, known), moreSpoken: '', onMore: null)
        else
          MoreRow(
            switch ((grade, known.lastTraded)) {
              (LiquidityGrade.noTrades, _) || (_, null) => words.noTradesNote,
              (_, final day?) => words.lastTrade(dayWords(day), switch (grade) {
                LiquidityGrade.liquid => words.meansLiquid,
                LiquidityGrade.active => words.meansActive,
                _ => words.meansThin,
              }),
            },
            color: grade.isGood ? AppColor.slate : grade.color,
            moreSpoken: words.moreLiquidity,
            onMore: saved
                ? null
                : () => showInfoWindow(
                    context,
                    title: words.liquidityTitle,
                    child: LiquidityWindow(
                      known,
                      grade: grade,
                      facts: facts,
                      quantity: quantity?.call(),
                    ),
                  ).ignore(),
          ),
        if (grade != null && known.bonds > 0)
          Text.rich(
            TextSpan(
              text: '${words.volumeIn} ',
              children: [
                TextSpan(
                  text: words.volumeText(
                    words.someBonds(known.bonds),
                    rupees(known.valueMinor),
                    words.someTrades(known.trades),
                  ),
                  style: const TextStyle(
                    color: AppColor.ink,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ],
            ),
            style: AppText.caption.copyWith(color: AppColor.slate),
          ),
        if (saved && grade != null) ...[
          const SizedBox(height: AppSpace.s),
          LiquidityFacts(known, grade: grade, facts: facts),
        ],
      ],
    );
  }

  static String _progress(AppLocalizations words, Liquidity known) =>
      known.reading
      ? words.readingNse(known.daysKnown, Liquidity.allDays)
      : known.daysKnown == 0
      ? words.notChecked
      : words.daysRead(known.daysKnown, Liquidity.allDays);

  String _help(AppLocalizations words, Liquidity known) => known.reading
      ? (saved ? words.readingSaved : words.readingSave)
      : known.daysKnown == 0
      ? words.checkBySync
      : words.goOnReading;
}
