const isinLength = 12;

final _form = RegExp(r'^IN[A-G0-9][A-Z0-9]{8}[0-9]$');
final _sign = RegExp('[A-Z0-9]');
final _issuerType = RegExp('[A-G0-9]');
final _digit = RegExp('[0-9]');
final _space = RegExp(r'\s');
final _small = RegExp('[a-z]');

enum IsinRule { country, issuerType, sign, lastDigit, length }

typedef IsinSlip = ({IsinRule rule, int place, int from, int to});

String _capitals(String text) =>
    text.replaceAllMapped(_small, (letter) => letter[0]!.toUpperCase());

String cleanIsin(String typed) => _capitals(typed.replaceAll(_space, ''));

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

IsinSlip? firstSlip(String typed) {
  var place = 0;
  var from = 0;
  for (final rune in typed.runes) {
    final sign = String.fromCharCode(rune);
    final to = from + sign.length;
    if (!_space.hasMatch(sign)) {
      place++;
      final rule = _broken(place, _capitals(sign));
      if (rule != null) return (rule: rule, place: place, from: from, to: to);
    }
    from = to;
  }
  return null;
}

IsinRule? _broken(int place, String sign) => switch (place) {
  1 => sign == 'I' ? null : IsinRule.country,
  2 => sign == 'N' ? null : IsinRule.country,
  3 => _issuerType.hasMatch(sign) ? null : IsinRule.issuerType,
  isinLength => _digit.hasMatch(sign) ? null : IsinRule.lastDigit,
  > isinLength => IsinRule.length,
  _ => _sign.hasMatch(sign) ? null : IsinRule.sign,
};
