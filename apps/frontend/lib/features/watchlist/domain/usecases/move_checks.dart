import 'package:app/core/utils/commas.dart';
import 'package:app/features/watchlist/domain/usecases/typed_number.dart';

enum DaySlip { inFuture, tooEarly, afterEnd }

/// The first day that the engine takes.
final firstPurchaseDay = DateTime.utc(1990);

/// A purchase is made from [firstPurchaseDay] up to [today] and before the
/// [end] of the bond, also of one that ended already.
DaySlip? purchaseDaySlip(
  DateTime day, {
  required DateTime today,
  required DateTime? end,
}) => day.isAfter(today)
    ? DaySlip.inFuture
    : day.isBefore(firstPurchaseDay)
    ? DaySlip.tooEarly
    : end != null && !day.isBefore(end)
    ? DaySlip.afterEnd
    : null;

final _whole = RegExp(r'^\d{1,9}$');

/// 1 to 31; null for an empty box and for a wrong day.
int? typedCreditDay(String typed) {
  final text = typed.trim();
  final day = _whole.hasMatch(text) ? int.parse(text) : 0;
  return day >= 1 && day <= 31 ? day : null;
}

bool creditDayWrong(String typed) =>
    typed.trim().isNotEmpty && typedCreditDay(typed) == null;

/// The amount is more than one company may get; false for no number.
bool aboveMaximum(String typed, int maximumMinor) {
  final number = TypedNumber.parse(withoutCommas(typed));
  if (number == null || number.minus) return false;
  final TypedNumber(:whole, :decimals) = number;
  final paise = decimals.padRight(2, '0');
  final minor = BigInt.parse('0$whole${paise.substring(0, 2)}');
  final most = BigInt.from(maximumMinor);
  return minor > most ||
      minor == most && paise.substring(2).contains(RegExp('[1-9]'));
}
