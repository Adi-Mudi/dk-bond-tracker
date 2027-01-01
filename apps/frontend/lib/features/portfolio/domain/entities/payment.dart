import 'package:app/features/portfolio/domain/entities/held_bond.dart';

enum PaymentType {
  netInterest,
  grossInterest,
  interestAndPrincipal,
  principal,
  maturity,
  earlyExit;

  /// After it the bond is finished.
  bool get isFinal => this == maturity || this == earlyExit;
}

enum Remark { onTime, lateBankHoliday, lateOther, tdsAdjusted, other }

enum ExitReason { marketSale, issuerCall, putExercised, other }

/// What the owner fills in, in the order of the form.
enum PayField {
  amount,
  type,
  creditedOn,
  remark,
  note,
  exitOn,
  proceeds,
  reason,
  exitRemark;

  static const days = {creditedOn, exitOn};
}

/// Why the engine does not take the value of a field.
enum Refusal {
  missing,
  notAboveZero,
  tooLarge,
  inFuture,
  beforePurchase,
  beforeSavedPayment,
  noPrincipal,
  belowInterest,
  belowPrincipal,
  abovePrincipal,
  onlyMaturity,

  /// A reason the app has no words for.
  other,
}

/// A payout as it was planned, in paise.
class PlannedPayout {
  const PlannedPayout({
    required this.number,
    required this.day,
    required this.grossMinor,
    required this.tdsMinor,
    this.principalMinor = 0,
  });

  /// 1 is the first payout after the purchase.
  final int number;
  final DateTime day;
  final int grossMinor;
  final int tdsMinor;

  /// Only the last payout has it.
  final int principalMinor;

  int get netMinor => grossMinor - tdsMinor;
  int get expectedMinor => netMinor + principalMinor;
}

/// What the owner saved for one month; it never changes.
sealed class SavedPayment {
  const SavedPayment();
}

class ReceivedPayment extends SavedPayment {
  const ReceivedPayment({
    required this.type,
    required this.amountMinor,
    required this.interestMinor,
    required this.tdsMinor,
    required this.principalMinor,
    required this.creditedOn,
    required this.remark,
    this.note,
  });

  final PaymentType type;
  final int amountMinor;

  /// Interest that came in, after TDS.
  final int interestMinor;
  final int tdsMinor;
  final int principalMinor;
  final DateTime creditedOn;
  final Remark remark;
  final String? note;
}

class EarlyExit extends SavedPayment {
  const EarlyExit({
    required this.on,
    required this.proceedsMinor,
    required this.reason,
    required this.remark,
  });

  final DateTime on;
  final int proceedsMinor;
  final ExitReason reason;
  final String remark;
}

/// The seller got the first payout.
class NotForMe extends SavedPayment {
  const NotForMe();
}

/// One month of one bond, as the sheet Edit Payment needs it.
class PaymentMonth {
  const PaymentMonth({
    required this.bondId,
    required this.company,
    required this.isin,
    required this.month,
    required this.purchasedOn,
    required this.principalMinor,
    this.cycle,
    this.endsOn,
    this.planned,
    this.saved,
    this.isDue = false,
    this.isFinished = false,
    this.next,
    this.firstDue,
  });

  final String bondId;
  final String company;
  final String isin;
  final DateTime month;
  final DateTime purchasedOn;

  /// What the whole holding gives back at the end.
  final int principalMinor;
  final PayoutCycle? cycle;
  final DateTime? endsOn;

  /// Null in a month without a payout.
  final PlannedPayout? planned;
  final SavedPayment? saved;

  /// The day is over and nothing is saved.
  final bool isDue;

  /// A maturity or an early exit is saved.
  final bool isFinished;

  /// The bond has its final payment, and it is not the one of this month: no
  /// other payment can end it again.
  bool get isEndedElsewhere =>
      isFinished &&
      switch (saved) {
        EarlyExit() || ReceivedPayment(type: PaymentType.maturity) => false,
        _ => true,
      };

  /// The next open payout after this month.
  final PlannedPayout? next;

  /// The oldest payout that is missing.
  final DateTime? firstDue;
}

/// What the owner sends. The engine works out interest, TDS and principal
/// itself and refuses what does not fit.
sealed class PaymentEntry {
  const PaymentEntry();
}

class ReceivedEntry extends PaymentEntry {
  const ReceivedEntry({
    required this.type,
    required this.amountMinor,
    required this.tdsApplied,
    required this.creditedOn,
    required this.remark,
    this.note,
  });

  final PaymentType type;
  final int amountMinor;
  final bool tdsApplied;
  final DateTime creditedOn;
  final Remark remark;
  final String? note;
}

class ExitEntry extends PaymentEntry {
  const ExitEntry(this.exit);

  final EarlyExit exit;
}

class NotForMeEntry extends PaymentEntry {
  const NotForMeEntry();
}
