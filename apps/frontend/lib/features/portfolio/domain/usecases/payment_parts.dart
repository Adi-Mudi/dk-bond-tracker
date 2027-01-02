import 'dart:math' as math;

import 'package:app/features/portfolio/domain/entities/payment.dart';

/// A tenth of the interest, half up, as the engine does it.
int tdsOf(int grossMinor) => (grossMinor + 5) ~/ 10;

/// The TDS that was taken before [netMinor] came in: a ninth, half up.
int _tdsBefore(int netMinor) => (2 * netMinor + 9) ~/ 18;

/// At most ₹ 1 apart, or 1% of the planned amount up to ₹ 5.
bool near(int amountMinor, int plannedMinor) =>
    plannedMinor > 0 &&
    (amountMinor - plannedMinor).abs() <=
        math.max(100, math.min(500, plannedMinor ~/ 100));

/// What a payment of [type] would be if it came as planned; null for an early
/// exit.
int? plannedFor(PaymentType type, PaymentMonth month) {
  final net = month.planned?.netMinor ?? 0;
  return switch (type) {
    PaymentType.netInterest => net,
    PaymentType.grossInterest => month.planned?.grossMinor ?? 0,
    PaymentType.principal => month.principalMinor,
    PaymentType.interestAndPrincipal ||
    PaymentType.maturity => net + month.principalMinor,
    PaymentType.earlyExit => null,
  };
}

/// All the principal that is left on the last payout day: this payment ends the bond.
bool _endsBond(int? amountMinor, PaymentMonth month) =>
    amountMinor != null &&
    !month.isEndedElsewhere &&
    month.isLast &&
    amountMinor >= month.principalMinor;

/// The types the owner can choose for an amount (D-06). Any other type would
/// leave a bond open that is paid back. A bond ends only once, and when no
/// principal is left no type brings any.
List<PaymentType> offeredTypes(int? amountMinor, PaymentMonth month) =>
    _endsBond(amountMinor, month)
    ? const [PaymentType.maturity]
    : [
        for (final type in PaymentType.values)
          if (!(type.isFinal && month.isEndedElsewhere) &&
              !(type.isPartOfPrincipal && month.principalMinor == 0))
            type,
      ];

/// The type that fits an amount, TDS first; [matched] is false when none does.
typedef TypeMatch = ({PaymentType type, bool tds, bool matched});

TypeMatch matchType(int amountMinor, PaymentMonth month) {
  final plan = month.planned;
  final gross = plan?.grossMinor ?? 0;
  final net = plan?.netMinor ?? 0;
  final principal = month.principalMinor;
  final isLast = month.isLast && !month.isEndedElsewhere;
  final withPrincipal = isLast
      ? PaymentType.maturity
      : PaymentType.interestAndPrincipal;
  TypeMatch fits(PaymentType type, {required bool tds}) =>
      (type: type, tds: tds, matched: true);
  // The full principal comes first: the interest can be larger than it.
  final ends = _endsBond(amountMinor, month);
  if (!ends) {
    if (near(amountMinor, net)) return fits(PaymentType.netInterest, tds: true);
    if (near(amountMinor, gross)) {
      return fits(PaymentType.grossInterest, tds: false);
    }
    if (near(amountMinor, principal)) {
      return fits(PaymentType.principal, tds: false);
    }
  }
  if (near(amountMinor, principal + net)) return fits(withPrincipal, tds: true);
  if (near(amountMinor, principal + gross)) {
    return fits(withPrincipal, tds: false);
  }
  if (ends) return fits(PaymentType.maturity, tds: true);
  return (
    type: isLast ? PaymentType.maturity : PaymentType.netInterest,
    tds: true,
    matched: false,
  );
}

enum SplitProblem {
  /// Less than the interest, or than the principal at the end.
  tooLow,

  /// More principal than the bond has.
  tooHigh,

  /// Interest + Principal, but only the interest is there.
  noPrincipal,
}

/// The parts of a payment, in paise. [moreMinor] is how much more it is than
/// planned, before TDS; below 0 it is less.
typedef PaymentSplit = ({
  int interestMinor,
  int tdsMinor,
  int principalMinor,
  int totalMinor,
  int moreMinor,
  SplitProblem? problem,
});

/// What the owner sees while typing; the engine works it out again.
PaymentSplit splitPayment(
  int amountMinor,
  PaymentMonth month, {
  required PaymentType type,
  required bool tds,
}) {
  final plan = month.planned;
  final plannedGross = plan?.grossMinor ?? 0;
  final plannedNet = plan?.netMinor ?? 0;
  final plannedPrincipal = plan?.principalMinor ?? 0;
  final full = month.principalMinor;
  final (interest, principal) = switch (type) {
    PaymentType.principal => (0, amountMinor),
    PaymentType.maturity => (amountMinor - full, full),
    PaymentType.interestAndPrincipal when tds => (
      plannedNet,
      amountMinor - plannedNet,
    ),
    PaymentType.interestAndPrincipal => (
      plannedGross,
      amountMinor - plannedGross,
    ),
    _ => (amountMinor, 0),
  };
  final taken = !tds || type == PaymentType.grossInterest || interest <= 0
      ? 0
      : interest == plannedNet
      ? plannedGross - plannedNet
      : _tdsBefore(interest);
  return (
    interestMinor: interest,
    tdsMinor: taken,
    principalMinor: principal,
    totalMinor: amountMinor + taken,
    moreMinor:
        interest +
        taken -
        plannedGross +
        (plannedPrincipal > 0 ? principal - plannedPrincipal : 0),
    problem: interest < 0 || principal < 0
        ? SplitProblem.tooLow
        : principal > full
        ? SplitProblem.tooHigh
        : type == PaymentType.interestAndPrincipal && principal == 0
        ? SplitProblem.noPrincipal
        : null,
  );
}

/// The interest is what was planned, or so close that nobody has to look.
bool reconciled(PaymentSplit split, PaymentMonth month) {
  final gross = month.planned?.grossMinor ?? 0;
  return near(gross + split.moreMinor, gross);
}
