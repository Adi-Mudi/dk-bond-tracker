import 'package:app/core/utils/state.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/usecases/payment_parts.dart';
import 'package:app/features/portfolio/domain/usecases/typed_amount.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_data.dart';

/// What the owner typed for one month. It stays while the app runs, also when
/// the sheet is closed.
class PaymentDraft {
  const PaymentDraft({
    required this.type,
    this.tds = true,
    this.isOwnChoice = false,
    this.isHere = false,
    this.amount = '',
    this.creditedOn,
    this.remark,
    this.note = '',
    this.exitOn,
    this.proceeds = '',
    this.exitReason,
    this.exitRemark = '',
    this.key,
  });

  factory PaymentDraft.of(PaymentMonth month) => PaymentDraft(
    type: month.isLast && !month.isEndedElsewhere
        ? PaymentType.maturity
        : PaymentType.netInterest,
    creditedOn: month.isDue ? month.planned?.day : null,
  );

  final PaymentType type;
  final bool tds;

  /// The owner chose the type; the amount does not change it any more.
  final bool isOwnChoice;

  /// The payment came before its day.
  final bool isHere;
  final String amount;
  final DateTime? creditedOn;
  final Remark? remark;
  final String note;
  final DateTime? exitOn;
  final String proceeds;
  final ExitReason? exitReason;
  final String exitRemark;

  /// The name of this form at the store; every change makes a new form.
  final String? key;

  bool get isExit => type == PaymentType.earlyExit;
  int? get amountMinor => readAmount(amount).minor;

  PaymentDraft copyWith({
    PaymentType? type,
    bool? tds,
    bool? isOwnChoice,
    bool? isHere,
    String? amount,
    DateTime? creditedOn,
    Remark? remark,
    String? note,
    DateTime? exitOn,
    String? proceeds,
    ExitReason? exitReason,
    String? exitRemark,
    String? key,
  }) => PaymentDraft(
    type: type ?? this.type,
    tds: tds ?? this.tds,
    isOwnChoice: isOwnChoice ?? this.isOwnChoice,
    isHere: isHere ?? this.isHere,
    amount: amount ?? this.amount,
    creditedOn: creditedOn ?? this.creditedOn,
    remark: remark ?? this.remark,
    note: note ?? this.note,
    exitOn: exitOn ?? this.exitOn,
    proceeds: proceeds ?? this.proceeds,
    exitReason: exitReason ?? this.exitReason,
    exitRemark: exitRemark ?? this.exitRemark,
    key: key,
  );

  /// A new amount finds its type, as long as the owner did not choose one that
  /// is still offered.
  PaymentDraft withAmount(String typed, PaymentMonth month) {
    final next = copyWith(amount: typed);
    final minor = next.amountMinor;
    if (minor == null) return next;
    if (isOwnChoice && offeredTypes(minor, month).contains(type)) return next;
    final match = matchType(minor, month);
    return next.copyWith(type: match.type, tds: match.tds, isOwnChoice: false);
  }

  /// A type that is not offered any more goes away, as a final one after the
  /// bond got its final payment.
  PaymentDraft fitting(PaymentMonth month) {
    if (offeredTypes(amountMinor, month).contains(type)) return this;
    return copyWith(
      type: PaymentType.netInterest,
      isOwnChoice: false,
    ).withAmount(amount, month);
  }

  /// What a refusal of [field] was about; another value takes it away.
  Object? valueOf(PayField field) => switch (field) {
    PayField.amount || PayField.type => (amount, type, tds),
    PayField.creditedOn => creditedOn,
    PayField.remark => remark,
    PayField.note => note,
    PayField.exitOn => exitOn,
    PayField.proceeds => proceeds,
    PayField.reason => exitReason,
    PayField.exitRemark => exitRemark,
  };

  PaymentDraft withType(PaymentType chosen) => copyWith(
    type: chosen,
    isOwnChoice: true,
    tds: switch (chosen) {
      PaymentType.grossInterest => false,
      PaymentType.netInterest => true,
      _ => tds,
    },
  );

  PaymentDraft withTds({required bool on}) => copyWith(
    tds: on,
    isOwnChoice: amountMinor != null,
    type: switch (type) {
      PaymentType.netInterest when !on => PaymentType.grossInterest,
      PaymentType.grossInterest when on => PaymentType.netInterest,
      _ => type,
    },
  );

  /// Null while something is missing.
  PaymentEntry? get entry {
    if (isExit) {
      final minor = readAmount(proceeds).minor;
      if ((minor, exitOn, exitReason) case (
        final minor?,
        final on?,
        final reason?,
      )) {
        return ExitEntry(
          EarlyExit(
            on: on,
            proceedsMinor: minor,
            reason: reason,
            remark: exitRemark.trim(),
          ),
        );
      }
      return null;
    }
    if ((amountMinor, creditedOn, remark) case (
      final minor?,
      final day?,
      final remark?,
    )) {
      final words = note.trim();
      return ReceivedEntry(
        type: type,
        amountMinor: minor,
        tdsApplied: tds,
        creditedOn: day,
        remark: remark,
        note: words.isEmpty ? null : words,
      );
    }
    return null;
  }
}

class PaymentDrafts extends Store<Map<MonthOfBond, PaymentDraft>> {
  @override
  Map<MonthOfBond, PaymentDraft> build() => const {};

  void keep(MonthOfBond place, PaymentDraft draft) =>
      state = {...state, place: draft};

  void drop(MonthOfBond place) => state = {...state}..remove(place);
}

final paymentDraftsProvider =
    StoreProvider<PaymentDrafts, Map<MonthOfBond, PaymentDraft>>(
      PaymentDrafts.new,
    );
