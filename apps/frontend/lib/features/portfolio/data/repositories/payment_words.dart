import 'dart:math' as math;

import 'package:app/core/network/api_client.dart' show Sent;
import 'package:app/core/network/generated/engine_api.dart' as engine;
import 'package:app/core/utils/engine_days.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_words.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';

/// The words of the engine about a payment turned into those of the app, and
/// back.

engine.Money money(int minor) =>
    engine.Money(amountMinor: minor, currency: 'INR');

/// Null for a saved payment in a month without a planned payout.
PlannedPayout? _planned(engine.BondDetailPayoutsItem? line) => switch (line) {
  engine.BondDetailPayoutsItem(
    :final cycleNumber?,
    :final scheduledGross?,
    :final scheduledPrincipal?,
    :final expectedNet?,
    :final date,
  ) =>
    PlannedPayout(
      number: cycleNumber,
      day: dayFrom(date),
      grossMinor: paiseOf(scheduledGross),
      principalMinor: paiseOf(scheduledPrincipal),
      tdsMinor:
          paiseOf(scheduledGross) +
          paiseOf(scheduledPrincipal) -
          paiseOf(expectedNet),
    ),
  _ => null,
};

/// The engine has no question for one month: its page comes from the bond and
/// the saved payments.
PaymentMonth paymentMonth(
  engine.BondDetail detail,
  List<engine.Payment> payments,
  DateTime month,
) {
  final bond = detail.bond;
  final name = monthText(month);
  final line = detail.payouts.where((one) => one.month == name).firstOrNull;
  final open = detail.payouts.where(
    (one) =>
        one.state == engine.PayoutState.due ||
        one.state == engine.PayoutState.scheduled,
  );
  final due = open.where((one) => one.state == engine.PayoutState.due);
  final saved = payments.where((one) => one.month == name).firstOrNull;
  return PaymentMonth(
    bondId: bond.id,
    company: bond.company,
    isin: bond.isin,
    month: month,
    purchasedOn: boughtOn(bond),
    principalMinor: _left(detail, payments, line),
    cycle: cycleOf(bond.payoutCycle),
    endsOn: bond.noEndDate ? null : dayOrNull(bond.maturityDate),
    planned: _planned(line),
    saved: saved == null ? null : _saved(saved, bond),
    isDue: due.any((one) => one.month == name),
    isFinished: bond.status == engine.BondStatus.matured,
    savedMonths: {for (final one in payments) monthFrom(one.month)},
    openDays: [for (final one in open) dayFrom(one.date)],
    // YYYY-MM sorts as the calendar does.
    next: _planned(
      open.where((one) => one.month.compareTo(name) > 0).firstOrNull,
    ),
    firstDue: switch (due.firstOrNull) {
      final first? => monthFrom(first.month),
      null => null,
    },
  );
}

const _types = {
  PaymentType.netInterest: engine.PayoutType.interestAfterTds,
  PaymentType.grossInterest: engine.PayoutType.grossInterest,
  PaymentType.interestAndPrincipal: engine.PayoutType.interestPlusPrincipal,
  PaymentType.principal: engine.PayoutType.principalOnly,
  PaymentType.maturity: engine.PayoutType.maturityRedemption,
  PaymentType.earlyExit: engine.PayoutType.earlyExit,
};
const _remarks = {
  Remark.onTime: engine.RemarksChip.onTime,
  Remark.lateBankHoliday: engine.RemarksChip.lateBankHoliday,
  Remark.lateOther: engine.RemarksChip.lateOther,
  Remark.tdsAdjusted: engine.RemarksChip.tdsAdjusted,
  Remark.other: engine.RemarksChip.other,
};
const _reasons = {
  ExitReason.marketSale: engine.ExitReasonChip.secondaryMarketSale,
  ExitReason.issuerCall: engine.ExitReasonChip.issuerCallOption,
  ExitReason.putExercised: engine.ExitReasonChip.putExercised,
  ExitReason.other: engine.ExitReasonChip.other,
};

