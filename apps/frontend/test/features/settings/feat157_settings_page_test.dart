// The Settings page with the switch of the app lock, inside the real AppLock and
// against an engine that answers as the contract says (FEAT-157).
import 'dart:async';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart' show ErrorCode;
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/features/settings/data/repositories/app_lock_store.dart';
import 'package:app/features/settings/domain/entities/lock_setting.dart';
import 'package:app/features/settings/presentation/pages/settings_page.dart';
import 'package:app/features/settings/presentation/state/lock_desk.dart';
import 'package:app/features/settings/presentation/widgets/lock_parts.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../contrast.dart';
import '../../core/network/contract_engine.dart';
import '../../core/network/web_double.dart';
import '../goals/goals_host.dart' show loadFonts;

void main() {
  late ContractEngine engine;
  late DateTime now;
  late List<String> asked;
  late bool yes, hasLock;
  Completer<bool>? finger;
  Completer<void>? late;

  setUp(() {
    now = DateTime(2027, 1, 2, 10, 15);
    engine = ContractEngine()..clock = () => now.toUtc();
    asked = [];
    yes = hasLock = true;
    finger = null;
    late = null;
  });

  Future<void> open(
    WidgetTester tester, {
    double width = 412,
    double letters = 1,
    VoidCallback onBack = SystemNavigator.pop,
  }) async {
    tester.view
      ..devicePixelRatio = 1
      ..physicalSize = Size(width, 800);
    tester.platformDispatcher.textScaleFactorTestValue = letters;
    addTearDown(tester.view.reset);
    addTearDown(tester.platformDispatcher.clearAllTestValues);
    final api = engine.api(
      client: MockClient((request) async {
        await late?.future;
        return engine.answer(request);
      }),
    );
    await tester.pumpWidget(
      StateScope(
        overrides: [
          apiProvider.overrideWithValue(api),
          lockClockProvider.overrideWithValue(() => now),
          screenLockProvider.overrideWithValue(() async => hasLock),
        ],
        child: MaterialApp(
          debugShowCheckedModeBanner: false,
          theme: appTheme,
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          builder: (context, pages) => AppLock(
            mayOpen: () async => true,
            unlock: (reason, {required tapped}) {
              expect(tapped, isFalse);
              asked.add(reason);
              return finger?.future ?? Future.value(yes);
            },
            child: pages!,
          ),
          home: Scaffold(body: SettingsPage(onBack: onBack)),
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  Future<void> tap(WidgetTester tester, String text) async {
    await tester.ensureVisible(find.text(text).last);
    await tester.pumpAndSettle();
    await tester.tap(find.text(text).last);
    await tester.pumpAndSettle();
  }

  Finder lockSwitch() => find.bySemanticsLabel('Biometric authentication');
  Future<void> flip(WidgetTester tester) async {
    await tester.tap(find.byType(LockSwitch));
    await tester.pumpAndSettle();
  }

  bool isOn(WidgetTester tester) =>
      tester.widget<LockSwitch>(find.byType(LockSwitch)).isOn;
  int changes() => engine.of('updatePrefs').length;
  Finder box(String name) => find.bySemanticsLabel(name);
  FilledButton button(WidgetTester tester, String text) =>
      tester.widget(find.widgetWithText(FilledButton, text));

  Future<void> own(WidgetTester tester, String hours, String minutes) async {
    await flip(tester);
    await tap(tester, 'Pause');
    await tester.enterText(find.byType(TextField).first, hours);
    await tester.enterText(find.byType(TextField).last, minutes);
    await tester.pumpAndSettle();
  }

  testWidgets('FEAT157 TC30 the words of the locked page, lock on', (
    tester,
  ) async {
    await open(tester);
    for (final text in [
      'Settings',
      'PRIVACY AND DISPLAY',
      'Biometric authentication',
      'Fingerprint, face or phone PIN.',
    ]) {
      expect(find.text(text), findsOne, reason: text);
    }
    expect(isOn(tester), isTrue);
    expect(find.textContaining('App lock is off'), findsNothing);
    expect(find.text('App lock timeout'), findsNothing);
  });

  testWidgets('FEAT157 TC26 a pause of 3 hours, step by step', (tester) async {
    await open(tester);
    await flip(tester);
    for (final text in [
      'Turn off the app lock?',
      'For some hours, at most 24. Comes back by itself.',
      'Stays off until you turn it on yourself.',
    ]) {
      expect(find.text(text), findsOne, reason: text);
    }
    await tap(tester, 'Pause');
    expect(find.text('Pause the app lock'), findsOne);
    expect(find.text('Pause until 11:15'), findsOne, reason: '1 hour first');
    await tap(tester, '3 hours');
    await tap(tester, 'Pause until 13:15');
    expect(asked, ['Confirm to pause the app lock']);
    expect(engine.bodyOf('updatePrefs'), {'lockPauseMinutes': 180});
    expect(find.text('Paused until 13:15'), findsOne);
    expect(find.text('App lock is paused'), findsOne);
    expect(isOn(tester), isFalse);
    expect(find.textContaining('App lock is off'), findsNothing);
  });

  for (final way in ['Resume now', 'the switch']) {
    testWidgets('FEAT157 TC26 $way ends the pause without a finger', (
      tester,
    ) async {
      engine.lockPausedUntil = now.add(const Duration(hours: 20)).toUtc();
      await open(tester);
      expect(find.text('Paused until 3 Jan, 06:15'), findsOne);
      way == 'the switch' ? await flip(tester) : await tap(tester, way);
      expect((asked.length, changes(), isOn(tester)), (0, 1, true));
      expect(engine.bodyOf('updatePrefs'), {'lockPauseMinutes': null});
      expect(find.text('App lock is on'), findsOne);
    });
  }

  testWidgets('FEAT157 TC26 turned off for good, then on again', (
    tester,
  ) async {
    await open(tester);
    await flip(tester);
    await tap(tester, 'Turn off');
    for (final text in [
      'The app will open without fingerprint or PIN, also after a restart.',
      'Anyone who holds your unlocked phone can see your bonds and amounts.',
      'It does not come back by itself. You can turn it on here at any time.',
    ]) {
      expect(find.text(text), findsOne, reason: text);
    }
    await tap(tester, 'Turn off');
    expect(asked, ['Confirm to turn the app lock off']);
    expect(engine.bodyOf('updatePrefs'), {'biometricLock': false});
    expect(find.text('App lock is off'), findsOne);
    expect(
      find.text(
        'App lock is off. Anyone who holds your unlocked phone can open the '
        'app and see your bonds and amounts.',
      ),
      findsOne,
    );
    await flip(tester);
    expect(asked.last, 'Confirm to turn the app lock on');
    expect(engine.bodyOf('updatePrefs'), {'biometricLock': true});
    expect((asked.length, isOn(tester)), (2, true));
    expect(find.text('App lock is on'), findsOne);
  });

  testWidgets('FEAT157 TC26 every Cancel leaves the lock as it was', (
    tester,
  ) async {
    await open(tester);
    for (final (steps, cancel) in [
      (<String>[], 'Cancel'),
      (['Pause'], 'Cancel'),
      (['Turn off'], 'Keep the lock'),
    ]) {
      await flip(tester);
      for (final step in steps) {
        await tap(tester, step);
      }
      await tap(tester, cancel);
      expect(find.text(cancel), findsNothing);
      expect((asked.length, changes(), isOn(tester)), (0, 0, true));
    }
  });

  testWidgets('FEAT157 TC26 a proof that fails changes nothing', (
    tester,
  ) async {
    yes = false;
    await open(tester);
    await flip(tester);
    await tap(tester, 'Turn off');
    await tap(tester, 'Turn off');
    await flip(tester);
    await tap(tester, 'Pause');
    await tap(tester, 'Pause until 11:15');
    engine.lockOn = false;
    await tester.pumpWidget(const SizedBox());
    await open(tester);
    await flip(tester);
    expect((asked.length, changes(), isOn(tester)), (3, 0, false));
    expect(find.text('Set a screen lock on your phone first'), findsNothing);
  });

  testWidgets('FEAT157 TC28 a phone without a screen lock gets told', (
    tester,
  ) async {
    yes = hasLock = false;
    engine.lockOn = false;
    await open(tester);
    await flip(tester);
    expect((changes(), isOn(tester)), (0, false));
    expect(find.text('Set a screen lock on your phone first'), findsOne);
  });

  for (final (hours, minutes, button) in [
    ('5', '30', 'Pause until 15:45'),
    ('', '1', 'Pause until 10:16'),
    ('24', '', 'Pause until 3 Jan, 10:15'),
    ('24', '00', 'Pause until 3 Jan, 10:15'),
    ('23', '59', 'Pause until 3 Jan, 10:14'),
  ]) {
    testWidgets('FEAT157 TC27 own time $hours:$minutes', (tester) async {
      await open(tester);
      await own(tester, hours, minutes);
      await tap(tester, button);
      final sent = engine.bodyOf('updatePrefs')['lockPauseMinutes'];
      final want =
          (int.tryParse(hours) ?? 0) * 60 + (int.tryParse(minutes) ?? 0);
      expect(sent, want);
    });
  }

  for (final (hours, minutes) in [
    ('0', '00'),
    ('', ''),
    ('24', '1'),
    ('25', '0'),
    ('1', '60'),
    ('99', '99'),
  ]) {
    testWidgets('FEAT157 TC27 own time $hours:$minutes is refused', (
      tester,
    ) async {
      await open(tester);
      await own(tester, hours == '' ? '1' : hours, minutes);
      await tester.enterText(find.byType(TextField).first, hours);
      await tester.pumpAndSettle();
      expect(button(tester, 'Pause').onPressed, isNull);
      final line = tester.widget<Text>(find.text('At most 24 hours'));
      expect(line.style!.color, AppColor.error);
      await tester.tap(find.text('2 hours'));
      await tester.pumpAndSettle();
      expect(button(tester, 'Pause until 12:15').onPressed, isNotNull);
      expect(
        tester
            .widgetList<TextField>(find.byType(TextField))
            .map((one) => one.controller!.text),
        everyElement(''),
      );
    });
  }

  testWidgets('FEAT157 TC50 the lengths and the boxes as on the locked page', (
    tester,
  ) async {
    await open(tester);
    await flip(tester);
    await tap(tester, 'Pause');
    TextStyle look(String text) => tester.widget<Text>(find.text(text)).style!;
    for (final (text, colour) in [
      ('1 hour', AppColor.onAccent),
      ('2 hours', AppColor.accent),
      ('3 hours', AppColor.accent),
    ]) {
      final style = look(text);
      expect(
        (style.fontSize, style.fontWeight, style.color),
        (14, FontWeight.w500, colour),
        reason: text,
      );
    }
    for (final field in tester.widgetList(find.byType(TextField))) {
      expect(tester.getSize(find.byWidget(field)), const Size(60, 48));
    }
  });

  testWidgets('FEAT157 TC51 back in the app the page asks the engine again', (
    tester,
  ) async {
    await open(tester);
    expect(isOn(tester), isTrue);
    engine.lockOn = false;
    // Too short for the lock to cover the pages.
    for (final state in [
      AppLifecycleState.inactive,
      AppLifecycleState.resumed,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(state);
    }
    await tester.pumpAndSettle();
    expect(isOn(tester), isFalse);
  });

  testWidgets('FEAT157 TC52 a second change waits for no one: it is not sent', (
    tester,
  ) async {
    await open(tester);
    final at = tester.element(find.byType(SettingsPage));
    final desk = StateScope.containerOf(at).read(lockDeskProvider.notifier);
    final words = AppLocalizations.of(at);
    final first = Completer<bool>(), proofs = <String>[];
    Future<bool> prove(String reason) {
      proofs.add(reason);
      return first.future;
    }

    final off = desk.turnOff(words, prove);
    unawaited(desk.pause(60, words, prove));
    unawaited(desk.resume(words));
    await tester.pumpAndSettle();
    expect(proofs, ['Confirm to turn the app lock off']);
    expect(changes(), 0);
    first.complete(true);
    await off;
    await tester.pumpAndSettle();
    expect(changes(), 1);
    expect(engine.bodyOf('updatePrefs'), {'biometricLock': false});
    await desk.turnOn(words, (_) async => true); // and then the next one goes
    await tester.pumpAndSettle();
    expect((changes(), isOn(tester)), (2, true));
  });

  testWidgets('FEAT157 TC27 only two digits go into a box', (tester) async {
    await open(tester);
    await own(tester, '123', 'a-5');
    expect(find.text('12'), findsOne);
    expect(find.text('5'), findsOne);
  });

  testWidgets('FEAT157 TC17 double taps open, ask and store once', (
    tester,
  ) async {
    await open(tester);
    await tester.tap(find.byType(LockSwitch));
    await tester.tap(find.byType(LockSwitch));
    await tester.pumpAndSettle();
    final off = find.text('Turn off');
    await tester.tap(off);
    await tester.tap(off, warnIfMissed: false);
    await tester.pumpAndSettle();
    expect(find.text('Keep the lock'), findsOne);
    finger = Completer();
    await tester.tap(off);
    await tester.tap(off, warnIfMissed: false);
    await tester.pumpAndSettle();
    await tester.tap(find.byType(LockSwitch));
    await tester.pumpAndSettle();
    expect(find.text('Turn off the app lock?'), findsNothing);
    finger!.complete(true);
    await tester.pumpAndSettle();
    expect((asked.length, changes(), isOn(tester)), (1, 1, false));
    expect(find.byType(SettingsPage), findsOne);
  });

  for (final (steps, last) in [
    (<String>[], 'Pause'),
    (<String>[], 'Turn off'),
    (<String>[], 'Cancel'),
    (['Pause'], 'Cancel'),
    (['Turn off'], 'Keep the lock'),
  ]) {
    testWidgets('FEAT157 TC42 two quick taps on $last after $steps: the second '
        'never reaches the page below', (tester) async {
      var left = 0;
      await open(tester, onBack: () => left++);
      await flip(tester);
      for (final step in steps) {
        await tap(tester, step);
      }
      final button = tester.getCenter(find.text(last).last);
      final leaves = tester.getCenter(find.byTooltip('Back'));
      final turns = tester.getCenter(find.byType(LockSwitch));
      await tester.tapAt(button);
      for (final second in [button, leaves, turns]) {
        await tester.pump(const Duration(milliseconds: 30));
        await tester.tapAt(second);
      }
      await tester.pumpAndSettle();
      expect((left, asked.length, changes(), isOn(tester)), (0, 0, 0, true));
      expect(
        find.text('Turn off the app lock?').evaluate().length,
        0,
        reason: 'the switch was not reached',
      );
    });
  }

  testWidgets('FEAT157 TC29 Back of the phone in each window', (tester) async {
    await open(tester);
    for (final steps in [
      <String>[],
      ['Pause'],
      ['Turn off'],
    ]) {
      await flip(tester);
      for (final step in steps) {
        await tap(tester, step);
      }
      await tester.binding.handlePopRoute();
      await tester.pumpAndSettle();
      expect(find.text('Turn off the app lock?'), findsNothing);
      expect(find.text('Pause the app lock'), findsNothing);
      expect((asked.length, changes(), isOn(tester)), (0, 0, true));
    }
  });

  testWidgets('FEAT157 TC31 the engine refuses: nothing changed, and told', (
    tester,
  ) async {
    await open(tester);
    engine.next['updatePrefs'] = [refuse(500, ErrorCode.internalError.wire)];
    await flip(tester);
    await tap(tester, 'Turn off');
    await tap(tester, 'Turn off');
    expect(
      find.text('Could not change the app lock. Please try again.'),
      findsOne,
    );
    expect(isOn(tester), isTrue);
    expect(engine.of('getPrefs').length, 2, reason: 'read again');
  });

  testWidgets('FEAT157 TC31 no switch before the setting is known', (
    tester,
  ) async {
    late = Completer();
    await open(tester);
    expect(find.byType(LockSwitch), findsNothing);
    expect(find.text('Could not load the setting'), findsNothing);
    late!.complete();
    await tester.pumpAndSettle();
    expect(find.byType(LockSwitch), findsOne);
  });

  testWidgets('FEAT157 TC31 no answer: told, and Try again', (tester) async {
    engine.missing.add('getPrefs');
    await open(tester);
    expect(find.text('Could not load the setting'), findsOne);
    expect(find.byType(LockSwitch), findsNothing);
    engine.missing.clear();
    await tap(tester, 'Try again');
    expect(isOn(tester), isTrue);
  });

  testWidgets('FEAT157 TC23 the page shows the lock on when the pause ends', (
    tester,
  ) async {
    engine.lockPausedUntil = now.add(const Duration(minutes: 1)).toUtc();
    await open(tester);
    expect(isOn(tester), isFalse);
    now = now.add(const Duration(minutes: 1));
    await tester.pump(const Duration(minutes: 1));
    await tester.pumpAndSettle();
    expect((isOn(tester), asked.length), (true, 0));
    expect(find.textContaining('Paused until'), findsNothing);
  });

  group('FEAT157 TC32 it fits, reads and can be touched:', () {
    setUpAll(loadFonts);
    for (final (width, letters) in [(412.0, 1.0), (360.0, 2.0)]) {
      for (final (name, steps) in [
        ('on', <String>[]),
        ('paused', <String>[]),
        ('off', <String>[]),
        ('the two cards', ['']),
        ('the pause', ['', 'Pause']),
        ('a wrong time', ['', 'Pause', '25']),
        ('before it is off', ['', 'Turn off']),
      ]) {
        testWidgets('TC32 $name, $width wide, letters $letters', (
          tester,
        ) async {
          final handle = tester.ensureSemantics();
          if (name == 'off') engine.lockOn = false;
          if (name == 'paused') {
            engine.lockPausedUntil = now.add(const Duration(days: 1)).toUtc();
          }
          await open(tester, width: width, letters: letters);
          for (final step in steps) {
            if (step == '') {
              await flip(tester);
            } else if (step == '25') {
              await tester.enterText(find.byType(TextField).first, step);
              await tester.pumpAndSettle();
            } else {
              await tap(tester, step);
            }
          }
          expect(tester.takeException(), isNull);
          await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
          await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
          expect(await tooPale(tester), isEmpty);
          if (steps.isEmpty) {
            expect(
              tester.getSemantics(lockSwitch().last),
              isSemantics(
                hasToggledState: true,
                isToggled: name == 'on',
                hasTapAction: true,
              ),
            );
          }
          if (steps.length > 1 && steps[1] == 'Pause') {
            expect(box('Hours'), findsOne);
            expect(box('Minutes'), findsOne);
          }
          handle.dispose();
        });
      }
    }
  });

  test('FEAT157 TC30 the end of a pause has 24 hours and, later, a day', () {
    final now = DateTime(2027, 1, 2, 9);
    expect(endWords(DateTime(2027, 1, 2, 16, 10), now), '16:10');
    expect(endWords(DateTime(2027, 1, 3), now), '3 Jan, 00:00');
    expect(endWords(DateTime(2027, 1, 3, 6, 5), now), '3 Jan, 06:05');
  });

  test('FEAT157 TC27 the length of a pause', () {
    expect(pauseMinutes('24', '0'), 1440);
    expect(pauseMinutes('24', '01'), isNull);
    expect(pauseMinutes('0', '0'), isNull);
    expect(pauseMinutes('', ''), isNull);
    expect(pauseMinutes('0', '1'), 1);
    expect(pauseMinutes('1', '60'), isNull);
  });
}
