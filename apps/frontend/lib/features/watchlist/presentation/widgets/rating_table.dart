import 'dart:math' as math;

import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/large_letters.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_words.dart';

/// One line: "CRISIL, AA, Dec 2026, Latest".
class RatingLine {
  const RatingLine({
    required this.agency,
    required this.rating,
    required this.month,
    required this.word,
    this.sign,
    this.color,
    this.startsAgency = false,
    this.spokenRating,
  });

  final String agency;
  final String rating;
  final String month;
  final String word;
  final IconData? sign;

  /// The colour of [word]; null for the one of the table.
  final Color? color;

  /// A thin line above parts the agencies.
  final bool startsAgency;

  /// For TalkBack, when [rating] is only a dash.
  final String? spokenRating;

  String get said => '$agency, ${spokenRating ?? rating}, $month, $word';
}

/// Agency, rating, date and what it is: the same four columns in the list of
/// the form and in the window Rating history (FE-D-47).
class RatingTable extends StatelessWidget {
  const RatingTable(
    this.lines, {
    required this.style,
    this.inWindow = false,
    super.key,
  });

  static const _longestName = 88.0;

  /// "Date not known" takes two lines, a month one.
  static const _longestMonth = 78.0;

  /// What the window and the box of the form take from the page.
  static const _aroundWindow = 76.0;
  static const _aroundBox = 104.0;
  static const _between = EdgeInsetsDirectional.only(start: AppSpace.s);

  final List<RatingLine> lines;
  final TextStyle style;

  /// The window Rating history: more room, and strong names of agencies.
  final bool inWindow;

  @override
  Widget build(BuildContext context) => largeLetters(context) || !_fits(context)
      ? Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            for (final line in lines)
              Semantics(
                container: true,
                label: spoken(line.said),
                excludeSemantics: true,
                child: Container(
                  decoration: _parted(line),
                  padding: _room(line),
                  child: Wrap(
                    spacing: AppSpace.s,
                    children: [
                      Text(line.agency, style: _name),
                      Text(line.rating, style: _strong),
                      Text(line.month, style: style),
                      _word(line),
                    ],
                  ),
                ),
              ),
          ],
        )
      : Table(
          columnWidths: {
            0: _atMost(context, _longestName),
            1: const IntrinsicColumnWidth(),
            2: _atMost(context, _longestMonth),
            3: const FlexColumnWidth(),
          },
          children: [
            for (final line in lines)
              TableRow(
                decoration: _parted(line),
                children: [
                  Semantics(
                    container: true,
                    label: spoken(line.said),
                    excludeSemantics: true,
                    child: Padding(
                      padding: _room(line),
                      child: Text(line.agency, style: _name),
                    ),
                  ),
                  for (final cell in [
                    Text(line.rating, style: _strong),
                    Text(line.month, style: style),
                    _word(line),
                  ])
                    ExcludeSemantics(
                      child: Padding(
                        padding: _room(line).add(_between),
                        child: cell,
                      ),
                    ),
                ],
              ),
          ],
        );

  static TableColumnWidth _atMost(BuildContext context, double width) =>
      MinColumnWidth(
        const IntrinsicColumnWidth(),
        FixedColumnWidth(MediaQuery.textScalerOf(context).scale(width)),
      );

  /// No word is broken and no month takes two lines.
  bool _fits(BuildContext context) {
    final letters = MediaQuery.textScalerOf(context);
    double widest(Iterable<String> texts) => [
      for (final text in texts)
        TextPainter.computeWidth(
          text: TextSpan(text: text, style: _strong),
          textDirection: Directionality.of(context),
          textScaler: letters,
        ),
    ].fold(0, math.max);
    final signs = lines.any((line) => line.sign != null);
    final needed =
        math.min(
          widest([for (final line in lines) line.agency]),
          letters.scale(_longestName),
        ) +
        widest([for (final line in lines) line.rating]) +
        math.min(
          widest([for (final line in lines) line.month]),
          letters.scale(_longestMonth),
        ) +
        widest([for (final line in lines) ...line.word.split(' ')]) +
        (signs ? AppSize.iconSmall : 0) +
        3 * AppSpace.s;
    return needed <=
        MediaQuery.sizeOf(context).width -
            (inWindow ? _aroundWindow : _aroundBox);
  }

  TextStyle get _name => inWindow ? _strong : style;

  TextStyle get _strong => style.copyWith(fontWeight: FontWeight.w600);

  EdgeInsets _room(RatingLine line) => EdgeInsets.only(
    top: line.startsAgency ? AppSpace.s : AppSpace.xxs,
    bottom: AppSpace.xxs,
  );

  BoxDecoration? _parted(RatingLine line) => line.startsAgency
      ? const BoxDecoration(
          border: Border(top: BorderSide(color: AppColor.hairline)),
        )
      : null;

  Widget _word(RatingLine line) {
    final color = line.color ?? style.color;
    final text = Text(
      line.word,
      style: style.copyWith(
        color: color,
        fontWeight: line.color == null ? null : FontWeight.w600,
      ),
    );
    if (line.sign == null) return text;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(line.sign, size: AppSize.iconSmall, color: color),
        Flexible(child: text),
      ],
    );
  }
}
