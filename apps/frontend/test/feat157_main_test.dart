// traces: FEAT-157
// main() itself: it gives the app the real sign of an open lock.
import 'dart:io';

import 'package:app/core/widgets/app_lock.dart';
import 'package:app/main.dart' as app;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  // One engine lives as long as the process, so both starts share its folder.
  final folder = Directory.systemTemp.createTempSync('feat157-main-');
  tearDownAll(() => folder.deleteSync(recursive: true));

  for (final open in [false, true]) {
    testWidgets(
      'FEAT157 TC37 main() asks ${open ? 'the engine first, while '
                'the lock was open' : 'the owner at once, while the lock was '
                'on'}',
      (tester) async {
        if (open) File('${folder.path}/lock-is-open').createSync();
        var asked = 0;
        final phone = tester.binding.defaultBinaryMessenger;
        const folders = MethodChannel('plugins.flutter.io/path_provider'),
            fingers = MethodChannel('plugins.flutter.io/local_auth');
        phone
          ..setMockMethodCallHandler(folders, (_) async => folder.path)
          ..setMockMethodCallHandler(fingers, (_) async {
            asked++;
            return false;
          });
        addTearDown(
          () => phone
            ..setMockMethodCallHandler(folders, null)
            ..setMockMethodCallHandler(fingers, null),
        );

        final onError = FlutterError.onError;
        app.main(const ['com.dkbondtracker.app']);
        FlutterError.onError = onError;
        await tester.pump();
        await tester.pump();
        expect(find.byType(LockPage), findsOneWidget);
        expect(asked, open ? 0 : 1);
        await tester.pump(AppLock.wait);
        expect(asked, 1);
        await tester.pumpWidget(const SizedBox());
        // No engine runs here; this ends the waiting for it.
        File('${folder.path}/run/stopped').createSync(recursive: true);
        await tester.pump(const Duration(seconds: 1));
      },
    );
  }
}
