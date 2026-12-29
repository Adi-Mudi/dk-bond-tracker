import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';

enum RiskSign {
  ended(high: true),
  lowered(high: true),
  noEndDate(high: true),
  unrated(high: true),
  lowRating(high: true),
  unknownRating(high: false),
  unsecured(high: true),
  lowCover(high: true),
  atMaturity(high: false),
  earlyEnd(high: false),
  paidLast(high: false),
  paidLastPerpetual(high: true);

  const RiskSign({required this.high});

  final bool high;
}

enum CoverStep { full, partly, low, unknown }

const _full = 100;
const _low = 75;
const indiaTime = Duration(hours: 5, minutes: 30);

final _letters = RegExp('^[A-D]+');

/// The day in India at [now], as midnight UTC of that day.
DateTime indiaDay(DateTime now) {
  final there = now.toUtc().add(indiaTime);
  return DateTime.utc(there.year, there.month, there.day);
}

/// True when the last day of the bond is before [today] in India.
bool hasEnded(BondFacts facts, DateTime today) {
  final end = facts.maturityDate;
  return end != null &&
      DateTime.utc(end.year, end.month, end.day).isBefore(today);
}

List<RatingSignal> dangers(BondFacts facts) => [
  for (final signal in facts.ratingSignals)
    if (signal.danger) signal,
];

/// True when the agency of the shown rating stands in the red box.
bool shownRatingInDanger(BondFacts facts) =>
    facts.rating != null &&
    dangers(facts).any((signal) => signal.agency == facts.agency);

RiskSign? ratingRisk(BondFacts facts) {
  final rating = facts.rating;
  if (rating == null) {
    return (facts.unrated ?? false) ? RiskSign.unrated : RiskSign.unknownRating;
  }
  return switch (_letters.stringMatch(rating)) {
    'BB' || 'B' || 'CCC' || 'CC' || 'C' || 'D' => RiskSign.lowRating,
    _ => null,
  };
}

/// The step of the cover tag; null when the box Security has no tag.
CoverStep? coverStep(BondFacts facts) {
  if (facts.secured != true) return null;
  return switch (facts.assetCover?.percent) {
    null => CoverStep.unknown,
    >= _full => CoverStep.full,
    >= _low => CoverStep.partly,
    _ => CoverStep.low,
  };
}

RiskSign? securityRisk(BondFacts facts) => facts.secured == false
    ? RiskSign.unsecured
    : coverStep(facts) == CoverStep.low
    ? RiskSign.lowCover
    : null;

RiskSign? payoutRisk(BondFacts facts) =>
    facts.payoutCycle == 'atMaturity' ? RiskSign.atMaturity : null;

RiskSign? paidLastRisk(BondFacts facts) => switch (facts.paidLast) {
  null => null,
  PaidLast.subordinated => RiskSign.paidLast,
  PaidLast.perpetual => RiskSign.paidLastPerpetual,
};

/// The coupon is 0: all the money comes at the end.
bool isZeroCoupon(BondFacts facts) => facts.couponPercent == 0;

/// Little interest, sold far below its face value (FE-D-44).
bool isDeepDiscount(BondFacts facts) =>
    facts.deepDiscount && (facts.couponPercent ?? 0) > 0;

/// True when the rating rests on the support of somebody else and holds.
bool hasExtraSupport(BondFacts facts) {
  final rating = facts.rating ?? '';
  return rating.endsWith('(CE)') && _letters.stringMatch(rating) != 'D';
}

List<RiskSign> riskSigns(BondFacts facts, DateTime today) => [
  if (hasEnded(facts, today)) RiskSign.ended,
  if (dangers(facts).isNotEmpty) RiskSign.lowered,
  if (facts.noEndDate) RiskSign.noEndDate,
  for (final sign in [
    ratingRisk(facts),
    securityRisk(facts),
    payoutRisk(facts),
  ])
    if (sign != null && sign != RiskSign.unknownRating) sign,
  if (facts.earlyEnd != null) RiskSign.earlyEnd,
  ?paidLastRisk(facts),
];
