import 'dart:async';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_lock.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late List<bool> answers;
  late int asked;
  late List<bool> taps;
  late DateTime clock;
  Completer<bool>? waiting;
  setUp(() => waiting = null);

  Future<bool> unlock(String reason, {required bool tapped}) async {
    asked++;
    taps.add(tapped);
    if (waiting != null) return waiting!.future;
    if (answers.isEmpty) throw PlatformException(code: 'broken');
    return answers.removeAt(0);
  }

  Future<void> open(
    WidgetTester tester, {
    Duration timeout = Duration.zero,
    double text = 1,
  }) async {
    asked = 0;
    taps = [];
    clock = DateTime(2026, 12, 21, 10);
    await tester.pumpWidget(
      MaterialApp(
        theme: appTheme,
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        builder: (context, pages) => MediaQuery(
          data: MediaQuery.of(context)
              .copyWith(textScaler: TextScaler.linear(text)),
          child: AppLock(
            unlock: unlock,
            timeout: timeout,
            now: () => clock,
            child: pages!,
          ),
        ),
        home: const Scaffold(body: TextField()),
      ),
    );
    await tester.pumpAndSettle();
  }

  Future<void> leave(WidgetTester tester, Duration away) async {
    for (final s in [
      AppLifecycleState.inactive,
      AppLifecycleState.hidden,
      AppLifecycleState.paused,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(s);
    }
    clock = clock.add(away);
    for (final s in [
      AppLifecycleState.hidden,
      AppLifecycleState.inactive,
      AppLifecycleState.resumed,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(s);
    }
    await tester.pumpAndSettle();
  }

  Future<void> closeAndOpen(WidgetTester tester) async {
    for (final state in [
      AppLifecycleState.inactive,
      AppLifecycleState.hidden,
      AppLifecycleState.paused,
      AppLifecycleState.detached,
      AppLifecycleState.resumed,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(state);
    }
    await tester.pumpAndSettle();
  }

  final page = find.byType(TextField), lock = find.byType(LockPage);

  testWidgets('the pages stay hidden until the phone says yes', (tester) async {
    answers = [false, true];
    await open(tester);
    expect((asked, page.evaluate().length), (1, 0));
    expect(find.text('Unlock to view your bonds'), findsOneWidget);
    await tester.tap(find.text('Unlock'));
    await tester.pumpAndSettle();
    expect((asked, lock.evaluate().length), (2, 0));
    expect(taps, [false, true]);
    expect(page, findsOneWidget);
  });

  testWidgets('an error of the phone never opens the app', (tester) async {
    answers = [];
    await open(tester);
    expect(lock, findsOneWidget);
    expect(page, findsNothing);
  });

  testWidgets('leaving locks at once and keeps typed text', (tester) async {
    answers = [true, false, true];
    await open(tester);
    await tester.enterText(page, 'my text');
    await leave(tester, Duration.zero);
    expect((asked, page.evaluate().length), (2, 0));
    await tester.tap(find.text('Unlock'));
    await tester.pumpAndSettle();
    expect(find.text('my text'), findsOneWidget);
  });

  testWidgets(
    'FEAT009 XC43 TC174 a page closed by Android asks again when it opens',
    (tester) async {
      answers = [true, false];
      await open(tester);
      expect(lock, findsNothing);
      await closeAndOpen(tester);
      expect((asked, lock.evaluate().length), (2, 1));
    },
  );

  testWidgets(
    'FEAT009 XC43 TC174 a page closed below the unlock window asks again',
    (tester) async {
      answers = [true];
      waiting = Completer<bool>();
      await open(tester);
      expect((asked, lock.evaluate().length), (1, 1));
      waiting = null;
      await closeAndOpen(tester);
      expect((asked, lock.evaluate().length), (2, 0));
    },
  );

  testWidgets(
    'FEAT009 XC43 TC174 the yes of an old question never opens the app',
    (tester) async {
      answers = [];
      final old = waiting = Completer<bool>();
      await open(tester);
      final next = waiting = Completer<bool>();
      await closeAndOpen(tester);
      old.complete(true);
      await tester.pumpAndSettle();
      expect((asked, lock.evaluate().length), (2, 1));
      next.complete(true);
      await tester.pumpAndSettle();
      expect(lock, findsNothing);
    },
  );

  testWidgets('the unlock window itself does not ask again', (tester) async {
    answers = [false, true];
    await open(tester);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pumpAndSettle();
    expect(asked, 1);
  });

  testWidgets(
    'a longer time locks only after it, or when the clock went back',
    (tester) async {
      answers = [true, false];
      const minute = Duration(minutes: 1);
      await open(tester, timeout: minute);
      await leave(tester, const Duration(seconds: 59));
      expect(page, findsOneWidget);
      await leave(tester, minute);
      expect(page, findsNothing);
      answers = [true, false];
      await tester.tap(find.text('Unlock'));
      await tester.pumpAndSettle();
      await leave(tester, -const Duration(hours: 1));
      expect(page, findsNothing);
    },
  );

  testWidgets('Back on the lock page leaves the app', (tester) async {
    final calls = <String>[];
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      SystemChannels.platform,
      (call) async {
        calls.add(call.method);
        return null;
      },
    );
    answers = [false];
    await open(tester);
    await tester.binding.handlePopRoute();
    expect(calls, contains('SystemNavigator.pop'));
  });

  testWidgets('sizes, touch, names, contrast and large text', (tester) async {
    final handle = tester.ensureSemantics();
    double gap(String above, String below) =>
        tester.getTopLeft(find.text(below)).dy -
        tester.getBottomLeft(find.text(above)).dy;
    answers = [false, false];
    await open(tester);
    // 12 between, 4 inside the pill and 1 for its border.
    expect(gap('DK Bond Alert', 'App locked'), 17);
    expect(gap('App locked', 'Unlock to view your bonds'), 17);
    expect(tester.getSize(find.byType(FilledButton)).height, 48);
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await open(tester, text: 2);
    expect(tester.takeException(), isNull);
    handle.dispose();
  });
}
