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
