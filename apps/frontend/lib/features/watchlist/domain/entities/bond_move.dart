/// A payout that was due after the purchase and before today (FEAT-033). All
/// money is paise.
class OldPayout {
  const OldPayout({
    required this.number,
    required this.month,
    required this.on,
    required this.grossMinor,
    required this.netMinor,
    required this.principalMinor,
  });

  /// 1 for the first payout after the purchase.
  final int number;

  /// 2026-11, as the engine names the payout.
  final String month;
  final DateTime on;

  /// The interest before TDS.
  final int grossMinor;

  /// What should have come to the bank: after TDS, with the principal.
  final int netMinor;

  /// 0 except in the last payout of the bond.
  final int principalMinor;
}

typedef OldPayouts = ({
  List<OldPayout> payouts,

  /// The most that can be invested in one company.
  int maximumMinor,
});

/// A goal that can still get a bond, with its first and its last month.
class OpenGoal {
  const OpenGoal({
    required this.id,
    required this.name,
    required this.from,
    required this.to,
  });

  final String id;
  final String name;
  final DateTime from;
  final DateTime to;
}

enum PayoutKind {
  netInterest,
  grossInterest,
  interestAndPrincipal,
  principal,
  maturity,
}

typedef PayoutFit = ({PayoutKind kind, bool tds});

/// What the owner says about one old payout.
class PayoutAnswer {
  const PayoutAnswer(
    this.month, {
    required int this.amountMinor,
    required PayoutFit this.fit,
  });

  const PayoutAnswer.ofTheSeller(this.month) : amountMinor = null, fit = null;

  final String month;

  /// Null when the seller of the bond got it.
  final int? amountMinor;
  final PayoutFit? fit;

  @override
  bool operator ==(Object other) =>
      other is PayoutAnswer &&
      other.month == month &&
      other.amountMinor == amountMinor &&
      other.fit == fit;

  @override
  int get hashCode => Object.hash(month, amountMinor, fit);
}

/// Everything that is stored when a bond goes to the Portfolio.
class BondMove {
  const BondMove({
    required this.quantity,
    required this.investedMinor,
    required this.boughtOn,
    required this.brokerRef,
    this.goalId,
    this.creditDay,
    this.payouts = const [],
  });

  final int quantity;
  final int investedMinor;
  final DateTime boughtOn;
  final String brokerRef;
  final String? goalId;

  /// Only a day that the owner typed in this form.
  final int? creditDay;

  /// The payouts that came or belong to the seller; each other one stays due.
  final List<PayoutAnswer> payouts;

  @override
  bool operator ==(Object other) =>
      other is BondMove &&
      other.quantity == quantity &&
      other.investedMinor == investedMinor &&
      other.boughtOn == boughtOn &&
      other.brokerRef == brokerRef &&
      other.goalId == goalId &&
      other.creditDay == creditDay &&
      other.payouts.length == payouts.length &&
      payouts.indexed.every((one) => other.payouts[one.$1] == one.$2);

  @override
  int get hashCode => Object.hash(
    quantity,
    investedMinor,
    boughtOn,
    brokerRef,
    goalId,
    creditDay,
    Object.hashAll(payouts),
  );
}

/// The boxes of the form that the move needs or checks, from top to bottom.
enum MoveBox { quantity, amount, boughtOn, broker, creditDay }
