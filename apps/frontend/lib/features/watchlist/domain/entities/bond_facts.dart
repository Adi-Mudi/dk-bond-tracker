import 'package:app/features/watchlist/domain/entities/fact_source.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';

/// The assets behind a secured bond, as a website told them.
class AssetCover {
  const AssetCover({this.percent, this.withInterest = false, this.text});

  final double? percent;
  final bool withInterest;
  final String? text;
}

/// The company may pay the bond back early, from [from] when it is known.
class EarlyEnd {
  const EarlyEnd([this.from]);

  final DateTime? from;
}

/// Other lenders get their money first when the company fails.
enum PaidLast { subordinated, perpetual }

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
    this.assetCover,
    this.maturityDate,
    this.noEndDate = false,
    this.creditDay,
    this.listingStatus,
    this.unrated,
    this.agencyRatings = const [],
    this.agenciesDiffer = false,
    this.ratingSignals = const [],
    this.ratingHistory = const [],
    this.negativeWatches = const [],
    this.older = const [],
    this.earlyEnd,
    this.paidLast,
    this.deepDiscount = false,
    this.plan,
    this.liquidity,
    this.sources = FactSources.none,
  });

  final String isin;
  final String? company;
  final String? rating;
  final Agency? agency;
  final String? issuerType;
  final double? couponPercent;
  final int? faceValueMinor;
  final String? payoutCycle;
  final bool? secured;
  final AssetCover? assetCover;
  final DateTime? maturityDate;
  final bool noEndDate;
  final int? creditDay;
  final String? listingStatus;
  final bool? unrated;

  /// The latest rating of each agency, the newest first; empty with one agency.
  final List<AgencyRating> agencyRatings;
  final bool agenciesDiffer;
  final List<RatingSignal> ratingSignals;
  final List<AgencyHistory> ratingHistory;
  final List<Agency> negativeWatches;

  /// Names of the shown facts that come from an earlier Fetch, in form order.
  final List<String> older;
  final EarlyEnd? earlyEnd;
  final PaidLast? paidLast;

  /// A website itself calls the bond so; never guessed from the coupon.
  final bool deepDiscount;

  /// Months left and payments by these facts; null when an own value moves it.
  final PayoutPlan? plan;
  final Liquidity? liquidity;
  final FactSources sources;
}

sealed class LookupOutcome {
  const LookupOutcome();
}

class BondFound extends LookupOutcome {
  const BondFound(this.facts, [this.own = OwnValues.none]);

  final BondFacts facts;

  /// Kept from the same bond at another broker.
  final OwnValues own;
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
