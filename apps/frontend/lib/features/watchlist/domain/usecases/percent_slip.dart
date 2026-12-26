enum PercentSlip { notNumber, outOfRange, tooManyDecimals }

final _number = RegExp(r'^-?(\d*)\.?(\d*)$');
final _digit = RegExp(r'\d');

PercentSlip? percentSlip(String typed) {
  final text = typed.trim();
  if (text.isEmpty) return null;
  final parts = _number.firstMatch(text);
  if (parts == null || !_digit.hasMatch(text)) return PercentSlip.notNumber;
  final decimals = parts[2]!;
  final value = double.parse('0${parts[1]}.${decimals}0');
  if (text.startsWith('-') || value > 100) return PercentSlip.outOfRange;
  return decimals.length > 2 ? PercentSlip.tooManyDecimals : null;
}
