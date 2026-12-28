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
  const RatingTable(this.lines, {required this.style, super.key});

  static const _longestName = 88.0;

  /// "Date not known" takes two lines, a month one.
  static const _longestMonth = 66.0;
  static const _between = EdgeInsetsDirectional.only(start: AppSpace.s);

  final List<RatingLine> lines;
  final TextStyle style;

  @override
  Widget build(BuildContext context) => largeLetters(context)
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
                      Text(line.agency, style: _strong),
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
                      child: Text(line.agency, style: _strong),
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
