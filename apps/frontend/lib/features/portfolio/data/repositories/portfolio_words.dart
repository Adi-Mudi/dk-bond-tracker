import 'package:app/core/network/generated/engine_api.dart' as engine;
import 'package:app/core/utils/engine_days.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/cashflow.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';

/// The words of the engine turned into those of the Portfolio, and back.

String? textOrNull(String? text) => (text ?? '').trim().isEmpty ? null : text;

int paiseOf(engine.Money? money) => money?.amountMinor ?? 0;

/// The names are the same in every language.
String agencyName(engine.RatingAgency agency, String? name) => switch (agency) {
  engine.RatingAgency.crisil => 'CRISIL',
  engine.RatingAgency.icra => 'ICRA',
  engine.RatingAgency.care => 'CARE',
  engine.RatingAgency.acuite => 'Acuite',
  engine.RatingAgency.indiaRatings => 'India Ratings',
  _ => switch (textOrNull(name)?.trim()) {
    null => 'Another agency',
    final name => [
      for (final word in name.split(RegExp(r'\s+')))
        '${word[0].toUpperCase()}${word.substring(1)}',
    ].join(' '),
  },
};

/// No default: a new word of the contract does not pass the compiler.
PayoutCycle? cycleOf(engine.PayoutCycle? cycle) => switch (cycle) {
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
  investedMinor: paiseOf(bond.amount),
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
  rating: textOrNull(bond.rating),
  ratingLowered: bond.ratingLowered?.value ?? false,
  secured: bond.secured,
  issuerType: _issuer(bond.issuerType),
  cycle: cycleOf(bond.payoutCycle),
  broker: textOrNull(bond.broker),
  brokerRef: textOrNull(bond.brokerRef),
  goalName: bond.goalName?.value,
);

/// What the whole holding gives back at the end.
int principalOf(engine.Bond bond) => (bond.qty ?? 0) * paiseOf(bond.faceValue);

DateTime boughtOn(engine.Bond bond) => dayFrom(bond.purchaseDate!);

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
    receivedMinor: paiseOf(returnsOverview.received),
    percentReturned: returnsOverview.percentReturned,
    leftMinor: paiseOf(returnsOverview.remaining),
    xirrPercent: returnsOverview.xirrPercent,
    principalMinor: principalOf(bond),
    quantity: bond.qty ?? 0,
    purchasedOn: boughtOn(bond),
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
        savedMinor: paiseOf(goal.savedAmount),
        state: _goalState(goal),
      ),
      null => null,
    },
    fall: switch (detail.ratingSincePurchase) {
      final fall? => (
        agency: agencyName(fall.agency, fall.agencyName),
        from: textOrNull(fall.from),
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
        grossMinor: paiseOf(each.interest),
        tdsMinor: paiseOf(each.tds),
        netMinor: paiseOf(each.net),
      ),
      null => null,
    },
    nextPayouts: detail.next12Months?.payouts ?? 0,
    nextInterestMinor: paiseOf(detail.next12Months?.netInterest),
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
          amountMinor: paiseOf(one.amount),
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
        amountMinor: paiseOf(told[month]?.amount),
        tdsMinor: paiseOf(told[month]?.tds),
      ),
  ];
}
