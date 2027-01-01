import 'dart:math' as math;

import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/entities/goal_detail.dart';
import 'package:app/features/goals/domain/usecases/shown_months.dart';
import 'package:app/features/goals/presentation/widgets/goal_parts.dart';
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
          _Grid(
            rows: _rows(words),
            tall: _all,
            onAll: () => setState(() => _all = true),
          ),
        ],
      ),
    );
  }

  List<_Row> _rows(AppLocalizations words) {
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

    _Cells side(String name, GoalSide side, int running) => _Cells(
      aloud(
        name,
        target: null,
        invested: side.invested,
        returns: side.returns,
        running: running,
      ),
      [
        _Cell(name, _plain),
        _Cell(words.goalNothing, _plain),
        _Cell(amount(side.invested), _invested),
        _Cell(plus(side.returns), _returns),
        _Cell(amount(running), _quiet),
      ],
    );

    _Cells month(GoalMonthRow row) {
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
      return _Cells(
        aloud(
          done ? '$name ✓' : name,
          target: row.target,
          invested: row.invested,
          returns: row.returns,
          running: reached ? row.running : null,
          short: note == null ? null : '${said(row.short)} $note',
        ),
        [
          _Cell(done ? '$name ✓' : name, _plain),
          _Cell(amount(row.target), _plain),
          _Cell(
            amount(row.invested),
            _invested,
            below: note == null ? null : '${amount(row.short)}\n$note',
            belowStyle: look,
          ),
          _Cell(plus(row.returns), _returns),
          _Cell(reached ? amount(row.running) : words.goalNothing, _quiet),
        ],
      );
    }

    final sum = words.goalSum(totals.months, totals.completed);
    return [
      _Cells(null, [
        _Cell(words.goalMonth, _head),
        _Cell(words.goalTargetHead, _head),
        _Cell(words.goalInvested, _head),
        _Cell(words.goalReturns, _head),
        _Cell(words.goalRunning.replaceFirst(' ', '\n'), _head),
      ], kind: _Kind.head),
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
            HiddenMonths(:final count) => _Gap(words.goalMoreMonths(count)),
          },
      if (after.invested + after.returns > 0)
        side(words.goalAfter(monthOf(goal.end)), after, goal.saved),
      _Cells(
        aloud(
          sum,
          target: totals.target,
          invested: totals.invested,
          returns: totals.returns,
          running: goal.saved,
        ),
        [
          _Cell(sum, _sum),
          _Cell(amount(totals.target), _sum),
          _Cell(amount(totals.invested), _sum),
          _Cell(amount(totals.returns), _sum),
          _Cell(amount(goal.saved), _sum),
        ],
        kind: _Kind.sum,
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

class _Cell {
  const _Cell(this.text, this.style, {this.below, this.belowStyle});

  final String text;
  final TextStyle style;
  final String? below;
  final TextStyle? belowStyle;
}

enum _Kind { head, month, sum }

sealed class _Row {
  const _Row();
}

class _Cells extends _Row {
  const _Cells(this.aloud, this.cells, {this.kind = _Kind.month});

  /// The row as one sentence; the head has none, each row says its words.
  final String? aloud;
  final List<_Cell> cells;
  final _Kind kind;
}

class _Gap extends _Row {
  const _Gap(this.text);

  final String text;
}

/// Five columns. The first one stays in sight when the others move sideways,
/// and the head stays when all months are open.
class _Grid extends StatefulWidget {
  const _Grid({required this.rows, required this.tall, required this.onAll});

  final List<_Row> rows;
  final bool tall;
  final VoidCallback onAll;

  @override
  State<_Grid> createState() => _GridState();
}

class _GridState extends State<_Grid> {
  static const _tallest = 440.0;
  static const _side = 3.0;
  static const _narrowestSum = 62.0;
  static final _digit = RegExp(r'\d');

  final _sideways = ScrollController();
  final _down = ScrollController();

  @override
  void dispose() {
    _sideways.dispose();
    _down.dispose();
    super.dispose();
  }

  /// As wide as the longest text of each column needs. Digits are all equally
  /// wide, so amounts of the same length are measured once.
  List<double> _widths(BuildContext context, double room) {
    final scaler = MediaQuery.textScalerOf(context);
    final family = DefaultTextStyle.of(context).style;
    final seen = <(int, String)>{};
    final widths = List.filled(5, 0.0);
    void measure(int column, String text, TextStyle style) {
      if (!seen.add((column, text.replaceAll(_digit, '0')))) return;
      final painter = TextPainter(
        text: TextSpan(text: text, style: family.merge(style)),
        textDirection: TextDirection.ltr,
        textScaler: scaler,
      )..layout();
      widths[column] = math.max(
        widths[column],
        painter.width.ceilToDouble() + 2 * _side,
      );
      painter.dispose();
    }

    for (final row in widget.rows) {
      if (row is! _Cells) continue;
      for (final (column, cell) in row.cells.indexed) {
        // The sum wraps: only the longer half counts.
        if (row.kind == _Kind.sum && column == 0) {
          for (final word in cell.text.split(' · ')) {
            measure(column, word, cell.style);
          }
          continue;
        }
        measure(column, cell.text, cell.style);
        if (cell.below case final below?) {
          measure(column, below, cell.belowStyle!);
        }
      }
    }
    widths[0] = math.max(widths[0], _narrowestSum);
    final used = widths.reduce((a, b) => a + b);
    if (used >= room) return widths;
    return [for (final width in widths) width * room / used];
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final widths = _widths(context, box.maxWidth);
      Widget row(_Row row) => switch (row) {
        _Cells() => _line(row, widths),
        _Gap() => _gap(row, box.maxWidth),
      };
      final body = widget.rows.skip(1).toList();
      return SingleChildScrollView(
        controller: _sideways,
        scrollDirection: Axis.horizontal,
        child: SizedBox(
          width: widths.reduce((a, b) => a + b),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              row(widget.rows.first),
              if (widget.tall)
                ConstrainedBox(
                  constraints: const BoxConstraints(maxHeight: _tallest),
                  child: ListView.builder(
                    controller: _down,
                    primary: false,
                    shrinkWrap: true,
                    padding: EdgeInsets.zero,
                    itemCount: body.length,
                    itemBuilder: (context, at) => row(body[at]),
                  ),
                )
              else
                for (final one in body) row(one),
            ],
          ),
        ),
      );
    },
  );

  /// Stays where it is while the table moves sideways.
  Widget _still(Widget child) => AnimatedBuilder(
    animation: _sideways,
    builder: (context, child) => Transform.translate(
      offset: Offset(
        _sideways.hasClients && _sideways.position.hasContentDimensions
            ? _sideways.offset.clamp(0, _sideways.position.maxScrollExtent)
            : 0,
        0,
      ),
      child: child,
    ),
    child: child,
  );

  Widget _line(_Cells row, List<double> widths) {
    final color = row.kind == _Kind.sum
        ? AppColor.accentSoft
        : AppColor.surface;
    Widget cell(int column) {
      final _Cell(:text, :style, :below, :belowStyle) = row.cells[column];
      final box = Container(
        width: widths[column],
        alignment: row.kind == _Kind.head
            ? (column == 0 ? Alignment.bottomLeft : Alignment.bottomRight)
            : (column == 0 ? Alignment.centerLeft : Alignment.centerRight),
        padding: const EdgeInsets.symmetric(horizontal: _side, vertical: 7.5),
        color: column == 0 ? color : null,
        child: Text.rich(
          TextSpan(
            text: text,
            style: style,
            children: [
              if (below != null) TextSpan(text: '\n$below', style: belowStyle),
            ],
          ),
          textAlign: column == 0 ? TextAlign.start : TextAlign.end,
        ),
      );
      return column == 0 ? _still(box) : box;
    }

    final aloud = row.aloud;
    return Semantics(
      container: aloud != null,
      label: aloud,
      excludeSemantics: true,
      child: DecoratedBox(
        position: DecorationPosition.foreground,
        decoration: const BoxDecoration(
          border: Border(bottom: BorderSide(color: AppColor.hairline)),
        ),
        child: ColoredBox(
          color: color,
          // The first column is the last child: it lies over the others.
          child: IntrinsicHeight(
            child: Row(
              textDirection: TextDirection.rtl,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [for (var at = 4; at >= 0; at--) cell(at)],
            ),
          ),
        ),
      ),
    );
  }

  Widget _gap(_Gap row, double room) => Container(
    alignment: Alignment.centerLeft,
    decoration: const BoxDecoration(
      border: Border(bottom: BorderSide(color: AppColor.hairline)),
    ),
    child: _still(
      SizedBox(
        width: room,
        child: TextButton(
          style: TextButton.styleFrom(
            foregroundColor: AppColor.accent,
            minimumSize: const Size(AppSize.touch, 62),
            shape: const RoundedRectangleBorder(),
          ),
          onPressed: widget.onAll,
          child: Text(
            '· · · ${row.text} · · ·',
            semanticsLabel: row.text,
            style: AppText.caption.copyWith(fontWeight: FontWeight.w600),
          ),
        ),
      ),
    ),
  );
}
