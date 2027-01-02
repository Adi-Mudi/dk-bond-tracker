// traces: FEAT-157, FEAT-236, SEC-02
// Two rules at the same place in main.dart, together: the TEST app, known by its
// exact id, never has a lock (FEAT-236), and the owner can turn the lock of the
// real app off or pause it (FEAT-157). Where anything is not sure, the real app
// is locked.
import 'dart:async';
import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/web_client.dart' show Response;
import 'package:app/core/storage/lock_sign.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/features/settings/data/repositories/app_lock_store.dart';
import 'package:app/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'core/network/contract_engine.dart';
import 'core/network/web_double.dart';

/// What the owner chose, as the engine and the sign tell it.
typedef Choice = ({
  bool sign,
  bool on,
  Duration? pause,
  Future<Response> Function()? instead,
});

/// The lock is off or paused, and both places say so.
const sure = <String, Choice>{
  'off': (sign: true, on: false, pause: null, instead: null),
  'paused': (sign: true, on: true, pause: Duration(hours: 1), instead: null),
};

/// The lock is on, or it is not sure that it is off.
final doubt = <String, Choice>{
  'on': (sign: false, on: true, pause: null, instead: null),
  'on, with an old sign': (sign: true, on: true, pause: null, instead: null),
  'a pause that is over': (
    sign: true,
    on: true,
    pause: const Duration(minutes: -1),
    instead: null,
  ),
  'an engine that refuses': (
    sign: true,
    on: false,
    pause: null,
    instead: () async => Response('{}', 401),
  ),
  'an answer that is no setting': (
    sign: true,
    on: false,
    pause: null,
    instead: () async => Response('{"biometricLock": "no"}', 200),
  ),
  'an engine that is not there': (
    sign: true,
    on: false,
    pause: null,
    instead: () async => throw const SocketException('refused'),
  ),
  'an engine that never answers': (
    sign: true,
    on: false,
    pause: null,
    instead: () => Completer<Response>().future,
  ),
};

const realApp = 'com.dkbondtracker.app';
const ribbons = {'$realApp.test': 'TEST', '$realApp.dev': 'DEV'};

/// The real app, no id at all, and ids that only look like the TEST app.
const withLock = [
  [realApp],
  <String>[],
  ['$realApp.test.more'],
  ['$realApp.Test'],
  ['$realApp.test', realApp],
];

void main() {
  late int asked, settingsRead;

  Future<void> open(
    WidgetTester tester,
    List<String> startWords,
    Choice choice,
  ) async {
    asked = settingsRead = 0;
    final folder = Directory.systemTemp.createTempSync('feat157-236-');
    addTearDown(() => folder.deleteSync(recursive: true));
    if (choice.sign) File('${folder.path}/lock-is-open').createSync();
    final engine = ContractEngine()
      ..lockOn = choice.on
      ..lockPausedUntil = switch (choice.pause) {
        final time? => DateTime.timestamp().add(time),
        null => null,
      };
    await tester.pumpWidget(
      StateScope(
        key: UniqueKey(),
        overrides: [
          apiProvider.overrideWithValue(
            engine.api(
              client: MockClient((request) async {
                if (request.url.path.endsWith('/prefs')) {
                  settingsRead++;
                  if (choice.instead case final instead?) return instead();
                }
                return engine.answer(request);
              }),
            ),
          ),
          lockSignProvider.overrideWithValue(LockSign(() async => folder)),
        ],
        child: DkBondAlertApp(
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
    [
      AppLifecycleState.inactive,
      AppLifecycleState.hidden,
      AppLifecycleState.paused,
      AppLifecycleState.hidden,
      AppLifecycleState.inactive,
      AppLifecycleState.resumed,
    ].forEach(tester.binding.handleAppLifecycleStateChanged);
    await tester.pump();
  }

  /// Long enough for the engine to answer, or for the app to stop waiting.
  Future<void> settle(WidgetTester tester) async {
    for (var turn = 0; turn < 8; turn++) {
      await tester.pump(const Duration(seconds: 5));
    }
  }

  final pages = find.byType(AppFrame), lock = find.byType(LockPage);
  List<String> ribbon(WidgetTester tester) => [
    for (final one in tester.widgetList<Banner>(find.byType(Banner)))
      one.message,
  ];

  for (final MapEntry(key: id, value: name) in ribbons.entries) {
    for (final MapEntry(key: what, value: choice) in {
      ...sure,
      ...doubt,
    }.entries) {
      testWidgets('FEAT236 XC9 TC36 the $name app is open, lock: $what', (
        tester,
      ) async {
        await open(tester, [id], choice);
        expect(lock, findsNothing, reason: 'the first picture');
        await settle(tester);
        await leaveAndComeBack(tester);
        expect(lock, findsNothing, reason: 'the return');
        await settle(tester);
        expect((asked, pages.evaluate().length), (0, 1));
        expect(lock, findsNothing);
        expect(ribbon(tester), [name]);
      });
    }
  }

  for (final words in withLock) {
    for (final MapEntry(key: what, value: choice) in sure.entries) {
      testWidgets('FEAT157 TC20 $words opens without a question, lock: $what', (
        tester,
      ) async {
        await open(tester, words, choice);
        expect(pages, findsNothing, reason: 'the setting is not read yet');
        await settle(tester);
        expect((asked, pages.evaluate().length), (0, 1));
        final before = settingsRead;
        await leaveAndComeBack(tester);
        await settle(tester);
        expect((asked, pages.evaluate().length), (0, 1));
        expect(settingsRead, greaterThan(before), reason: 'asked again');
        expect(ribbon(tester), isEmpty);
      });
    }
    for (final MapEntry(key: what, value: choice) in doubt.entries) {
      testWidgets('FEAT157 TC21 FEAT236 TC37 $words is locked, lock: $what', (
        tester,
      ) async {
        await open(tester, words, choice);
        expect(pages, findsNothing, reason: 'the first picture');
        await settle(tester);
        expect((asked, pages.evaluate().length), (1, 0));
        expect(lock, findsOneWidget);
        await leaveAndComeBack(tester);
        expect(pages, findsNothing, reason: 'the return');
        await settle(tester);
        expect((asked, pages.evaluate().length), (2, 0));
        expect(lock, findsOneWidget);
        expect(ribbon(tester), isEmpty);
      });
    }
  }
}
