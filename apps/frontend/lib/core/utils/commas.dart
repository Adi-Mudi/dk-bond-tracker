final _right = RegExp(
  r'^-?0*(?:[1-9]\d?(?:,\d{2})*,\d{3}|[1-9]\d{0,2}(?:,\d{3})+)(?![\d,])',
);
final _zeros = RegExp('^0+');
final _pairs = RegExp(r'(?=(?:\d{2})+$)');

/// 2,00,000 and 200,000 become 200000; a comma in a wrong place stays.
String withoutCommas(String typed) => typed.trim().replaceFirstMapped(
  _right,
  (number) => number[0]!.replaceAll(',', ''),
);

/// 200000 becomes 2,00,000; zeros in front stay as they are.
String indianGroups(String digits) {
  final number = digits.replaceFirst(_zeros, '');
  if (number.length <= 3) return digits;
  final zeros = digits.substring(0, digits.length - number.length);
  final cut = number.length - 3;
  final front = number
      .substring(0, cut)
      .splitMapJoin(_pairs, onMatch: (at) => at.start == 0 ? '' : ',');
  return '$zeros$front,${number.substring(cut)}';
}
