import 'package:intl/intl.dart';

final _rupees = NumberFormat('₹\u00a0#,##,##0', 'en_IN');

String rupees(int minor) {
  if (minor < 0) return '-${rupees(-minor)}';
  final paise = minor % 100;
  final whole = _rupees.format(minor ~/ 100);
  return paise == 0 ? whole : '$whole.${'$paise'.padLeft(2, '0')}';
}

String percent(double value) => NumberFormat('0.00##', 'en_IN').format(value);

String dayWords(DateTime day) => DateFormat('dd MMM yyyy', 'en_US').format(day);

/// Rupees as the owner types them: 2,00,000 or 2,00,000.50.
String typedRupees(int minor) => rupees(minor).substring(2);

final _count = NumberFormat('#,##,##0', 'en_IN');

/// A number with Indian commas: 8,200.
String counted(int value) => _count.format(value);

/// 29 Dec, for a day of the last weeks.
String shortDayWords(DateTime day) => DateFormat('d MMM', 'en_US').format(day);

/// 06:15, with 24 hours.
String clockWords(DateTime time) => DateFormat('HH:mm', 'en_US').format(time);

/// Apr 2026
String monthWords(DateTime day) => DateFormat('MMM yyyy', 'en_US').format(day);

/// "Apr 2026" as "April 2026"; null when it is no month.
String? fullMonth(String short) =>
    switch (DateFormat('MMM yyyy', 'en_US').tryParse(short)) {
      final day? => DateFormat('MMMM yyyy', 'en_US').format(day),
      null => null,
    };

/// Rounded down, so that the number never says more than the website did.
String coverPercent(double percent) => NumberFormat(
  '0.##',
  'en_IN',
).format((percent * 10000).round() ~/ 100 / 100);
