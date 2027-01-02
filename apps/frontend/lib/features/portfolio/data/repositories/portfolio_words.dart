import 'dart:math' as math;

import 'package:app/core/network/api_client.dart' show Sent;
import 'package:app/core/network/generated/engine_api.dart' as engine;
import 'package:app/core/utils/engine_days.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/cashflow.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';

/// The words of the engine turned into those of the Portfolio, and back.

String? _words(String? text) => (text ?? '').trim().isEmpty ? null : text;

int _paise(engine.Money? money) => money?.amountMinor ?? 0;

engine.Money money(int minor) =>
    engine.Money(amountMinor: minor, currency: 'INR');

/// The names are the same in every language.
String agencyName(engine.RatingAgency agency, String? name) => switch (agency) {
  engine.RatingAgency.crisil => 'CRISIL',
  engine.RatingAgency.icra => 'ICRA',
  engine.RatingAgency.care => 'CARE',
  engine.RatingAgency.acuite => 'Acuite',
  engine.RatingAgency.indiaRatings => 'India Ratings',
  _ => switch (_words(name)?.trim()) {
    null => 'Another agency',
    final name => [
      for (final word in name.split(RegExp(r'\s+')))
        '${word[0].toUpperCase()}${word.substring(1)}',
    ].join(' '),
  },
};

/// No default: a new word of the contract does not pass the compiler.
PayoutCycle? _cycle(engine.PayoutCycle? cycle) => switch (cycle) {
  engine.PayoutCycle.monthly => PayoutCycle.monthly,
  engine.PayoutCycle.quarterly => PayoutCycle.quarterly,
  engine.PayoutCycle.halfYearly => PayoutCycle.halfYearly,
  engine.PayoutCycle.annual => PayoutCycle.annual,
  engine.PayoutCycle.atMaturity => PayoutCycle.atMaturity,
  engine.PayoutCycle.unrecognized || null => null,
};

IssuerType? _issuer(engine.IssuerType? type) => switch (type) {
  engine.IssuerType.corporateBond => IssuerType.corporateBond,
  engine.IssuerType.ncd => IssuerType.ncd,
  engine.IssuerType.sdi => IssuerType.sdi,
  engine.IssuerType.government => IssuerType.government,
  engine.IssuerType.fd => IssuerType.fd,
  engine.IssuerType.nbfc => IssuerType.nbfc,
  engine.IssuerType.unrecognized || null => null,
};

HeldBond heldBond(engine.Bond bond) => HeldBond(
  id: bond.id,
  company: bond.company,
  isin: bond.isin,
  investedMinor: _paise(bond.amount),
  state: switch (bond.status) {
    engine.BondStatus.danger => BondState.danger,
    engine.BondStatus.maturing => BondState.maturing,
    engine.BondStatus.matured => BondState.matured,
    _ => BondState.onGoing,
  },
  reason: switch (bond.dangerReason?.value) {
    engine.DangerReason.missedPayout => DangerReason.missedPayout,
    engine.DangerReason.ratingLowered => DangerReason.ratingLowered,
    _ => null,
  },
  payoutLabel: switch (bond.payoutBlock?.label) {
    engine.BondPayoutBlockLabel.missed => PayoutLabel.missed,
    engine.BondPayoutBlockLabel.last => PayoutLabel.last,
    _ => PayoutLabel.next,
  },
  payoutDay: dayOrNull(bond.payoutBlock?.date),
  payoutsDue: bond.payoutsDue?.value ?? 0,
  agency: switch (bond.agency) {
    final agency? => agencyName(agency, bond.agencyName),
    null => null,
  },
  rating: _words(bond.rating),
  ratingLowered: bond.ratingLowered?.value ?? false,
  secured: bond.secured,
  issuerType: _issuer(bond.issuerType),
  cycle: _cycle(bond.payoutCycle),
  broker: _words(bond.broker),
  brokerRef: _words(bond.brokerRef),
  goalName: bond.goalName?.value,
);

/// What the whole holding gives back at the end.
int _principal(engine.Bond bond) => (bond.qty ?? 0) * _paise(bond.faceValue);

DateTime _bought(engine.Bond bond) => dayFrom(bond.purchaseDate!);

GoalState _goalState(engine.BondDetailGoal goal) => switch (goal) {
  engine.BondDetailGoal(status: engine.GoalStatus.archived) =>
    GoalState.archived,
  engine.BondDetailGoal(status: engine.GoalStatus.achieved) ||
  engine.BondDetailGoal(
    health: engine.GoalHealth.achieved,
  ) => GoalState.completed,
  engine.BondDetailGoal(health: engine.GoalHealth.behind) => GoalState.behind,
  engine.BondDetailGoal(health: engine.GoalHealth.dueSoon) => GoalState.dueSoon,
  _ => GoalState.onTrack,
};

PayoutState _payoutState(engine.PayoutState state) => switch (state) {
  engine.PayoutState.paid => PayoutState.paid,
  engine.PayoutState.notForMe => PayoutState.notForMe,
  engine.PayoutState.due => PayoutState.due,
  _ => PayoutState.scheduled,
};

