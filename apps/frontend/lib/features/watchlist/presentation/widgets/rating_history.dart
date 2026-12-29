import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_table.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_words.dart';
import 'package:app/l10n/app_localizations.dart';

/// The rating of today and every known change of each agency, the newest
/// first, with the name of the agency in every line.
class RatingHistory extends StatelessWidget {
  const RatingHistory(this.agencies, {super.key});

  final List<AgencyHistory> agencies;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return RatingTable(
      [
        for (final one in agencies)
          for (final (at, change) in one.rows.indexed)
            _line(words, one.agency, change, first: at == 0),
      ],
      style: AppText.help.copyWith(color: AppColor.ink),
      inWindow: true,
    );
  }

  static RatingLine _line(
    AppLocalizations words,
    Agency agency,
    RatingChange change, {
    required bool first,
  }) {
    final (sign, name, color) = switch (change.kind) {
      ChangeKind.lowered => ('▼ ', words.changeLowered, AppColor.error),
      ChangeKind.raised => ('▲ ', words.changeRaised, AppColor.success),
      ChangeKind.withdrawn => ('', words.changeWithdrawn, AppColor.warning),
      ChangeKind.firstRating => ('', words.changeFirstRating, AppColor.slate),
      ChangeKind.firstKnown => ('', words.changeFirstKnown, AppColor.slate),
      ChangeKind.ratedAgain => ('', words.changeRatedAgain, AppColor.slate),
      ChangeKind.latest => ('', words.ratingLatest, AppColor.slate),
    };
    return RatingLine(
      agency: words.agencyName(agency),
      rating: change.rating ?? '–',
      spokenRating: change.rating ?? words.noRating,
      month: words.monthOrNone(change.on),
      word: '$sign$name',
      sign: change.kind == ChangeKind.withdrawn ? Icons.close : null,
      color: color,
      startsAgency: first,
    );
  }
}