K? _back<K, V>(Map<K, V> words, V? word) =>
    words.entries.where((one) => one.value == word).firstOrNull?.key;

/// A maturity of the old app: it was saved without its principal and without a
/// day, and brought all that was left (D-07). The one place of this rule in the
/// app; in the engine it is hides_principal.
bool _hidesPrincipal(engine.Payment row) =>
    row.paymentType == engine.PayoutType.maturityRedemption &&
    paiseOf(row.principal) == 0 &&
    row.creditDate == null;

/// What the bond still has of its principal. The last payout after an early
/// exit brings none: the sale brought it.
int _left(
  engine.BondDetail detail,
  List<engine.Payment> payments,
  engine.BondDetailPayoutsItem? line,
) {
  final isSold = payments.any(
    (one) => one.paymentType == engine.PayoutType.earlyExit,
  );
  final isLast =
      line?.cycleNumber != null &&
      isMonthOf(dayOrNull(detail.bond.maturityDate), monthFrom(line!.month));
  if (isSold && isLast || payments.any(_hidesPrincipal)) return 0;
  final came = payments.fold(0, (sum, one) => sum + paiseOf(one.principal));
  return math.max(0, principalOf(detail.bond) - came);
}

/// What is left of the amount without the principal, as on the page; the
/// interest of the engine is before TDS. For a maturity of the old app the
/// invested amount stands for the principal (D-07).
int _afterTds(engine.Payment row, engine.Bond bond) => math.max(
  0,
  paiseOf(row.amount) -
      paiseOf(_hidesPrincipal(row) ? bond.amount : row.principal),
);

SavedPayment _saved(engine.Payment row, engine.Bond bond) {
  if (row.notForMe) return const NotForMe();
  if (row.paymentType == engine.PayoutType.earlyExit) {
    return EarlyExit(
      on: dayOrNull(row.exitDate) ?? monthFrom(row.month),
      proceedsMinor: paiseOf(row.liquidationProceeds ?? row.amount),
      reason: _back(_reasons, row.exitReasonChip) ?? ExitReason.other,
      remark: row.exitRemark ?? '',
    );
  }
  return ReceivedPayment(
    type: _back(_types, row.paymentType) ?? PaymentType.netInterest,
    amountMinor: paiseOf(row.amount),
    interestMinor: _afterTds(row, bond),
    tdsMinor: paiseOf(row.tds),
    principalMinor: paiseOf(row.principal),
    creditedOn: dayOrNull(row.creditDate) ?? monthFrom(row.month),
    remark: _back(_remarks, row.remarksChip) ?? Remark.other,
    note: textOrNull(row.note),
  );
}

/// One of the three bodies the contract knows; the parts are worked out by the
/// engine.
engine.CreatePaymentRequest paymentBody(DateTime month, PaymentEntry entry) =>
    switch (entry) {
      NotForMeEntry() => engine.CreatePaymentRequest(
        month: monthText(month),
        notForMe: true,
      ),
      ExitEntry(:final exit) => engine.CreatePaymentRequest(
        month: monthText(month),
        paymentType: const Sent(engine.PayoutType.earlyExit),
        exitDate: Sent(dayText(exit.on)),
        liquidationProceeds: Sent(money(exit.proceedsMinor)),
        exitReasonChip: Sent(_reasons[exit.reason]),
        exitRemark: Sent(exit.remark),
      ),
      ReceivedEntry(:final note) => engine.CreatePaymentRequest(
        month: monthText(month),
        amount: money(entry.amountMinor),
        paymentType: Sent(_types[entry.type]),
        tdsApplied: entry.tdsApplied,
        creditDate: Sent(dayText(entry.creditedOn)),
        remarksChip: _remarks[entry.remark],
        note: note == null ? null : Sent(note),
      ),
    };
