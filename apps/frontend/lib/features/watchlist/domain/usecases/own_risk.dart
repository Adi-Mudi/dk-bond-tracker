import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/rating_list.dart';

/// The risk signs of the websites and of the own values together: the worse
/// of the two counts, so an own value can add a sign and never take one away.
class CountedRisk {
  factory CountedRisk(BondFacts site, OwnValues own, DateTime today) {
    final counted = own.over(site);
    final bySite = riskSigns(site, today);
    final byOwn = riskSigns(counted, today);
    final ownRating = own.has(Fact.rating) ? ratingRisk(counted) : null;
    final siteRating = ratingRisk(site);
    final ratingFromOwn =
        ownRating != null &&
        ownRating.high &&
        (siteRating == null ||
            !siteRating.high ||
            (weaknessOf(counted.rating ?? '') ?? -1) >
                (weaknessOf(site.rating ?? '') ?? 99));
    final found = {
      for (final sign in [...bySite, ...byOwn])
        if (!_ofRating(sign) &&
            !(sign == RiskSign.lowCover && own.has(Fact.secured)))
          sign,
      if (ratingFromOwn)
        ownRating
      else if (siteRating != null && siteRating.high)
        siteRating,
    };
    return CountedRisk._(
      signs: [
        for (final sign in RiskSign.values)
          if (found.contains(sign)) sign,
      ],
      rating: ratingFromOwn ? counted.rating : site.rating,
      end: hasEnded(site, today)
          ? site.maturityDate
          : hasEnded(counted, today)
          ? counted.maturityDate
          : null,
      blocksSave: hasEnded(counted, today),
    );
  }

  const CountedRisk._({
    required this.signs,
    required this.rating,
    required this.end,
    required this.blocksSave,
  });

  final List<RiskSign> signs;

  /// The grade behind the sign of a low rating.
  final String? rating;

  /// The day a bond ended; the one of the website first.
  final DateTime? end;

  /// Save is off by the date that counts: the own one, else the website's.
  final bool blocksSave;

  bool has(RiskSign sign) => signs.contains(sign);
}

bool _ofRating(RiskSign sign) =>
    sign == RiskSign.unrated ||
    sign == RiskSign.lowRating ||
    sign == RiskSign.unknownRating;

/// True when the owner typed a better grade than the websites give; Unrated
/// counts like the first grade of a high risk.
bool ownRatingIsBetter(BondFacts site, OwnValues own) {
  final typed = own.rating;
  if (typed == null) return false;
  final mine = weaknessOf(typed.grade ?? '');
  final theirs =
      weaknessOf(site.rating ?? '') ??
      (site.rating == null && (site.unrated ?? false) ? firstHighRisk : null);
  return mine != null && theirs != null && mine < theirs;
}
