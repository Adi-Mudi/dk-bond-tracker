import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';

/// Expected Yield and the boxes of A, B and C that must be full before a bond is saved, in the
/// order of the form (FEAT-246).
enum NeededBox {
  expectedYield(null),
  company(Fact.company),
  rating(Fact.rating),
  agency(Fact.rating),
  coupon(Fact.coupon),
  faceValue(Fact.faceValue),
  payoutCycle(Fact.payoutCycle),
  issuerType(Fact.issuerType),
  listingStatus(Fact.listingStatus),
  maturityDate(Fact.maturityDate),
  creditDay(Fact.creditDay),
  secured(Fact.secured);

  const NeededBox(this.fact);

  /// The box with a pencil; Expected Yield is always typed.
  final Fact? fact;
}

/// The boxes that are still empty; [facts] are the values that count.
///
/// A rating that no website tells is "Not known" and full once a website found
/// the bond: the 30 seconds of a high risk stand before its Save.
Set<NeededBox> emptyBoxes(BondFacts facts, double? expectedYield) {
  final noRating =
      facts.rating == null && ((facts.unrated ?? false) || _isFound(facts));
  return {
    if (expectedYield == null) NeededBox.expectedYield,
    if ((facts.company ?? '').trim().isEmpty) NeededBox.company,
    if (facts.rating == null && !noRating) NeededBox.rating,
    if (facts.agency == null && !noRating) NeededBox.agency,
    if (facts.couponPercent == null) NeededBox.coupon,
    if (facts.faceValueMinor == null) NeededBox.faceValue,
    if (facts.payoutCycle == null) NeededBox.payoutCycle,
    if (facts.issuerType == null) NeededBox.issuerType,
    if (facts.listingStatus == null) NeededBox.listingStatus,
    if (facts.maturityDate == null && !facts.noEndDate) NeededBox.maturityDate,
    if (facts.payoutCycle != 'atMaturity' && facts.creditDay == null)
      NeededBox.creditDay,
    if (facts.secured == null) NeededBox.secured,
  };
}

bool _isFound(BondFacts facts) =>
    facts.sources.websites > 0 || facts.ratingHistory.isNotEmpty;
