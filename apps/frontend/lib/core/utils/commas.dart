final _right = RegExp(
  r'^-?(?:[1-9]\d?(?:,\d{2})*,\d{3}|[1-9]\d{0,2}(?:,\d{3})+)(?![\d,])',
);
final _pairs = RegExp(r'(?=(?:\d{2})+$)');

/// 2,00,000 and 200,000 become 200000; a comma in a wrong place stays.
String withoutCommas(String typed) => typed.trim().replaceFirstMapped(
  _right,
  (number) => number[0]!.replaceAll(',', ''),
);

/// 200000 becomes 2,00,000.
String indianGroups(String digits) {
  if (digits.length <= 3 || digits.startsWith('0')) return digits;
  final cut = digits.length - 3;
  final front = digits
      .substring(0, cut)
      .splitMapJoin(_pairs, onMatch: (at) => at.start == 0 ? '' : ',');
  return '$front,${digits.substring(cut)}';
}
