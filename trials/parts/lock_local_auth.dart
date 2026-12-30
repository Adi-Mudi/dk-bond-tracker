import 'package:flutter/material.dart';
import 'package:local_auth/local_auth.dart';

Widget app(Widget home) => MaterialApp(home: home);
Widget row(int i) => Text('Bond $i');
Future<String> use(BuildContext _) async {
  debugPrint('TRIAL asking 1');
  final open = await LocalAuthentication().authenticate(
    localizedReason: 'Open the trial',
    sensitiveTransaction: false,
  );
  return 'open: $open';
}
