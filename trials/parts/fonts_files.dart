import 'package:flutter/material.dart';

Widget app(Widget home) => MaterialApp(
  theme: ThemeData(fontFamily: 'Inter'),
  home: home,
);
Widget row(int i) =>
    Text('Bond $i ₹98,765', style: const TextStyle(fontFamily: 'JetBrains Mono'));
Future<String> use(BuildContext context) async =>
    '${Theme.of(context).textTheme.bodyMedium!.fontFamily}';
