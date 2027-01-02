// traces: FEAT-157
// The switch of the app lock in the whole app of main.dart, against an engine
// that answers as the contract says, and the question to the phone.
import 'package:app/core/network/api_client.dart';
import 'package:app/core/storage/phone_lock.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/features/settings/presentation/pages/settings_page.dart';
import 'package:app/features/settings/presentation/widgets/lock_parts.dart';
import 'package:app/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'core/network/contract_engine.dart';

void main() {
  late ContractEngine engine;
  late List<String> asked;
  late bool yes;
  setUp(() {
    engine = ContractEngine();
    asked = [];
    yes = true;
  });

  Future<void> start(WidgetTester tester) async {
    tester.view
      ..physicalSize = const Size(412, 915)
      ..devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(
      StateScope(
        key: UniqueKey(),
        overrides: [apiProvider.overrideWithValue(engine.api())],
        child: DkBondAlertApp(
          startEngine: () async => '1.0.0',
          unlock: (reason, {required tapped}) async {
            asked.add(reason);
            return yes;
          },
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  Future<void> leave(WidgetTester tester) async {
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
    yes = false;
    await start(tester);
    expect((asked.length, pages.evaluate().length), (1, 0));
    expect(lock, findsOneWidget);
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
