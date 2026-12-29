import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/usecases/rating_list.dart';

/// How long the owner thinks before a riskier bond is saved.
enum WaitGroup {
  riskier(15),
  high(30);

  const WaitGroup(this.seconds);

  final int seconds;
}

/// What asks for the wait: a rating, which is "Unrated" or not known without a
/// grade, or a bond without an end date.
typedef RiskyRating = ({
  WaitGroup group,
  String? grade,
  Agency? agency,
  bool unrated,
  bool noEndDate,
});

final _firstRiskier = weaknessOf('BBB+')!;

/// The wait a rating alone asks for; null means none.
WaitGroup? waitOfRating(String? grade) =>
    switch (weaknessOf(grade ?? '') ?? firstHighRisk) {
      final weakness when weakness < _firstRiskier => null,
      final weakness when weakness < firstHighRisk => WaitGroup.riskier,
      _ => WaitGroup.high,
    };

/// The worse of the website's facts and the own ones; null means no wait.
RiskyRating? riskyRating(BondFacts site, OwnValues own) {
  final rating = _worse(site, own);
  if (!site.noEndDate && !own.over(site).noEndDate) return rating;
  return (
    group: WaitGroup.high,
    grade: rating?.grade,
    agency: rating?.agency,
    unrated: rating?.unrated ?? false,
    noEndDate: true,
  );
}

RiskyRating? _worse(BondFacts site, OwnValues own) {
  final ofSite = _risky(site);
  final ofOwn = own.has(Fact.rating) ? _risky(own.over(site)) : null;
  if (ofSite == null || ofOwn == null) return ofSite ?? ofOwn;
  return _rank(ofOwn) > _rank(ofSite) ? ofOwn : ofSite;
}

int _rank(RiskyRating one) => weaknessOf(one.grade ?? '') ?? firstHighRisk;

RiskyRating? _risky(BondFacts facts) {
  final group = waitOfRating(facts.rating);
  if (group == null) return null;
  return (
    group: group,
    grade: weaknessOf(facts.rating ?? '') == null ? null : facts.rating,
    agency: facts.agency,
    unrated: facts.rating == null && (facts.unrated ?? false),
    noEndDate: false,
  );
}
