const isinLength = 12;

final _form = RegExp(r'^IN(E[0-9]|[A-DFGKNSY0-9][A-Z0-9])[A-Z0-9]{7}[0-9]$');
final _sign = RegExp('[A-Z0-9]');
final _issuerType = RegExp('[A-GKNSY0-9]');
final _digit = RegExp('[0-9]');
final _gap = RegExp(r'[\s\-\u2010-\u2015\u2212]');
final _start = RegExp('IN');
final _small = RegExp('[a-z]');

enum IsinRule { country, issuerType, company, sign, lastDigit, length }

typedef IsinSlip = ({IsinRule rule, int place, int from, int to});

String _capitals(String text) =>
    text.replaceAllMapped(_small, (letter) => letter[0]!.toUpperCase());

String cleanIsin(String typed) => _capitals(typed.replaceAll(_gap, ''));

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
  var company = false;
  for (final rune in typed.runes) {
    final sign = String.fromCharCode(rune);
    final to = from + sign.length;
    if (!_gap.hasMatch(sign)) {
      place++;
      final capital = _capitals(sign);
      if (place == 3) company = capital == 'E';
      final rule = _broken(place, capital, company: company);
      if (rule != null) return (rule: rule, place: place, from: from, to: to);
    }
    from = to;
  }
  return null;
}

String? isinInText(String cleaned) {
  if (cleaned.length <= isinLength) return null;
  final found = {
    for (final start in _start.allMatches(cleaned))
      if (start.start + isinLength <= cleaned.length)
        cleaned.substring(start.start, start.start + isinLength),
  }.where(isValidIsin);
  return found.length == 1 ? found.single : null;
}

IsinSlip? slipToShow(String typed) {
  final slip = firstSlip(typed);
  if (slip == null || slip.rule == IsinRule.length) return slip;
  return isinInText(cleanIsin(typed)) == null ? slip : null;
}

IsinRule? _broken(int place, String sign, {required bool company}) =>
    switch (place) {
      1 => sign == 'I' ? null : IsinRule.country,
      2 => sign == 'N' ? null : IsinRule.country,
      3 => _issuerType.hasMatch(sign) ? null : IsinRule.issuerType,
      4 when company => _digit.hasMatch(sign) ? null : IsinRule.company,
      isinLength => _digit.hasMatch(sign) ? null : IsinRule.lastDigit,
      > isinLength => IsinRule.length,
      _ => _sign.hasMatch(sign) ? null : IsinRule.sign,
    };
