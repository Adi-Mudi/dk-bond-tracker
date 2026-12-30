import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

Widget app(Widget home) => MaterialApp(home: home);
Widget row(int i) => Text('Bond $i');
Future<String> use(BuildContext _) async =>
    (await const MethodChannel('trial').invokeMethod<String>('folder'))!;
