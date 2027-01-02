// traces: FEAT-157
// The switch of the app lock in the whole app of main.dart, against an engine
// that answers as the contract says, and the question to the phone.
import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/storage/lock_sign.dart';
import 'package:app/core/storage/phone_lock.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/core/widgets/start_page.dart';
import 'package:app/features/settings/data/repositories/app_lock_store.dart';
import 'package:app/features/settings/presentation/pages/settings_page.dart';
import 'package:app/features/settings/presentation/widgets/lock_parts.dart';
import 'package:app/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'core/network/contract_engine.dart';
import 'core/network/web_double.dart';

import 'package:app/core/network/web_client.dart' show Response;

void main() {
  late ContractEngine engine;
  late List<String> asked;
  late bool yes;
  late LockSign sign;
  Completer<void>? held; // the answer about the lock waits for it
  late Future<String> Function() startEngine;
  setUp(() {
    final folder = Directory.systemTemp.createTempSync('feat157-app-');
    addTearDown(() => folder.deleteSync(recursive: true));
    sign = LockSign(() async => folder);
    startEngine = () async => '1.0.0';
    engine = ContractEngine();
    asked = [];
    yes = true;
    held = null;
  });

  Future<void> start(WidgetTester tester, {bool settle = true}) async {
    tester.view
      ..physicalSize = const Size(412, 915)
      ..devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      StateScope(
        key: UniqueKey(),
        overrides: [
          apiProvider.overrideWithValue(
            engine.api(
              client: MockClient((request) async {
                if (request.url.path.endsWith('/prefs')) await held?.future;
                return engine.answer(request);
              }),
            ),
          ),
          lockSignProvider.overrideWithValue(sign),
        ],
        child: DkBondAlertApp(
          startEngine: () => startEngine(),
          unlock: (reason, {required tapped}) async {
            asked.add(reason);
            return yes;
          },
        ),
      ),
    );
    settle ? await tester.pumpAndSettle() : await tester.pump();
  }

  void phone(WidgetTester tester, List<AppLifecycleState> states) =>
      states.forEach(tester.binding.handleAppLifecycleStateChanged);
  const away = [
        AppLifecycleState.inactive,
        AppLifecycleState.hidden,
        AppLifecycleState.paused,
      ],
      back = [
        AppLifecycleState.hidden,
        AppLifecycleState.inactive,
        AppLifecycleState.resumed,
      ];

  Future<void> leave(WidgetTester tester) async {
    phone(tester, [...away, ...back]);
    await tester.pumpAndSettle();
  }

  /// Every word in the picture; what the lock hides is not in it.
  List<String> words() => [
    for (final text in find.byType(RichText).evaluate())
      (text.widget as RichText).text.toPlainText(),
  ];

  Future<void> tap(WidgetTester tester, Finder what) async {
    await tester.tap(what.last);
    await tester.pumpAndSettle();
  }

  final pages = find.byType(AppFrame), lock = find.byType(LockPage);

  for (final how in ['off', 'paused']) {
    testWidgets('FEAT157 TC20 the app opens at once while the lock is $how', (
      tester,
    ) async {
      engine
        ..lockOn = how == 'paused'
        ..lockPausedUntil = how == 'paused'
            ? DateTime.timestamp().add(const Duration(hours: 1))
            : null;
      await sign.keep(stands: true);
      await start(tester);
      expect((asked.length, pages.evaluate().length), (0, 1));
      await leave(tester);
      expect((asked.length, pages.evaluate().length), (0, 1));
    });
  }

  testWidgets('FEAT157 TC12 TC21 an engine without an answer keeps the lock', (
    tester,
  ) async {
    engine
      ..lockOn = false
      ..missing.add('getPrefs');
    await sign.keep(stands: true);
    yes = false;
    await start(tester);
    expect((asked.length, pages.evaluate().length), (1, 0));
    expect(lock, findsOneWidget);
  });

  final lockWords = [
    'DK Bond Alert',
    String.fromCharCode(Icons.lock_outline.codePoint),
    'App locked',
    'Unlock to view your bonds',
    'Unlock',
  ];

  testWidgets('FEAT157 TC38 nothing private is in the picture before the '
      'answer, at the start and at a return', (tester) async {
    engine.lockOn = false;
    await sign.keep(stands: true);
    held = Completer();
    await start(tester, settle: false);
    for (var wait = 0; wait < 4; wait++) {
      await tester.pump(const Duration(seconds: 1));
      expect(words(), lockWords);
      expect(pages, findsNothing);
    }
    held!.complete();
    await tester.pumpAndSettle();
    await tap(tester, find.text('Portfolio'));
    bool isPrivate(String word) => word.contains(RegExp('Example|₹|INE'));
    expect(words().where(isPrivate), isNotEmpty);

    held = Completer();
    phone(tester, [away.first]);
    for (final state in [...away.skip(1), ...back]) {
      phone(tester, [state]);
      await tester.pump();
      if (!tester.binding.framesEnabled) continue; // no picture is drawn
      expect([...words(), ...pages.evaluate()], isEmpty, reason: '$state');
    }
    await tester.pump(const Duration(seconds: 4));
    expect([...words(), ...pages.evaluate()], isEmpty);
    held!.complete();
    await tester.pumpAndSettle();
    expect(words().where(isPrivate), isNotEmpty);
    expect(asked, isEmpty);
  });

  test(
    'FEAT157 TC38 the list of open apps gets no picture of the real app',
    () {
      final activity = File(
        'android/app/src/main/kotlin/com/dkbondtracker/app/MainActivity.kt',
      ).readAsStringSync();
      expect(
        activity,
        matches(
          RegExp(
            r'if \(Build\.VERSION\.SDK_INT >= Build\.VERSION_CODES\.TIRAMISU\) '
            r'setRecentsScreenshotEnabled\(false\)\s+'
            r'else if \(!isTestApp\) window\.setFlags\(secure, secure\)\n',
          ),
        ),
      );
      expect(activity, contains('LayoutParams.FLAG_SECURE\n'));
      // Only the one id of the test app is free; every other one gets the flag.
      final free = RegExp(r'val isTestApp = packageName\.endsWith\("(.+)"\)\n')
          .firstMatch(activity)![1]!;
      for (final (id, isFree) in [
        ('com.dkbondtracker.app.test', true),
        ('com.dkbondtracker.app', false),
        ('com.dkbondtracker.app.tests', false),
        ('com.dkbondtracker.apptest', false),
        ('org.unknown', false),
        ('', false),
      ]) {
        expect(id.endsWith(free), isFree, reason: id);
      }
    },
  );

  Future<void> comeBack(WidgetTester tester) async {
    phone(tester, [...away, ...back]);
    await tester.pump();
  }

  Json told(Object? on, [Object? until]) => {
    ...jsonDecode(engine.answer(engine.seen.last).body) as Json,
    'biometricLock': on,
    'lockPausedUntil': until,
  };
  final faults = <String, String Function()?>{
    'no answer': null,
    'a late answer that says off': null,
    'a broken answer': () => '{"biometricLock": fal',
    'an empty answer': () => '',
    'an unknown value': () => jsonEncode(told('maybe')),
    'no value': () => jsonEncode(told(null)),
    'an unknown end of the pause': () => jsonEncode(told(true, 'soon')),
  };
  for (final MapEntry(key: name, value: body) in faults.entries) {
    for (final atStart in [true, false]) {
      testWidgets('FEAT157 TC39 $name is a lock at the '
          '${atStart ? 'start' : 'return'}, with one question', (tester) async {
        engine.lockOn = false;
        await sign.keep(stands: true);
        if (!atStart) await start(tester);
        yes = false;
        if (body == null) {
          held = Completer();
        } else {
          engine.next['getPrefs'] = [
            (_) => Response(
              body(),
              200,
              headers: {'content-type': 'application/json'},
            ),
          ];
        }
        atStart ? await start(tester, settle: false) : await comeBack(tester);
        if (body == null) {
          await tester.pump(AppLock.wait - const Duration(milliseconds: 1));
          expect((asked.length, pages.evaluate().length), (0, 0));
          await tester.pump(const Duration(milliseconds: 1));
        }
        await tester.pumpAndSettle();
        expect((asked.length, pages.evaluate().length), (1, 0));
        if (name.contains('late')) held!.complete();
        await tester.pump(const Duration(minutes: 1));
        expect((asked.length, pages.evaluate().length), (1, 0));
        expect(lock, findsOneWidget);
      });
    }
  }

  testWidgets('FEAT157 TC39 an engine that cannot start opens nothing', (
    tester,
  ) async {
    engine
      ..lockOn = false
      ..missing.add('getPrefs');
    await sign.keep(stands: true);
    yes = false;
    startEngine = () async => throw const EngineNotReady('no_answer');
    await start(tester);
    expect(find.byType(FaultPage), findsOneWidget);
    expect((asked.length, pages.evaluate().length), (1, 0));
    startEngine = () async => '1.0.0';
    await tap(tester, find.byType(FilledButton));
    expect((asked.length, pages.evaluate().length), (2, 0));
    expect(lock, findsOneWidget);
  });

  for (final late in [1, 4, 7]) {
    testWidgets('FEAT157 TC40 one question, when the answer "on" needs $late '
        'seconds', (tester) async {
      yes = false;
      await sign.keep(stands: true);
      held = Completer();
      await start(tester, settle: false);
      await tester.pump(Duration(seconds: late));
      held!.complete();
      await tester.pumpAndSettle();
      expect(asked, hasLength(1));
      yes = true;
      await tap(tester, find.text('Unlock'));
      expect((asked.length, pages.evaluate().length), (2, 1));

      yes = false;
      held = Completer();
      await comeBack(tester);
      await tester.pump(Duration(seconds: late));
      held!.complete();
      await tester.pumpAndSettle();
      await tester.pump(const Duration(minutes: 1));
      expect((asked.length, pages.evaluate().length), (3, 0));
    });
  }

  testWidgets('FEAT157 TC37 TC40 a lock that was on at the last time asks with '
      'the first picture, once, while the engine still starts', (tester) async {
    final engineRuns = Completer<String>();
    startEngine = () => engineRuns.future;
    held = Completer();
    await start(tester, settle: false);
    await tester.pump();
    expect(asked, hasLength(1));
    engineRuns.complete('1.0.0');
    held!.complete();
    await tester.pumpAndSettle();
    expect((asked.length, pages.evaluate().length), (1, 1));
  });

  testWidgets('FEAT157 TC30 from More to Settings, off, away, and on again', (
    tester,
  ) async {
    await start(tester);
    expect(asked, ['Unlock to view your bonds']);
    await tap(tester, find.text('More'));
    await tap(tester, find.text('Settings'));
    await tap(tester, find.byType(LockSwitch));
    await tap(tester, find.text('Turn off'));
    await tap(tester, find.text('Turn off'));
    expect(asked.last, 'Confirm to turn the app lock off');
    await leave(tester);
    expect((asked.length, find.byType(SettingsPage).evaluate().length), (2, 1));

    await start(tester); // the app was closed: off stays off
    expect((asked.length, pages.evaluate().length), (2, 1));
    await tap(tester, find.text('More'));
    await tap(tester, find.text('Settings'));
    await tap(tester, find.byType(LockSwitch));
    yes = false;
    await leave(tester);
    expect(asked.skip(2), [
      'Confirm to turn the app lock on',
      'Unlock to view your bonds',
    ]);
    expect((pages.evaluate().length, lock.evaluate().length), (0, 1));
  });

  testWidgets('FEAT157 TC35 Settings asks the engine each time it opens', (
    tester,
  ) async {
    await start(tester);
    Future<void> settings() async {
      await tap(tester, find.text('More'));
      await tap(tester, find.text('Settings'));
    }

    final paused = find.textContaining('Paused until', findRichText: true);
    await settings();
    expect(paused, findsNothing);
    await tap(tester, find.byTooltip('Back'));
    engine.lockPausedUntil = DateTime.timestamp().add(const Duration(hours: 1));
    await settings();
    expect(paused, findsOneWidget);
    await tap(tester, find.byTooltip('Back'));
    engine.lockPausedUntil = null; // a changed clock ended the pause
    await settings();
    expect(paused, findsNothing);
  });

  testWidgets('FEAT157 TC30 Back leaves Settings', (tester) async {
    await start(tester);
    for (final back in [
      () => tester.tap(find.byTooltip('Back')),
      () => tester.binding.handlePopRoute(),
    ]) {
      await tap(tester, find.text('More'));
      await tap(tester, find.text('Settings'));
      expect(find.byType(SettingsPage), findsOneWidget);
      await back();
      await tester.pumpAndSettle();
      expect(find.byType(SettingsPage), findsNothing);
    }
  });

  test('FEAT157 TC28 the phone says if it has a screen lock', () async {
    expect(await hasScreenLock(window: _Phone(() => true)), isTrue);
    expect(await hasScreenLock(window: _Phone(() => false)), isFalse);
    final silent = _Phone(() => throw Exception('no answer'));
    expect(await hasScreenLock(window: silent), isTrue);
  });
}

class _Phone extends Fake implements LocalAuthentication {
  _Phone(this._answer);

  final bool Function() _answer;

  @override
  Future<bool> isDeviceSupported() async => _answer();
}
