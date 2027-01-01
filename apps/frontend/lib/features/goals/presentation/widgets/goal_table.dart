import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/entities/goal_detail.dart';
import 'package:app/features/goals/domain/usecases/shown_months.dart';
import 'package:app/features/goals/presentation/widgets/goal_parts.dart';
import 'package:app/features/goals/presentation/widgets/month_grid.dart';
import 'package:app/l10n/app_localizations.dart';

/// Month by month: what was invested and what came back.
class GoalTable extends StatefulWidget {
  const GoalTable(
    this.detail, {
    required this.now,
    required this.hidden,
    super.key,
  });

  final GoalDetail detail;
  final GoalMonth now;
  final bool hidden;

  @override
  State<GoalTable> createState() => _GoalTableState();
}

class _GoalTableState extends State<GoalTable> {
  bool _all = false;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return AppCard(
      inset: const EdgeInsets.symmetric(horizontal: 9, vertical: 17),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(AppSpace.s, 0, AppSpace.s, 6),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              spacing: 5,
              children: [GoalHeading(words.goalTable), const _Legend()],
            ),
          ),
          MonthGrid(
            rows: _rows(words),
            tall: _all,
            onAll: () => setState(() => _all = true),
          ),
        ],
      ),
    );
  }

  List<GridRow> _rows(AppLocalizations words) {
    final GoalDetail(:goal, :before, :after, :totals, :months) = widget.detail;
    final now = widget.now;
    String amount(int paise) => paise == 0
        ? words.goalNothing
        : amountOf(words, paise, hidden: widget.hidden);
    String said(int paise) => paise == 0
        ? words.goalNothing
        : widget.hidden
        ? words.amountHidden
        : amount(paise);
    String plus(int paise) =>
        paise == 0 ? words.goalNothing : words.goalPlus(amount(paise));
    String aloud(
      String month, {
      required int? target,
      required int invested,
      required int returns,
      int? running,
      String? short,
    }) => [
      month,
      if (target != null) '${words.goalTargetHead} ${said(target)}',
      '${words.goalInvested} ${said(invested)}',
      ?short,
      '${words.goalReturns} ${said(returns)}',
      if (running != null) '${words.goalRunning} ${said(running)}',
    ].join(', ');

    MonthCells side(String name, GoalSide side, int running) => MonthCells(
      aloud(
        name,
        target: null,
        invested: side.invested,
        returns: side.returns,
        running: running,
      ),
      [
        MonthCell(name, _plain),
        MonthCell(words.goalNothing, _plain),
        MonthCell(amount(side.invested), _invested),
        MonthCell(plus(side.returns), _returns),
        MonthCell(amount(running), _quiet),
      ],
    );

    MonthCells month(GoalMonthRow row) {
      final name = monthOf(row.month);
      final done = row.state == GoalMonthState.met;
      final (note, look) = goal.isClosed || row.short == 0
          ? (null, null)
          : switch (row.state) {
              GoalMonthState.missed => (words.goalLess, _less),
              GoalMonthState.open => (words.goalToGo, _toGo),
              GoalMonthState.met || GoalMonthState.later => (null, null),
            };
      final reached = row.month.index <= now.index;
      return MonthCells(
        aloud(
          done ? '$name ✓' : name,
          target: row.target,
          invested: row.invested,
          returns: row.returns,
          running: reached ? row.running : null,
          short: note == null ? null : '${said(row.short)} $note',
        ),
        [
          MonthCell(done ? '$name ✓' : name, _plain),
          MonthCell(amount(row.target), _plain),
          MonthCell(
            amount(row.invested),
            _invested,
            below: note == null ? null : '${amount(row.short)}\n$note',
            belowStyle: look,
          ),
          MonthCell(plus(row.returns), _returns),
          MonthCell(reached ? amount(row.running) : words.goalNothing, _quiet),
        ],
      );
    }

    final sum = words.goalSum(totals.months, totals.completed);
    return [
      MonthCells(null, [
        MonthCell(words.goalMonth, _head),
        MonthCell(words.goalTargetHead, _head),
        MonthCell(words.goalInvested, _head),
        MonthCell(words.goalReturns, _head),
        MonthCell(words.goalRunning.replaceFirst(' ', '\n'), _head),
      ], kind: RowKind.head),
      if (before.invested + before.returns > 0)
        side(
          words.goalBefore(monthOf(goal.start)),
          before,
          before.invested + before.returns,
        ),
      if (_all)
        for (final row in months) month(row)
      else
        for (final part in shownMonths(months, now))
          switch (part) {
            ShownMonth(:final row) => month(row),
            HiddenMonths(:final count) => MoreMonths(
              words.goalMoreMonths(count),
            ),
          },
      if (after.invested + after.returns > 0)
        side(words.goalAfter(monthOf(goal.end)), after, goal.saved),
      MonthCells(
        aloud(
          sum,
          target: totals.target,
          invested: totals.invested,
          returns: totals.returns,
          running: goal.saved,
        ),
        [
          MonthCell(sum, _sum),
          MonthCell(amount(totals.target), _sum),
          MonthCell(amount(totals.invested), _sum),
          MonthCell(amount(totals.returns), _sum),
          MonthCell(amount(goal.saved), _sum),
        ],
        kind: RowKind.sum,
      ),
    ];
  }
}

final _plain = AppText.caption.copyWith(
  color: AppColor.ink,
  height: 1.45,
  fontFeatures: evenDigits,
);
final _quiet = _plain.copyWith(color: AppColor.slate);
final _returns = _plain.copyWith(color: AppColor.success);
final _less = _plain.copyWith(color: AppColor.error, height: 1.25);
final _toGo = _plain.copyWith(color: AppColor.warning, height: 1.25);
final _head = _plain.copyWith(fontWeight: FontWeight.w600);
final _invested = _plain.copyWith(
  color: AppColor.months,
  fontWeight: FontWeight.w700,
);
final _sum = _plain.copyWith(
  color: AppColor.accent,
  fontWeight: FontWeight.w700,
);

/// The bold line at the top of a card.
class GoalHeading extends StatelessWidget {
  const GoalHeading(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => Semantics(
    header: true,
    child: Text(
      text,
      style: AppText.body.copyWith(fontWeight: FontWeight.w700),
    ),
  );
}

/// What the colours and the sign in the table mean.
class _Legend extends StatelessWidget {
  const _Legend();

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final parts = [
      (words.goalInvested, AppColor.months),
      (words.goalReturns, AppColor.success),
      (words.goalLess, AppColor.error),
      (words.goalToGo, AppColor.warning),
      ('✓', null),
    ];
    // Each place of the sentence holds the number of its word.
    final spans = <TextSpan>[];
    words
        .goalLegend('\u00010', '\u00011', '\u00012', '\u00013', '\u00014')
        .splitMapJoin(
          RegExp('\u0001([0-4])'),
          onMatch: (found) {
            final (text, color) = parts[int.parse(found[1]!)];
            spans.add(
              TextSpan(
                text: text,
                style: TextStyle(color: color, fontWeight: FontWeight.w700),
              ),
            );
            return '';
          },
          onNonMatch: (between) {
            spans.add(TextSpan(text: between));
            return '';
          },
        );
    return Text.rich(
      TextSpan(children: spans),
      style: AppText.caption.copyWith(color: AppColor.slate),
    );
  }
}
