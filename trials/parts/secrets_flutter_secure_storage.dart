import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

Widget app(Widget home) => MaterialApp(home: home);
Widget row(int i) => Text('Bond $i');
Future<String> use(BuildContext _) async {
  const box = FlutterSecureStorage(
    aOptions: AndroidOptions(resetOnError: false),
  );
  for (var i = 0; i < 10; i++) {
    await box.write(key: 'k$i', value: 'secret $i');
  }
  final said = await box.read(key: 'k9');
  for (var i = 0; i < 10; i++) {
    await box.delete(key: 'k$i');
  }
  return '$said, then ${await box.read(key: 'k9')}';
}
