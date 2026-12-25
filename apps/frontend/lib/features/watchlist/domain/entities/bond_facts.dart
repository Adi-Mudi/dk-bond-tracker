class AgencyRating {
  const AgencyRating({required this.agency, required this.rating});

  final String agency;
  final String rating;
}

class BondFacts {
  const BondFacts({
    required this.isin,
    this.company,
    this.rating,
    this.agency,
    this.issuerType,
    this.couponPercent,
    this.faceValueMinor,
    this.payoutCycle,
    this.secured,
    this.maturityDate,
    this.creditDay,
    this.listingStatus,
    this.unrated,
    this.agencyRatings = const [],
    this.nextInterest,
    this.nextInterestEstimated = false,
  });

  final String isin;
  final String? company;
  final String? rating;
  final String? agency;
  final String? issuerType;
  final double? couponPercent;
  final int? faceValueMinor;
  final String? payoutCycle;
  final bool? secured;
  final DateTime? maturityDate;
  final int? creditDay;
  final String? listingStatus;
  final bool? unrated;
  final List<AgencyRating> agencyRatings;
  final DateTime? nextInterest;
  final bool nextInterestEstimated;
}

sealed class LookupOutcome {
  const LookupOutcome();
}

class BondFound extends LookupOutcome {
  const BondFound(this.facts);

  final BondFacts facts;
}

class BondUnknown extends LookupOutcome {
  const BondUnknown();
}

class IsinRefused extends LookupOutcome {
  const IsinRefused();
}

class AskedToWait extends LookupOutcome {
  const AskedToWait(this.seconds);

  final int seconds;
}

class NoInternet extends LookupOutcome {
  const NoInternet();
}

class NoAnswer extends LookupOutcome {
  const NoAnswer();
}

class AppFault extends LookupOutcome {
  const AppFault();
}
