import 'package:app/features/portfolio/domain/entities/cashflow.dart';

/// The top row of Payout Details for one month. What is due stands apart: it
/// did not come yet.
typedef MonthTotal = ({int inflowMinor, int tdsMinor, int dueMinor});

/// Adds up the rows that are shown, so the totals follow search and filter.
MonthTotal totalOf(Iterable<CashflowRow> rows, int column) {
  var inflow = 0;
  var tds = 0;
  var due = 0;
  for (final row in rows) {
    final cell = row.cells[column];
    if (cell.kind == CellKind.due) {
      due += cell.amountMinor;
    } else {
      inflow += cell.amountMinor;
      tds += cell.tdsMinor;
    }
  }
  return (inflowMinor: inflow, tdsMinor: tds, dueMinor: due);
}
