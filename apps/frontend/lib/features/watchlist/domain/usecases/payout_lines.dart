import 'package:app/core/utils/formats.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/usecases/money_slip.dart';

/// At most ₹ 1 apart, or 1% of the planned amount up to ₹ 5.
bool _near(int amount, int planned) {
  final off = (amount - planned).abs();
  return planned > 0 && (off <= 100 || (off <= 500 && off * 100 <= planned));
}

/// What a received amount is made of, as the engine works it out (FEAT-098);
/// null when it cannot be. [principal] is the full principal of the bond.
PayoutFit? fitOf(int amount, OldPayout plan, int principal) {
  final gross = plan.grossMinor;
  final net = plan.netMinor - plan.principalMinor;
  if (plan.principalMinor > 0) {
    // The last payout: all of the principal comes back with it (D-06).
    if (amount >= principal) {
      return (
        kind: PayoutKind.maturity,
        tds:
            _near(amount, principal + net) || !_near(amount, principal + gross),
      );
    }
    if (_near(amount, net)) return (kind: PayoutKind.netInterest, tds: true);
    return _near(amount, gross)
        ? (kind: PayoutKind.grossInterest, tds: false)
        : null;
  }
  if (_near(amount, net)) return (kind: PayoutKind.netInterest, tds: true);
  if (_near(amount, gross)) return (kind: PayoutKind.grossInterest, tds: false);
  if (principal > 0) {
    if (_near(amount, principal)) {
      return amount > principal
          ? null
          : (kind: PayoutKind.principal, tds: false);
    }
    for (final (interest, tds) in [(net, true), (gross, false)]) {
      if (_near(amount, principal + interest)) {
        return amount - interest > principal
            ? null
            : (kind: PayoutKind.interestAndPrincipal, tds: tds);
      }
    }
  }
  return (kind: PayoutKind.netInterest, tds: true);
}

/// What stands under the day of a line.
sealed class LineSays {
  const LineSays();
}

class SaysExpected extends LineSays {
  const SaysExpected();
}

class SaysDifferent extends LineSays {
  const SaysDifferent(this.moreMinor);

  /// Below 0 for less than expected.
  final int moreMinor;
}

class SaysDue extends LineSays {
  const SaysDue();
}

class SaysSellers extends LineSays {
  const SaysSellers();
}

/// Ticked, but something is wrong with the amount.
sealed class SaysNotReady extends LineSays {
  const SaysNotReady();
}

class SaysEmpty extends SaysNotReady {
  const SaysEmpty();
}

class SaysWrong extends SaysNotReady {
  const SaysWrong(this.slip);

  final MoneySlip slip;
}

class SaysCheck extends SaysNotReady {
  const SaysCheck();
}

/// One old payout and what the owner did with it.
class PayoutLine {
  const PayoutLine(
    this.plan, {
    required this.typed,
    this.isOn = true,
    this.isSellers = false,
    this.isRefused = false,
  });

  PayoutLine.expected(this.plan)
    : typed = typedRupees(plan.netMinor),
      isOn = true,
      isSellers = false,
      isRefused = false;

  final OldPayout plan;
  final String typed;

  /// The owner got it.
  final bool isOn;

  /// The seller of the bond got it.
  final bool isSellers;

  /// The engine did not take the line.
  final bool isRefused;

  /// Bought just before a payout; but the principal is never the seller's
  /// (FE-D-58).
  bool get canBeSellers => plan.number == 1 && plan.principalMinor == 0;

  int? get amountMinor => isOn ? typedPaise(typed) : null;

  PayoutLine having({required String typed}) =>
      PayoutLine(plan, typed: typed, isOn: isOn, isSellers: isSellers);

  PayoutLine ticked({bool? on}) =>
      PayoutLine(plan, typed: typed, isOn: on ?? !isOn);

  /// Not for me, and back.
  PayoutLine sellers() =>
      PayoutLine(plan, typed: typed, isOn: isSellers, isSellers: !isSellers);

  PayoutLine refused() => PayoutLine(
    plan,
    typed: typed,
    isOn: isOn,
    isSellers: isSellers,
    isRefused: true,
  );

  LineSays saysOf(int principal) {
    if (isSellers) return const SaysSellers();
    if (!isOn) return const SaysDue();
    if (typed.trim().isEmpty) return const SaysEmpty();
    if (moneySlip(typed) case final slip?) return SaysWrong(slip);
    final amount = typedPaise(typed)!;
    if (isRefused || fitOf(amount, plan, principal) == null) {
      return const SaysCheck();
    }
    return amount == plan.netMinor
        ? const SaysExpected()
        : SaysDifferent(amount - plan.netMinor);
  }
}

int receivedMinor(List<PayoutLine> lines) =>
    lines.fold(0, (sum, line) => sum + (line.amountMinor ?? 0));

/// The list after a new reading: a month that is still in it keeps its tick
/// and its amount.
List<PayoutLine> keptLines(List<PayoutLine> old, List<OldPayout> payouts) {
  final before = {for (final line in old) line.plan.month: line};
  return [
    for (final plan in payouts)
      switch (before[plan.month]) {
        final line? => PayoutLine(
          plan,
          typed: line.typed,
          isOn: line.isOn,
          isSellers: line.isSellers,
          isRefused: line.isRefused,
        ),
        null => PayoutLine.expected(plan),
      },
  ];
}
