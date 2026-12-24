import 'package:app/features/watchlist/domain/entities/bond_facts.dart';

enum RiskSign {
  unrated(high: true),
  lowRating(high: true),
  middleRating(high: false),
  unsecured(high: true),
  atMaturity(high: false);

  const RiskSign({required this.high});

  final bool high;
}

final _governmentIsin = RegExp(r'^IN\d');
final _letters = RegExp('^[A-D]+');

bool _isGovernment(BondFacts facts) =>
    facts.issuerType == 'government' || _governmentIsin.hasMatch(facts.isin);

RiskSign? ratingRisk(BondFacts facts) {
  final rating = facts.rating;
  if (rating == null) {
    return (facts.unrated ?? false) && !_isGovernment(facts)
        ? RiskSign.unrated
        : null;
  }
  return switch (_letters.stringMatch(rating)) {
    'BBB' => RiskSign.middleRating,
    'BB' || 'B' || 'C' || 'D' => RiskSign.lowRating,
    _ => null,
  };
}

RiskSign? securityRisk(BondFacts facts) =>
    facts.secured == false && !_isGovernment(facts) ? RiskSign.unsecured : null;

RiskSign? payoutRisk(BondFacts facts) =>
    facts.payoutCycle == 'atMaturity' ? RiskSign.atMaturity : null;

List<RiskSign> riskSigns(BondFacts facts) => [
  ?ratingRisk(facts),
  ?securityRisk(facts),
  ?payoutRisk(facts),
];
