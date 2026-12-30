import 'dart:typed_data';

import 'package:crypto/crypto.dart';
import 'package:flutter/material.dart';

Widget app(Widget home) => MaterialApp(home: home);
Widget row(int i) => Text('Bond $i');
Future<String> use(BuildContext _) async {
  final file = Uint8List(1000000);
  var said = '';
  for (var i = 0; i < 10; i++) {
    file[0] = i;
    said = '${sha256.convert(file)}';
  }
  return said;
}