BondPage bondPage(engine.BondDetail detail) {
  final engine.BondDetail(:bond, :returnsOverview, :payoutCounts) = detail;
  final total = payoutCounts.total;
  return BondPage(
    bond: heldBond(bond),
    receivedMinor: _paise(returnsOverview.received),
    percentReturned: returnsOverview.percentReturned,
    leftMinor: _paise(returnsOverview.remaining),
    xirrPercent: returnsOverview.xirrPercent,
    principalMinor: _principal(bond),
    quantity: bond.qty ?? 0,
    purchasedOn: _bought(bond),
    creditDay: bond.creditDay,
    listed: switch (bond.listingStatus) {
      engine.ListingStatus.listed => true,
      engine.ListingStatus.unlisted => false,
      _ => null,
    },
    endsOn: bond.noEndDate ? null : dayOrNull(bond.maturityDate),
    factsOf: indiaDayAt(detail.facts?.fetchedAt),
    goal: switch (detail.goal) {
      final goal? => (
        id: goal.id,
        name: goal.name,
        savedMinor: _paise(goal.savedAmount),
        state: _goalState(goal),
      ),
      null => null,
    },
    fall: switch (detail.ratingSincePurchase) {
      final fall? => (
        agency: agencyName(fall.agency, fall.agencyName),
        from: _words(fall.from),
        to: fall.to,
        on: dayOrNull(fall.changedOn),
      ),
      null => null,
    },
    otherRatings: [
      for (final one in detail.otherAgencies)
        (agency: agencyName(one.agency, one.agencyName), rating: one.rating),
    ],
    eachPayout: switch (detail.eachPayout) {
      final each? => (
        grossMinor: _paise(each.interest),
        tdsMinor: _paise(each.tds),
        netMinor: _paise(each.net),
      ),
      null => null,
    },
    nextPayouts: detail.next12Months?.payouts ?? 0,
    nextInterestMinor: _paise(detail.next12Months?.netInterest),
    counts: (
      received: payoutCounts.paid,
      planned: total,
      due: payoutCounts.due,
      dueSince: dayOrNull(payoutCounts.firstDueDate),
      pending: total == null ? null : payoutCounts.scheduled,
    ),
    payouts: [
      for (final one in detail.payouts)
        (
          month: monthFrom(one.month),
          day: dayFrom(one.date),
          state: _payoutState(one.state),
          amountMinor: _paise(one.amount),
        ),
    ],
  );
}

CashflowYear cashflowYear(engine.PortfolioCashflowMatrix matrix) {
  final months = [for (final month in matrix.months) monthFrom(month)];
  return CashflowYear(
    year: int.parse(matrix.cy),
    years: [for (final year in matrix.years) int.parse(year)],
    months: months,
    rows: [
      for (final row in matrix.rows)
        CashflowRow(
          bondId: row.bondId,
          purchasedOn: dayFrom(row.purchaseDate),
          lastMonth: switch (row.lastMonth) {
            final month? => monthFrom(month),
            null => null,
          },
          cells: _cells(row, matrix.months),
        ),
    ],
  );
}

/// One cell for each month, in the order of the months.
List<CashflowCell> _cells(
  engine.PortfolioCashflowMatrixRowsItem row,
  List<String> months,
) {
  final told = {for (final cell in row.cells) cell.month: cell};
  return [
    for (final month in months)
      (
        month: monthFrom(month),
        kind: switch (told[month]?.kind) {
          engine.PortfolioCashflowMatrixRowsItemCellsItemKind.due =>
            CellKind.due,
          engine.PortfolioCashflowMatrixRowsItemCellsItemKind.sched =>
            CellKind.scheduled,
          engine.PortfolioCashflowMatrixRowsItemCellsItemKind.paid =>
            CellKind.paid,
          engine.PortfolioCashflowMatrixRowsItemCellsItemKind.matured =>
            CellKind.matured,
          engine.PortfolioCashflowMatrixRowsItemCellsItemKind.notForMe =>
            CellKind.notForMe,
          _ => CellKind.none,
        },
        day: dayOrNull(told[month]?.date),
        amountMinor: _paise(told[month]?.amount),
        tdsMinor: _paise(told[month]?.tds),
      ),
  ];
}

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
      grossMinor: _paise(scheduledGross),
      principalMinor: _paise(scheduledPrincipal),
      tdsMinor:
          _paise(scheduledGross) +
          _paise(scheduledPrincipal) -
          _paise(expectedNet),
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
    purchasedOn: _bought(bond),
    principalMinor: _left(detail, payments, line),
    cycle: _cycle(bond.payoutCycle),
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
    _paise(row.principal) == 0 &&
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
  final came = payments.fold(0, (sum, one) => sum + _paise(one.principal));
  return math.max(0, _principal(detail.bond) - came);
}

/// What is left of the amount without the principal, as on the page; the
/// interest of the engine is before TDS. For a maturity of the old app the
/// invested amount stands for the principal (D-07).
int _afterTds(engine.Payment row, engine.Bond bond) => math.max(
  0,
  _paise(row.amount) -
      _paise(_hidesPrincipal(row) ? bond.amount : row.principal),
);

SavedPayment _saved(engine.Payment row, engine.Bond bond) {
  if (row.notForMe) return const NotForMe();
  if (row.paymentType == engine.PayoutType.earlyExit) {
    return EarlyExit(
      on: dayOrNull(row.exitDate) ?? monthFrom(row.month),
      proceedsMinor: _paise(row.liquidationProceeds ?? row.amount),
      reason: _back(_reasons, row.exitReasonChip) ?? ExitReason.other,
      remark: row.exitRemark ?? '',
    );
  }
  return ReceivedPayment(
    type: _back(_types, row.paymentType) ?? PaymentType.netInterest,
    amountMinor: _paise(row.amount),
    interestMinor: _afterTds(row, bond),
    tdsMinor: _paise(row.tds),
    principalMinor: _paise(row.principal),
    creditedOn: dayOrNull(row.creditDate) ?? monthFrom(row.month),
    remark: _back(_remarks, row.remarksChip) ?? Remark.other,
    note: _words(row.note),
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
