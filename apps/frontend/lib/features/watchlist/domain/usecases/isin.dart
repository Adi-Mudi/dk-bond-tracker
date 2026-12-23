final _form = RegExp(r'^[A-Z]{2}[A-Z0-9]{9}[0-9]$');

String cleanIsin(String typed) =>
    typed.replaceAll(RegExp(r'\s'), '').toUpperCase();

bool hasIsinForm(String isin) => _form.hasMatch(isin);

bool isValidIsin(String isin) {
  if (!hasIsinForm(isin)) return false;
  final digits = [
    for (final sign in isin.split(''))
      ...'${int.parse(sign, radix: 36)}'.split('').map(int.parse),
  ];
  var sum = 0;
  for (final (place, digit) in digits.reversed.indexed) {
    final value = place.isOdd ? digit * 2 : digit;
    sum += value > 9 ? value - 9 : value;
  }
  return sum % 10 == 0;
}
