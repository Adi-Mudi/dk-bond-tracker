final _right = RegExp(
  r'^-?(?:[1-9]\d?(?:,\d{2})*,\d{3}|[1-9]\d{0,2}(?:,\d{3})+)(?![\d,])',
);
final _started = RegExp(
  r'^(?:[1-9]\d?(?:,\d{2})*,\d{0,2}|[1-9]\d{0,2}(?:,\d{3})*,\d{0,2})$',
);

/// 2,00,000 and 200,000 become 200000; a comma in a wrong place stays.
String withoutCommas(String typed) => typed.trim().replaceFirstMapped(
  _right,
  (number) => number[0]!.replaceAll(',', ''),
);

/// "2,00" can still become "2,00,000".
bool commasUnfinished(String typed) => _started.hasMatch(typed.trim());
