import 'package:app/features/watchlist/domain/usecases/money_slip.dart';
import 'package:app/features/watchlist/domain/usecases/quantity_slip.dart';

/// Paise for one unit, to the nearest paisa; null while a value is missing or wrong.
int? valuePerUnit(String amount, String quantity) {
  final paise = typedPaise(amount);
  final units = typedUnits(quantity);
  if (paise == null || units == null) return null;
  return (2 * paise + units) ~/ (2 * units);
}
