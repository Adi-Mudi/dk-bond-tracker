import 'dart:math' as math;

import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';

class MonthCell {
  const MonthCell(this.text, this.style, {this.below, this.belowStyle});

  final String text;
  final TextStyle style;
  final String? below;
  final TextStyle? belowStyle;
}

enum RowKind { head, month, sum }

sealed class GridRow {
  const GridRow();
}

class MonthCells extends GridRow {
  const MonthCells(this.aloud, this.cells, {this.kind = RowKind.month});

  /// The row as one sentence; the head has none, each row says its words.
  final String? aloud;
  final List<MonthCell> cells;
  final RowKind kind;
}

class MoreMonths extends GridRow {
  const MoreMonths(this.text);

  final String text;
}

/// Five columns. The first one stays in sight when the others move sideways,
/// and the head stays when all months are open.
class MonthGrid extends StatefulWidget {
  const MonthGrid({
    required this.rows,
    required this.tall,
    required this.onAll,
    super.key,
  });

  final List<GridRow> rows;
  final bool tall;
  final VoidCallback onAll;

  @override
  State<MonthGrid> createState() => _MonthGridState();
}

class _MonthGridState extends State<MonthGrid> {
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
      if (row is! MonthCells) continue;
      for (final (column, cell) in row.cells.indexed) {
        // The sum wraps: only the longer half counts.
        if (row.kind == RowKind.sum && column == 0) {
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
      Widget row(GridRow row) => switch (row) {
        MonthCells() => _line(row, widths),
        MoreMonths() => _gap(row, box.maxWidth),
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

  Widget _line(MonthCells row, List<double> widths) {
    final color = row.kind == RowKind.sum
        ? AppColor.accentSoft
        : AppColor.surface;
    Widget cell(int column) {
      final MonthCell(:text, :style, :below, :belowStyle) = row.cells[column];
      final box = Container(
        width: widths[column],
        alignment: row.kind == RowKind.head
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

  Widget _gap(MoreMonths row, double room) => Container(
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
