import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/company_name.dart';
import 'package:app/core/widgets/isin_tag.dart';
import 'package:app/core/widgets/large_letters.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/presentation/widgets/liquidity_box.dart';
import 'package:app/features/watchlist/presentation/widgets/name_and_value.dart';
import 'package:app/features/watchlist/presentation/widgets/part_heading.dart';
import 'package:app/features/watchlist/presentation/widgets/plan_message.dart';
import 'package:app/l10n/app_localizations.dart';

/// Everything the app knows about the trades of one bond.
class LiquidityWindow extends StatelessWidget {
  const LiquidityWindow(
    this.known, {
    required this.grade,
    required this.facts,
    required this.quantity,
    super.key,
  });

  final Liquidity known;
  final LiquidityGrade grade;
  final BondFacts facts;
  final int? quantity;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final last = known.lastTraded;
    final price = known.lastPriceMinor;
    final perDay = known.bondsPerDay;
    final plan = quantity;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpace.s,
      children: [
        if (facts.company case final name?)
          CompanyName(name, style: AppText.messageStrong),
        Align(
          alignment: AlignmentDirectional.centerStart,
          child: IsinTag(facts.isin),
        ),
        Wrap(
          spacing: AppSpace.s,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            GradeTag(words.gradeName(grade), grade),
            Text(
              words.daysOfLast(known.daysTraded, known.daysKnown),
              style: AppText.button.copyWith(fontWeight: FontWeight.w600),
            ),
          ],
        ),
        NameAndValue(
          words.lastTradeRow,
          last == null ? words.noneInTime : dayWords(last),
        ),
        if (price != null) NameAndValue(words.lastPrice, rupees(price)),
        NameAndValue(words.bondsTraded, counted(known.bonds)),
        if (last != null) ...[
          NameAndValue(words.tradedValue, rupees(known.valueMinor)),
          NameAndValue(words.numberOfTrades, counted(known.trades)),
          if (perDay != null)
            NameAndValue(
              words.onTradedDay,
              words.aboutBonds(words.someBonds(perDay)),
            ),
        ],
        if (plan != null && perDay != null) ...[
          PartHeading(words.yourPlan),
          PlanMessage(known, quantity: plan),
        ],
        _TradesAndMeaning(known, grade: grade, facts: facts),
      ],
    );
  }
}

/// In Details: what the box Liquidity does not say already (FE-D-50).
class LiquidityFacts extends StatelessWidget {
  const LiquidityFacts(
    this.known, {
    required this.grade,
    required this.facts,
    super.key,
  });

  final Liquidity known;
  final LiquidityGrade grade;
  final BondFacts facts;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final price = known.lastPriceMinor;
    final perDay = known.bondsPerDay;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpace.s,
      children: [
        if (price != null) NameAndValue(words.lastPrice, rupees(price)),
        if (perDay != null)
          NameAndValue(
            words.onTradedDay,
            words.aboutBonds(words.someBonds(perDay)),
          ),
        _TradesAndMeaning(known, grade: grade, facts: facts),
      ],
    );
  }
}

class _TradesAndMeaning extends StatelessWidget {
  const _TradesAndMeaning(
    this.known, {
    required this.grade,
    required this.facts,
  });

  final Liquidity known;
  final LiquidityGrade grade;
  final BondFacts facts;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpace.s,
      children: [
        if (known.latest.isNotEmpty) ...[
          PartHeading(words.latestDays),
          _Days(known.latest),
        ],
        PartHeading(words.whatItMeans),
        Text(switch (grade) {
          LiquidityGrade.liquid => words.meaningLiquid,
          LiquidityGrade.active => words.meaningActive,
          LiquidityGrade.thin => words.meaningThin,
          LiquidityGrade.noTrades => switch (facts.maturityDate) {
            final end? => words.meaningNone(dayWords(end)),
            null => words.meaningNoneNoDate,
          },
        }, style: AppText.help),
        if (known.asOf case final day?)
          Text(
            words.fromNse(dayWords(day)),
            style: AppText.help.copyWith(color: AppColor.slate),
          ),
      ],
    );
  }
}

class _Days extends StatelessWidget {
  const _Days(this.days);

  final List<TradedDay> days;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final rows = [
      for (final day in days)
        [
          dayWords(day.on),
          counted(day.bonds),
          switch (day.priceMinor) {
            final price? => rupees(price),
            null => '—',
          },
          rupees(day.valueMinor),
        ],
    ];
    final names = [
      words.dayColumn,
      words.bondsColumn,
      words.priceColumn,
      words.tradedValue,
    ];
    if (largeLetters(context)) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          for (final row in rows)
            Padding(
              padding: const EdgeInsets.only(bottom: AppSpace.s),
              child: Column(
                children: [
                  for (final (at, text) in row.indexed)
                    NameAndValue(names[at], text),
                ],
              ),
            ),
        ],
      );
    }
    TableRow line(List<String> cells, {bool head = false}) => TableRow(
      decoration: const BoxDecoration(
        border: Border(bottom: BorderSide(color: AppColor.hairline)),
      ),
      children: [
        for (final (at, text) in cells.indexed)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 2),
            child: Text(
              text,
              textAlign: at == 0 ? TextAlign.start : TextAlign.end,
              style: head
                  ? AppText.caption.copyWith(fontWeight: FontWeight.w600)
                  : AppText.caption,
            ),
          ),
      ],
    );
    return Table(
      defaultColumnWidth: const IntrinsicColumnWidth(flex: 1),
      children: [line(names, head: true), for (final row in rows) line(row)],
    );
  }
}
