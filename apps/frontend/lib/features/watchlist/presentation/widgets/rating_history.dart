import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_words.dart';
import 'package:app/l10n/app_localizations.dart';

/// Every known change of each agency, the newest first.
class RatingHistory extends StatelessWidget {
  const RatingHistory(this.agencies, {super.key});

  final List<AgencyHistory> agencies;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        for (final (at, one) in agencies.indexed) ...[
          if (at > 0) const SizedBox(height: AppSpace.m),
          Semantics(
            header: true,
            child: Text(
              words.agencyName(one.agency),
              style: AppText.button.copyWith(
                color: AppColor.accent,
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
          for (final change in one.changes) _ChangeRow(change),
        ],
      ],
    );
  }
}

class _ChangeRow extends StatelessWidget {
  const _ChangeRow(this.change);

  static const _month = 104.0;
  static const _rating = 72.0;

  final RatingChange change;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final (sign, name, color) = switch (change.kind) {
      ChangeKind.lowered => ('▼ ', words.changeLowered, AppColor.error),
      ChangeKind.raised => ('▲ ', words.changeRaised, AppColor.success),
      ChangeKind.withdrawn => ('', words.changeWithdrawn, AppColor.warning),
      ChangeKind.firstRating => ('', words.changeFirstRating, AppColor.slate),
      ChangeKind.firstKnown => ('', words.changeFirstKnown, AppColor.slate),
      ChangeKind.ratedAgain => ('', words.changeRatedAgain, AppColor.slate),
    };
    final month = words.monthOrNone(change.on);
    final wide = MediaQuery.textScalerOf(context).scale(1);
    Widget cell(double width, String text, FontWeight weight) => ConstrainedBox(
      constraints: BoxConstraints(minWidth: width * wide),
      child: Text(text, style: AppText.body.copyWith(fontWeight: weight)),
    );
    return Semantics(
      container: true,
      label: spoken('$month, ${change.rating ?? words.noRating}, $name'),
      excludeSemantics: true,
      child: Padding(
        padding: const EdgeInsets.only(top: AppSpace.xs),
        child: Wrap(
          children: [
            cell(_month, month, FontWeight.w400),
            cell(_rating, change.rating ?? '–', FontWeight.w600),
            if (change.kind == ChangeKind.withdrawn)
              Padding(
                padding: const EdgeInsetsDirectional.only(
                  top: AppSpace.xxs,
                  end: AppSpace.xs,
                ),
                child: Icon(Icons.close, size: AppSize.iconSmall, color: color),
              ),
            Text(
              '$sign$name',
              style: AppText.body.copyWith(
                color: color,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
