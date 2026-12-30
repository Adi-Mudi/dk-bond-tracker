import 'package:flutter/material.dart';
import 'package:path_provider/path_provider.dart';

Widget app(Widget home) => MaterialApp(home: home);
Widget row(int i) => Text('Bond $i');
Future<String> use(BuildContext _) async =>
    (await getApplicationSupportDirectory()).path;
