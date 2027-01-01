enum AmountProblem { notNumber, notAboveZero, tooManyDecimals, tooLarge }

/// ₹ 1,00,00,00,000, the highest amount of one payment (FEAT-098).
const _highest = 100000000000;

final _signs = RegExp(r'[,\s₹]');
final _number = RegExp(r'^-?\d*\.?\d*$');
final _digit = RegExp(r'\d');

/// The paise of a typed amount, or what is wrong with it; both null for an
/// empty field.
({int? minor, AmountProblem? problem}) readAmount(String typed) {
  final text = typed.replaceAll(_signs, '');
  if (text.isEmpty) return (minor: null, problem: null);
  ({int? minor, AmountProblem? problem}) wrong(AmountProblem problem) =>
      (minor: null, problem: problem);
  if (!_number.hasMatch(text) || !_digit.hasMatch(text)) {
    return wrong(AmountProblem.notNumber);
  }
  final [whole, ...rest] = text.split('.');
  final paise = rest.firstOrNull ?? '';
  if (whole.startsWith('-') || !text.contains(RegExp('[1-9]'))) {
    return wrong(AmountProblem.notAboveZero);
  }
  if (paise.length > 2) return wrong(AmountProblem.tooManyDecimals);
  final digits = whole.replaceFirst(RegExp('^0+'), '');
  if (digits.length > 12) return wrong(AmountProblem.tooLarge);
  final minor = int.parse('0$digits${paise.padRight(2, '0')}');
  return minor > _highest
      ? wrong(AmountProblem.tooLarge)
      : (minor: minor, problem: null);
}

enum DayProblem { inFuture, beforePurchase }

/// What is wrong with the day of a payment or of an early exit.
DayProblem? checkDay(
  DateTime day, {
  required DateTime purchasedOn,
  required DateTime today,
}) => day.isAfter(today)
    ? DayProblem.inFuture
    : day.isBefore(purchasedOn)
    ? DayProblem.beforePurchase
    : null;
