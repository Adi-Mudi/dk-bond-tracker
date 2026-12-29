/// How long a bond still runs and what it still pays; the engine counts it.
class PayoutPlan {
  const PayoutPlan({
    this.end,
    this.noEndDate = false,
    this.ended = false,
    this.monthsLeft,
    this.daysLeft,
    this.endsSoon = false,
    this.paymentsLeft,
    this.nextInterest,
    this.nextInterestEstimated = false,
  });

  final DateTime? end;
  final bool noEndDate;
  final bool ended;

  /// Whole months; 0 when less than one month is left.
  final int? monthsLeft;
  final int? daysLeft;

  /// 90 days or less.
  final bool endsSoon;
  final int? paymentsLeft;
  final DateTime? nextInterest;
  final bool nextInterestEstimated;

  /// Something can be said about the time that is left.
  bool get isKnown => noEndDate || ended || monthsLeft != null;
}

/// What the plan of a bond depends on.
typedef PlanQuestion = ({
  String isin,
  String? payoutCycle,
  DateTime? maturityDate,
  bool noEndDate,
  int? creditDay,
  double? couponPercent,
});
