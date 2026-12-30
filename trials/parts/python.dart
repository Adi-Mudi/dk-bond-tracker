import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:path_provider/path_provider.dart';
import 'package:serious_python/serious_python.dart';

Widget app(Widget home) => MaterialApp(home: home);
Widget row(int i) => Text('Bond $i');

/// The engine part works in its own thread and writes one line when it is ready.
Future<String> use(BuildContext _) async {
  final folder = await getApplicationSupportDirectory();
  final out = File('${folder.path}/said.txt');
  if (out.existsSync()) out.deleteSync();
  final problem = await SeriousPython.run(
    environmentVariables: {
      'TRIAL_OUT': out.path,
      if (!kReleaseMode) 'TRIAL_TOOLS': '1',
    },
  );
  if (problem != null) return 'problem: $problem';
  for (var i = 0; i < 3000 && !out.existsSync(); i++) {
    await Future<void>.delayed(const Duration(milliseconds: 10));
  }
  return out.existsSync() ? out.readAsStringSync() : 'no answer';
}
