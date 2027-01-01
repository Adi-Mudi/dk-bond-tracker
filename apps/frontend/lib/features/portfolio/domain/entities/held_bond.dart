enum BondState { danger, maturing, onGoing, matured }

enum DangerReason { missedPayout, ratingLowered }

enum PayoutCycle { monthly, quarterly, halfYearly, annual, atMaturity }

enum IssuerType { corporateBond, ncd, sdi, government, fd, nbfc }

/// Which payout stands on the card.
enum PayoutLabel { missed, next, last }

/// One bond of the Portfolio as the list shows it. Amounts are paise, days
/// have no time. Null is what nobody told.
class HeldBond {
  const HeldBond({
    required this.id,
    required this.company,
    required this.isin,
    required this.investedMinor,
    required this.state,
    required this.payoutLabel,
    this.reason,
    this.payoutDay,
    this.payoutsDue = 0,
    this.agency,
    this.rating,
    this.ratingLowered = false,
    this.secured,
    this.issuerType,
    this.cycle,
    this.broker,
    this.brokerRef,
    this.goalName,
  });

  final String id;
  final String company;
  final String isin;
  final int investedMinor;
  final BondState state;

  /// Only with [BondState.danger].
  final DangerReason? reason;
  final PayoutLabel payoutLabel;
  final DateTime? payoutDay;

  /// Payouts that are over and not entered.
  final int payoutsDue;
  final String? agency;
  final String? rating;

  /// An agency lowered it since the purchase.
  final bool ratingLowered;
  final bool? secured;
  final IssuerType? issuerType;
  final PayoutCycle? cycle;

  /// The broker of the Watchlist.
  final String? broker;

  /// What the owner typed at the Move.
  final String? brokerRef;
  final String? goalName;
}
