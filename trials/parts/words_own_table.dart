import 'package:flutter/material.dart';

Widget app(Widget home) => MaterialApp(home: home);
const _words = {'one': '1 bond', 'other': '{n} bonds'};
const _months = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', //
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
];
String _money(int n) {
  final text = '$n';
  if (text.length <= 3) return '₹$text';
  final head = text.substring(0, text.length - 3);
  final parts = <String>[];
  for (var end = head.length; end > 0; end -= 2) {
    parts.insert(0, head.substring(end > 1 ? end - 2 : 0, end));
  }
  return '₹${parts.join(',')},${text.substring(text.length - 3)}';
}

String line(int i) {
  final day = DateTime(2026, 1, 1 + i);
  final count = _words[i == 1 ? 'one' : 'other']!.replaceAll('{n}', '$i');
  return '$count ${_money(i * 98765)} ${day.day} ${_months[day.month - 1]} ${day.year}';
}

Widget row(int i) => Text(line(i));
Future<String> use(BuildContext _) async {
  var said = '';
  for (var i = 0; i < 2000; i++) {
    said = line(i);
  }
  return said;
}
