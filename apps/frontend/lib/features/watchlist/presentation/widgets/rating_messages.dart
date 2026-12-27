import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/rating_list.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/info_window.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_history.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_words.dart';
import 'package:app/l10n/app_localizations.dart';

/// The boxes under Rating: one for each kind, the worst first.
class RatingMessages extends StatelessWidget {
  const RatingMessages(this.facts, {required this.support, super.key});

  final BondFacts facts;

  /// The grade in the box, also an own one, ends with (CE).
  final bool support;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final lowered = dangers(facts);
    final raised = [
      for (final signal in facts.ratingSignals)
        if (!signal.danger) signal,
    ];
    final watching = [
      for (final agency in facts.negativeWatches)
        words.agencyWatches(words.agencyName(agency)),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (lowered.isNotEmpty) _changes(words, lowered, MessageTone.danger),
        if (watching.isNotEmpty)
          MessageBox.rows(
            tone: MessageTone.caution,
            title: watching.first,
            rows: watching.sublist(1),
          ),
        if (facts.agencyRatings.length > 1) _AllRatings(facts),
        if (raised.isNotEmpty) _changes(words, raised, MessageTone.good),
        if (support)
          MessageBox.rows(
            tone: MessageTone.support,
            title: words.extraSupport,
            rows: [words.extraSupportNote],
          ),
        if (facts.ratingHistory.isNotEmpty)
          MoreRow(
            words.ratingHistory,
            moreSpoken: words.moreRatingHistory,
            onMore: () => showInfoWindow(
              context,
              title: words.ratingHistory,
              child: RatingHistory(facts.ratingHistory),
            ).ignore(),
          ),
      ],
    );
  }

  Widget _changes(
    AppLocalizations words,
    List<RatingSignal> signals,
    MessageTone tone,
  ) {
    final (title, rows) = words.ratingBox(signals);
    return MessageBox.rows(
      tone: tone,
      title: tone == MessageTone.danger ? words.ratingDanger(title) : title,
      rows: rows,
    );
  }
}

class _AllRatings extends StatelessWidget {
  const _AllRatings(this.facts);

  final BondFacts facts;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final tone = facts.agenciesDiffer ? MessageTone.caution : MessageTone.plain;
    final title = facts.agenciesDiffer
        ? words.agenciesDiffer
        : words.allRatings;
    final shown = ratingsOnForm(facts.agencyRatings, facts.rating);
    final named = {for (final one in shown) one.agency};
    final left = {
      for (final one in facts.agencyRatings)
        if (!named.contains(one.agency)) one.agency,
    }.length;
    final more = left > 0 ? words.moreAgencies(left) : null;
    final rows = [
      for (final one in shown)
        (words.agencyName(one.agency), one.rating, words.monthOrNone(one.on)),
    ];
    final style = AppText.help.copyWith(color: tone.color);
    return MessageBox(
      tone: tone,
      title: title,
      said: [
        title,
        for (final (who, rating, month) in rows) '$who, $rating, $month',
        ?more,
      ].join('. '),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: AppSpace.xxs,
        children: [
          RatingTable(rows, style: style),
          if (more != null) Text(more, style: style),
        ],
      ),
    );
  }
}

/// Agency, rating and date in columns, or together in a row that wraps.
class RatingTable extends StatelessWidget {
  const RatingTable(this.rows, {required this.style, super.key});

  final List<(String, String, String)> rows;
  final TextStyle style;

  @override
  Widget build(BuildContext context) {
    final strong = style.copyWith(fontWeight: FontWeight.w600);
    if (largeLetters(context)) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: AppSpace.s,
        children: [
          for (final (who, rating, month) in rows)
            Wrap(
              spacing: AppSpace.s,
              children: [
                Text(who, style: style),
                Text(rating, style: strong),
                Text(month, style: style),
              ],
            ),
        ],
      );
    }
    const between = EdgeInsetsDirectional.only(
      start: AppSpace.m,
      bottom: AppSpace.xxs,
    );
    return Table(
      columnWidths: const {
        0: FlexColumnWidth(),
        1: IntrinsicColumnWidth(),
        2: IntrinsicColumnWidth(),
      },
      children: [
        for (final (who, rating, month) in rows)
          TableRow(
            children: [
              Text(who, style: style),
              Padding(
                padding: between,
                child: Text(rating, style: strong),
              ),
              Padding(
                padding: between,
                child: Text(month, style: style),
              ),
            ],
          ),
      ],
    );
  }
}
