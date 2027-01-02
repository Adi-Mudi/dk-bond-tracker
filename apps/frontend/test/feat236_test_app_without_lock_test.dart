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
const devApp = 'com.dkbondtracker.app.dev';
const realApp = 'com.dkbondtracker.app';

/// The builds that are not the real app, each with its ribbon.
const marked = {testApp: 'TEST', devApp: 'DEV'};

/// Every other start: the real app, no word, and words that only look like the TEST app.
const locked = [
  [realApp],
  <String>[],
  [''],
  ['$testApp.more'],
  ['more.$testApp'],
  ['com.dkbondtracker.app.Test'],
  ['com.dkbondtracker.app.develop'],
  ['com.dkbondtracker.app.staging'],
  [testApp, devApp],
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

  Future<void> leaveAndComeBack(
    WidgetTester tester, {
    VoidCallback? meanwhile,
  }) async {
    for (final state in [
      AppLifecycleState.inactive,
      AppLifecycleState.hidden,
      AppLifecycleState.paused,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(state);
    }
    meanwhile?.call();
    for (final state in [
      AppLifecycleState.hidden,
      AppLifecycleState.inactive,
      AppLifecycleState.resumed,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(state);
    }
    await tester.pumpAndSettle();
  }

  /// The words of every ribbon on the page; the real app has none.
  List<String> ribbons(WidgetTester tester) => [
    for (final one in tester.widgetList<Banner>(find.byType(Banner)))
      one.message,
  ];

  test('FEAT236 XC9 TC35 only the exact id of the TEST app has no lock', () {
    for (final MapEntry(key: id, value: name) in marked.entries) {
      expect(opensWithoutLock([id]), isTrue, reason: id);
      expect(ribbonOf([id]), name);
    }
    for (final words in locked) {
      expect(opensWithoutLock(words), isFalse, reason: '$words');
      expect(ribbonOf(words), isNull, reason: '$words');
    }
  });

  for (final MapEntry(key: id, value: name) in marked.entries) {
    testWidgets(
      'FEAT236 XC10 TC36 TC46 no lock page and the ribbon $name: $id',
      (tester) async {
        await open(tester, [id]);
        expect(ribbons(tester), [name], reason: 'the first picture');
        expect(
          find.byType(LockPage),
          findsNothing,
          reason: 'the first picture',
        );
        await tester.pumpAndSettle();
        expect(find.byType(AppFrame), findsOneWidget);
        await leaveAndComeBack(tester);
        expect(
          find.byType(LockPage),
          findsNothing,
          reason: 'after coming back',
        );
        expect(find.byType(AppFrame), findsOneWidget);
        expect(ribbons(tester), [name]);
        expect(asked, 0, reason: 'Android is never asked');
      },
    );
  }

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
        expect(ribbons(tester), isEmpty, reason: 'no mark: $words');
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
    expect(appFlavor, releaseRun ? isIn(['real', 'trial']) : isNull);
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
      expect(ribbons(tester), ['TEST']);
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
      expect(ribbons(tester), isEmpty, reason: 'the real app has no mark');
      expect(find.byType(LockPage), findsNothing);
      expect(find.byType(AppFrame), findsOneWidget);
    },
  );

  /// The longest time that the owner can choose (lockTimeout in contracts/openapi.yaml).
  const longest = Duration(minutes: 5);

  testWidgets(
    'FEAT236 XC9 TC56 main: the real app is locked again after it was left',
    (tester) async {
      var right = true;
      final questions = await startMain(tester, [realApp], () async => right);
      expect(find.byType(AppFrame), findsOneWidget);
      // The lock that main made, in its place in the running app. Only its
      // clock is ours, because nobody can wait for so long in a test.
      var clock = DateTime(2027, 1, 2, 9);
      DateTime now() => clock;
      final place = tester.element(find.byType(AppLock));
      final made = place.widget as AppLock;
      tester.binding.buildOwner!.buildScope(
        place,
        () => place.update(
          AppLock(
            key: made.key,
            unlock: made.unlock,
            timeout: made.timeout,
            nothingPrivate: made.nothingPrivate,
            now: now,
            child: made.child,
          ),
        ),
      );
      right = false;
      await leaveAndComeBack(
        tester,
        meanwhile: () => clock = clock.add(longest),
      );
      expect(tester.widget<AppLock>(find.byType(AppLock)).now, now);
      expect(find.byType(LockPage), findsOneWidget);
      expect(find.byType(AppFrame), findsNothing);
      expect(questions, ['authenticate', 'authenticate']);
    },
  );

  testWidgets('FEAT236 XC9 TC64 main: the real app locks at once', (
    tester,
  ) async {
    var right = true;
    final questions = await startMain(tester, [realApp], () async => right);
    expect(find.byType(AppFrame), findsOneWidget);
    right = false;
    await leaveAndComeBack(tester); // nobody has chosen a longer time
    expect(find.byType(LockPage), findsOneWidget);
    expect(find.byType(AppFrame), findsNothing);
    expect(questions, ['authenticate', 'authenticate']);
  });

  testWidgets('FEAT236 XC9 TC56 main: the TEST app stays open', (tester) async {
    final questions = await startMain(tester, [testApp], () async => false);
    await leaveAndComeBack(tester);
    expect(find.byType(LockPage), findsNothing);
    expect(find.byType(AppFrame), findsOneWidget);
    expect(questions, isEmpty);
  });
}
