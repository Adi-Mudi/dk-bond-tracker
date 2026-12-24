import 'package:intl/intl.dart';

String rupees(int minor) => NumberFormat(
  minor % 100 == 0 ? '₹\u00a0#,##,##0' : '₹\u00a0#,##,##0.00',
  'en_IN',
).format(minor / 100);

String percent(double value) => NumberFormat('0.00##', 'en_IN').format(value);

String dayWords(DateTime day) => DateFormat('dd MMM yyyy', 'en_US').format(day);
