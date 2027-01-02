// traces: FEAT-236, SEC-02
// Fixed rule of the Developer, 2027-01-02: every TEST app opens without PIN and
// finger, and the real app always asks.
// This file runs twice: with the other tests as a debug app, and compiled as a
// release by config/scripts/release_tests.sh, because a fault beside the rule can
// hide in the branch of one kind of build, as in TEST app 5210.
import 'dart:async';
import 'dart:convert';

import 'package:app/core/storage/phone_lock.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/main.dart' as app;
import 'package:app/main.dart' show DkBondAlertApp;
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

/// release_tests.sh says so; TC-40 looks if Flutter really compiled a release.
const releaseRun = bool.fromEnvironment('DKBT_RELEASE_RUN');

const testApp = 'com.dkbondtracker.app.test';
const realApp = 'com.dkbondtracker.app';

/// Every other start: the real app, no word, and words that only look like the TEST app.
const locked = [
  [realApp],
  <String>[],
  [''],
  ['$testApp.more'],
  ['more.$testApp'],
  ['com.dkbondtracker.app.Test'],
  [' $testApp'],
  ['test'],
  [realApp, testApp],
  [testApp, realApp],
];

void main() {
  var asked = 0;

  Future<void> open(WidgetTester tester, List<String> startWords) async {
    asked = 0;
    await tester.pumpWidget(
      StateScope(
        child: DkBondAlertApp(
          key: UniqueKey(),
          startWords: startWords,
          startEngine: () async => '1.0.0',
          unlock: (_, {required tapped}) async {
            asked++;
            return false;
          },
        ),
      ),
    );
  }

  Future<void> leaveAndComeBack(WidgetTester tester) async {
    for (final state in [
      AppLifecycleState.inactive,
      AppLifecycleState.hidden,
      AppLifecycleState.paused,
      AppLifecycleState.hidden,
      AppLifecycleState.inactive,
      AppLifecycleState.resumed,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(state);
    }
    await tester.pumpAndSettle();
  }

  test('FEAT236 XC9 TC35 only the exact id of the TEST app has no lock', () {
    expect(opensWithoutLock([testApp]), isTrue);
    for (final words in locked) {
      expect(opensWithoutLock(words), isFalse, reason: '$words');
    }
  });

  testWidgets('FEAT236 XC9 TC36 the TEST app never shows the lock page', (
    tester,
  ) async {
    await open(tester, [testApp]);
    expect(find.byType(LockPage), findsNothing, reason: 'the first picture');
    await tester.pumpAndSettle();
    expect(find.byType(AppFrame), findsOneWidget);
    await leaveAndComeBack(tester);
    expect(find.byType(LockPage), findsNothing, reason: 'after coming back');
    expect(find.byType(AppFrame), findsOneWidget);
    expect(asked, 0, reason: 'Android is never asked');
  });

  // No owner's switch is set here, so nothing says otherwise.
  for (final words in locked) {
    testWidgets(
      'FEAT236 XC9 TC37 locked at its first start: ${jsonEncode(words)}',
      (tester) async {
        await open(tester, words);
        expect(find.byType(LockPage), findsOneWidget, reason: '$words');
        await tester.pumpAndSettle();
        expect(find.byType(LockPage), findsOneWidget, reason: '$words');
        expect(find.byType(AppFrame), findsNothing, reason: '$words');
        expect(asked, 1, reason: '$words');
        await leaveAndComeBack(tester);
        expect(find.byType(LockPage), findsOneWidget, reason: '$words');
        expect(asked, 2, reason: '$words');
      },
    );
  }

  testWidgets('FEAT236 XC9 TC37 without any word the app is locked', (
    tester,
  ) async {
    await tester.pumpWidget(
      StateScope(
        child: DkBondAlertApp(
          startEngine: () async => '1.0.0',
          unlock: (_, {required tapped}) async => false,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.byType(LockPage), findsOneWidget);
    expect(find.byType(AppFrame), findsNothing);
  });

  test('FEAT236 XC9 TC40 this run is the kind of build that was asked for', () {
    expect(kReleaseMode, releaseRun);
  });

  /// The app as Android starts it: main itself, with the real question to Android behind the lock.
  Future<List<String>> startMain(
    WidgetTester tester,
    List<String> startWords,
    Future<bool> Function() android,
  ) async {
    final questions = <String>[];
    final phone = tester.binding.defaultBinaryMessenger;
    void answer(String channel, Future<Object?> Function(MethodCall) way) {
      phone.setMockMethodCallHandler(MethodChannel(channel), way);
      addTearDown(
        () => phone.setMockMethodCallHandler(MethodChannel(channel), null),
      );
    }

    answer('dkbt/phone', (_) async => null);
    // The engine waits for its folder for ever: this test is about the lock.
    answer(
      'plugins.flutter.io/path_provider',
      (_) => Completer<Object?>().future,
    );
    answer('plugins.flutter.io/local_auth', (call) {
      questions.add(call.method);
      return android();
    });
    final onError = FlutterError.onError;
    final onPlatformError = PlatformDispatcher.instance.onError;
    app.main(startWords);
    FlutterError.onError = onError;
    PlatformDispatcher.instance.onError = onPlatformError;
    await tester.pumpAndSettle();
    return questions;
  }

  testWidgets(
    'FEAT236 XC9 TC41 main: the TEST app opens, Android is not asked',
    (tester) async {
      final questions = await startMain(tester, [testApp], () async => false);
      expect(find.byType(AppFrame), findsOneWidget);
      expect(find.byType(LockPage), findsNothing);
      expect(questions, isEmpty);
    },
  );

  testWidgets(
    'FEAT236 XC9 TC41 main: the real app opens only when Android says yes',
    (tester) async {
      var right = false;
      final questions = await startMain(tester, [realApp], () async => right);
      expect(questions, ['authenticate'], reason: 'Android itself is asked');
      expect(find.byType(LockPage), findsOneWidget, reason: 'a wrong finger');
      expect(find.byType(AppFrame), findsNothing);
      right = true;
      await tester.tap(find.byType(FilledButton));
      await tester.pumpAndSettle();
      expect(questions, ['authenticate', 'authenticate']);
      expect(find.byType(LockPage), findsNothing);
      expect(find.byType(AppFrame), findsOneWidget);
    },
  );
}
