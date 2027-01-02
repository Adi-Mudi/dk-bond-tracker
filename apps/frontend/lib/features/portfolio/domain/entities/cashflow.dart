enum CellKind { none, scheduled, due, paid, matured, notForMe }

/// One bond in one month.
typedef CashflowCell = ({
  DateTime month,
  CellKind kind,
  DateTime? day,
  int amountMinor,
  int tdsMinor,
});

/// The months of one bond, in the order of [CashflowYear.months].
class CashflowRow {
  const CashflowRow({
    required this.bondId,
    required this.purchasedOn,
    required this.cells,
    this.lastMonth,
  });

  final String bondId;
  final DateTime purchasedOn;

  /// The month of the last payout; null for a bond without an end date.
  final DateTime? lastMonth;
  final List<CashflowCell> cells;

  bool boughtIn(DateTime month) =>
      purchasedOn.year == month.year && purchasedOn.month == month.month;

  /// The owner did not have the bond in this month.
  bool notOwned(CashflowCell cell) =>
      cell.kind == CellKind.none &&
      !boughtIn(cell.month) &&
      (cell.month.isBefore(purchasedOn) ||
          (lastMonth != null && cell.month.isAfter(lastMonth!)));
}

/// Payout Details of one year. This year begins with this month and the next
/// three; then come the earlier ones.
class CashflowYear {
  const CashflowYear({
    required this.year,
    required this.years,
    required this.months,
    required this.rows,
  });

  final int year;

  /// All years the owner can choose.
  final List<int> years;
  final List<DateTime> months;
  final List<CashflowRow> rows;
}
