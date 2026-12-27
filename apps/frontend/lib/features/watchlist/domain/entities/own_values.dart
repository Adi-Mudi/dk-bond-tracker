import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';

/// The boxes with a fact of the websites; rating and agency are one pair.
enum Fact {
  company,
  rating,
  coupon,
  faceValue,
  payoutCycle,
  issuerType,
  listingStatus,
  maturityDate,
  creditDay,
  secured,
}

/// A grade with its agency; both null means "Unrated".
typedef OwnRating = ({String? grade, Agency? agency});

/// A day; null means "No end date".
typedef OwnEnd = ({DateTime? day});

/// What the owner put beside the facts of the websites.
class OwnValues {
  const OwnValues([this._all = const {}]);

  static const none = OwnValues();

  final Map<Fact, Object> _all;

  bool get isEmpty => _all.isEmpty;
  bool has(Fact fact) => _all.containsKey(fact);

  String? get company => _all[Fact.company] as String?;
  OwnRating? get rating => _all[Fact.rating] as OwnRating?;
  double? get coupon => _all[Fact.coupon] as double?;
  int? get faceValueMinor => _all[Fact.faceValue] as int?;
  String? get payoutCycle => _all[Fact.payoutCycle] as String?;
  String? get issuerType => _all[Fact.issuerType] as String?;
  String? get listingStatus => _all[Fact.listingStatus] as String?;
  OwnEnd? get end => _all[Fact.maturityDate] as OwnEnd?;
  int? get creditDay => _all[Fact.creditDay] as int?;
  bool? get secured => _all[Fact.secured] as bool?;

  /// [value] is of the type of the getter; null takes the own value away.
  OwnValues put(Fact fact, Object? value) => OwnValues({
    for (final MapEntry(:key, value: old) in _all.entries)
      if (key != fact) key: old,
    fact: ?value,
  });

  /// The facts that count: the own value where there is one.
  BondFacts over(BondFacts site) {
    final ownRating = rating;
    final ownEnd = end;
    return BondFacts(
      isin: site.isin,
      company: company ?? site.company,
      rating: ownRating == null ? site.rating : ownRating.grade,
      agency: ownRating == null ? site.agency : ownRating.agency,
      unrated: ownRating == null ? site.unrated : ownRating.grade == null,
      issuerType: issuerType ?? site.issuerType,
      couponPercent: coupon ?? site.couponPercent,
      faceValueMinor: faceValueMinor ?? site.faceValueMinor,
      payoutCycle: payoutCycle ?? site.payoutCycle,
      secured: secured ?? site.secured,
      assetCover: has(Fact.secured) ? null : site.assetCover,
      maturityDate: ownEnd == null ? site.maturityDate : ownEnd.day,
      noEndDate: ownEnd == null ? site.noEndDate : ownEnd.day == null,
      creditDay: creditDay ?? site.creditDay,
      listingStatus: listingStatus ?? site.listingStatus,
      agencyRatings: site.agencyRatings,
      agenciesDiffer: site.agenciesDiffer,
      ratingSignals: site.ratingSignals,
      ratingHistory: site.ratingHistory,
      negativeWatches: site.negativeWatches,
      nextInterest: _movesInterest ? null : site.nextInterest,
      nextInterestEstimated: site.nextInterestEstimated,
      older: site.older,
      earlyEnd: site.earlyEnd,
      paidLast: site.paidLast,
      plan: _movesInterest || has(Fact.coupon) ? null : site.plan,
      liquidity: site.liquidity,
      sources: site.sources,
    );
  }

  bool get _movesInterest =>
      has(Fact.payoutCycle) || has(Fact.creditDay) || has(Fact.maturityDate);

  @override
  bool operator ==(Object other) =>
      other is OwnValues &&
      other._all.length == _all.length &&
      _all.entries.every((one) => other._all[one.key] == one.value);

  @override
  int get hashCode => Object.hashAllUnordered([
    for (final MapEntry(:key, :value) in _all.entries) Object.hash(key, value),
  ]);
}
