import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart';

Widget app(Widget home) => MaterialApp(
  localizationsDelegates: GlobalMaterialLocalizations.delegates,
  supportedLocales: const [Locale('en', 'IN')],
  home: home,
);
final _money = NumberFormat.currency(
  locale: 'en_IN',
  symbol: '₹',
  decimalDigits: 0,
);
final _day = DateFormat('d MMM yyyy');
String line(int i) =>
    '${Intl.plural(i, one: '1 bond', other: '$i bonds')} ${_money.format(i * 98765)} ${_day.format(DateTime(2026, 1, 1 + i))}';
Widget row(int i) => Text(line(i));
Future<String> use(BuildContext _) async {
  var said = '';
  for (var i = 0; i < 2000; i++) {
    said = line(i);
  }
  return said;
}
