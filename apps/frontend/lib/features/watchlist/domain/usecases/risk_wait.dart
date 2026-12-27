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

/// The rating that asks for the wait; without a grade it is "Unrated" or not
/// known.
typedef RiskyRating = ({
  WaitGroup group,
  String? grade,
  Agency? agency,
  bool unrated,
});

final _firstRiskier = weaknessOf('BBB+')!;

/// The worse of the website's rating and the own one; null means no wait.
RiskyRating? riskyRating(BondFacts site, OwnValues own) {
  final ofSite = _risky(site);
  final ofOwn = own.has(Fact.rating) ? _risky(own.over(site)) : null;
  if (ofSite == null || ofOwn == null) return ofSite ?? ofOwn;
  return _rank(ofOwn) > _rank(ofSite) ? ofOwn : ofSite;
}

int _rank(RiskyRating one) => weaknessOf(one.grade ?? '') ?? firstHighRisk;

RiskyRating? _risky(BondFacts facts) {
  final weakness = weaknessOf(facts.rating ?? '');
  if (weakness != null && weakness < _firstRiskier) return null;
  return (
    group: weakness != null && weakness < firstHighRisk
        ? WaitGroup.riskier
        : WaitGroup.high,
    grade: weakness == null ? null : facts.rating,
    agency: facts.agency,
    unrated: facts.rating == null && (facts.unrated ?? false),
  );
}
