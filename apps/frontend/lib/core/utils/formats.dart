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
