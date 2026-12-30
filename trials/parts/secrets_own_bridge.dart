import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

Widget app(Widget home) => MaterialApp(home: home);
Widget row(int i) => Text('Bond $i');
const phone = MethodChannel('trial');
Future<String> use(BuildContext _) async {
  for (var i = 0; i < 10; i++) {
    await phone.invokeMethod<void>('put', ['k$i', 'secret $i']);
  }
  final said = await phone.invokeMethod<String>('get', ['k9']);
  for (var i = 0; i < 10; i++) {
    await phone.invokeMethod<void>('delete', ['k$i']);
  }
  return '$said, then ${await phone.invokeMethod<String>('get', ['k9'])}';
}
