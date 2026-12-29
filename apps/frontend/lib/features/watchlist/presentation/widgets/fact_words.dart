import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';
import 'package:app/l10n/app_localizations.dart';

extension FactWords on AppLocalizations {
  String boxName(NeededBox box) => switch (box) {
    NeededBox.company => factCompany,
    NeededBox.rating => factRating,
    NeededBox.agency => factAgency,
    NeededBox.coupon => coupon,
    NeededBox.expectedYield => expectedYieldRow,
    NeededBox.faceValue => faceValue,
    NeededBox.payoutCycle => factPayoutCycle,
    NeededBox.issuerType => factIssuerType,
    NeededBox.listingStatus => factListingStatus,
    NeededBox.maturityDate => factMaturityDate,
    NeededBox.creditDay => factCreditDay,
    NeededBox.secured => factSecured,
  };

  /// The names in the order of the form.
  String boxNames(Set<NeededBox> boxes) => [
    for (final box in NeededBox.values)
      if (boxes.contains(box)) boxName(box),
  ].join(', ');

  /// "Rating, Rating Agency and Coupon do not match the website. …"
  String changedNames(Set<NeededBox> boxes) {
    final names = [
      for (final box in NeededBox.values)
        if (boxes.contains(box)) boxName(box),
    ];
    if (names.length == 1) return changedOne(names.single);
    final first = names.sublist(0, names.length - 1).join(', ');
    return changedMany(first, names.last);
  }

  /// The label of the box that shows a fact.
  String? factName(String fact) => switch (fact) {
    'company' => factCompany,
    'rating' => factRating,
    'couponPercent' => factCoupon,
    'faceValue' => factFaceValue,
    'payoutCycle' => factPayoutCycle,
    'issuerType' => factIssuerType,
    'listingStatus' => factListingStatus,
    'maturityDate' => factMaturityDate,
    'creditDay' => factCreditDay,
    'secured' => factSecured,
    _ => null,
  };

  String? issuerTypeName(String? type) => switch (type) {
    'corporate_bond' => issuerCorporateBond,
    'ncd' => issuerNcd,
    'sdi' => issuerSdi,
    'government' => issuerGovernment,
    'fd' => issuerFd,
    'nbfc' => issuerNbfc,
    _ => null,
  };

  String agencyName(Agency agency) => switch (agency.code) {
    'crisil' => agencyCrisil,
    'icra' => agencyIcra,
    'care' => agencyCare,
    'acuite' => agencyAcuite,
    'indiaRatings' => agencyIndiaRatings,
    _ => switch (agency.name?.trim()) {
      null || '' => agencyOther,
      final name => _capitals(name),
    },
  };

  String _capitals(String name) => [
    for (final word in name.split(RegExp(r'\s+')))
      '${word[0].toUpperCase()}${word.substring(1)}',
  ].join(' ');

  String? payoutCycleName(String? cycle) => switch (cycle) {
    'monthly' => cycleMonthly,
    'quarterly' => cycleQuarterly,
    'halfYearly' => cycleHalfYearly,
    'annual' => cycleAnnual,
    'atMaturity' => cycleAtMaturity,
    _ => null,
  };

  String? listingStatusName(String? status) => switch (status) {
    'listed' => listingListed,
    'unlisted' => listingUnlisted,
    _ => null,
  };
}
