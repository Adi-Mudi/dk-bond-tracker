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
  Future<bool> Function()? mayOpen;
  Completer<bool>? waiting;
  setUp(() {
    waiting = null;
    mayOpen = () async => false;
  });

  Future<bool> unlock(String reason, {required bool tapped}) async {
    asked++;
    taps.add(tapped);
    if (waiting != null) return waiting!.future;
    if (answers.isEmpty) throw PlatformException(code: 'broken');
    return answers.removeAt(0);
  }

  Future<void> open(WidgetTester tester, {double text = 1}) async {
    asked = 0;
    taps = [];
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
            mayOpen: () => mayOpen!(),
            child: pages!,
          ),
        ),
        home: const Scaffold(body: TextField()),
      ),
    );
    await tester.pumpAndSettle();
  }

  Future<void> leave(WidgetTester tester, {bool settle = true}) async {
    for (final s in [
      AppLifecycleState.inactive,
      AppLifecycleState.hidden,
      AppLifecycleState.paused,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(s);
    }
    for (final s in [
      AppLifecycleState.hidden,
      AppLifecycleState.inactive,
      AppLifecycleState.resumed,
    ]) {
      tester.binding.handleAppLifecycleStateChanged(s);
    }
    settle ? await tester.pumpAndSettle() : await tester.pump();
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
    await leave(tester);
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

  group('FEAT157 the setting of the lock', () {
    testWidgets('TC20 no page is seen and nobody is asked before it is known', (
      tester,
    ) async {
      answers = [true];
      final known = Completer<bool>();
      mayOpen = () => known.future;
      await open(tester);
      expect((asked, page.evaluate().length), (0, 0));
      expect(lock, findsOneWidget);
      known.complete(true);
      await tester.pumpAndSettle();
      expect((asked, page.evaluate().length), (0, 1));
    });

    for (final (name, broken) in <(String, Future<bool> Function())>[
      ('is damaged', () async => throw const FormatException('x')),
      ('has no engine', () => throw StateError('main.dart gives the engine')),
      ('says on', () async => false),
    ]) {
      testWidgets('TC21 a setting that $name is a lock', (tester) async {
        answers = [false];
        mayOpen = broken;
        await open(tester);
        expect((asked, page.evaluate().length), (1, 0));
      });
    }

    testWidgets('TC21 an engine that does not answer is a lock', (
      tester,
    ) async {
      answers = [true];
      final late = Completer<bool>();
      mayOpen = () => late.future;
      await open(tester);
      await tester.pump(AppLock.wait - const Duration(milliseconds: 200));
      expect((asked, page.evaluate().length), (0, 0));
      answers = [false];
      await tester.pump(const Duration(milliseconds: 200));
      await tester.pumpAndSettle();
      expect((asked, page.evaluate().length), (1, 0));
      late.complete(true); // too late: the lock has asked
      await tester.pumpAndSettle();
      expect(page, findsNothing);
    });

    testWidgets('TC21 Unlock works while the engine is still starting', (
      tester,
    ) async {
      answers = [true];
      mayOpen = () => Completer<bool>().future;
      await open(tester);
      await tester.tap(find.text('Unlock'));
      await tester.pumpAndSettle();
      expect(page, findsOneWidget);
      await tester.pump(AppLock.wait);
      expect(asked, 1);
    });

    testWidgets('TC22 each return asks for it again, covered until then', (
      tester,
    ) async {
      answers = [false];
      mayOpen = () async => true;
      await open(tester);
      await tester.enterText(page, 'my text');
      await leave(tester);
      expect((asked, page.evaluate().length), (0, 1));
      expect(find.text('my text'), findsOneWidget);

      final known = Completer<bool>();
      mayOpen = () => known.future;
      await leave(tester, settle: false);
      expect((page.evaluate().length, lock.evaluate().length), (0, 0));
      known.complete(false); // the pause is over
      await tester.pumpAndSettle();
      expect(
        (asked, page.evaluate().length, lock.evaluate().length),
        (1, 0, 1),
      );
    });

    testWidgets('TC22 the answer for an older return never opens the app', (
      tester,
    ) async {
      answers = [false];
      await open(tester);
      final old = Completer<bool>();
      mayOpen = () => old.future;
      await leave(tester, settle: false);
      mayOpen = () async => false;
      answers = [false];
      await leave(tester);
      old.complete(true);
      await tester.pumpAndSettle();
      expect(page, findsNothing);
    });

    testWidgets('TC23 a pause that ends in use does not interrupt', (
      tester,
    ) async {
      answers = [false];
      mayOpen = () async => true;
      await open(tester);
      mayOpen = () async => false;
      await tester.pump(const Duration(hours: 25));
      expect((asked, page.evaluate().length), (0, 1));
      await leave(tester);
      expect((asked, page.evaluate().length), (1, 0));
    });
  });

  group('FEAT157 the proof for a change of the lock', () {
    Future<bool> prove(WidgetTester tester) =>
        AppLock.prove(tester.element(page), 'Confirm');
    void state(WidgetTester tester, List<AppLifecycleState> states) =>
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

    testWidgets('TC24 only the yes of the phone is a yes', (tester) async {
      answers = [true, true, false];
      await open(tester);
      expect(await prove(tester), isTrue);
      expect(await prove(tester), isFalse);
      expect(await prove(tester), isFalse, reason: 'an error of the phone');
      expect((asked, taps.contains(true)), (4, false));
      expect(page, findsOneWidget);
    });

    testWidgets('TC24 two questions at once: the second is refused', (
      tester,
    ) async {
      answers = [true];
      await open(tester);
      waiting = Completer<bool>();
      final first = prove(tester);
      expect(await prove(tester), isFalse);
      waiting!.complete(true);
      expect((await first, asked), (true, 2));
    });

    testWidgets('TC25 the PIN page of an older Android covers the app, and its '
        'yes opens it without a second question', (tester) async {
      answers = [true];
      await open(tester);
      waiting = Completer<bool>();
      final proof = prove(tester);
      state(tester, away);
      state(tester, back);
      await tester.pump();
      expect(page, findsNothing);
      waiting!.complete(true);
      expect(await proof, isTrue);
      await tester.pumpAndSettle();
      expect((asked, page.evaluate().length), (2, 1));
    });

    for (final first in ['the no', 'the return']) {
      testWidgets('TC25 the app was left at the question: $first comes first', (
        tester,
      ) async {
        answers = [true];
        await open(tester);
        waiting = Completer<bool>();
        final proof = prove(tester), asking = waiting!;
        state(tester, away);
        if (first == 'the return') state(tester, back);
        waiting = null;
        answers = [false];
        asking.complete(false);
        expect(await proof, isFalse);
        if (first == 'the no') state(tester, back);
        await tester.pumpAndSettle();
        expect((asked, page.evaluate().length), (3, 0));
      });
    }

    testWidgets('TC25 the yes for a page that Android closed is no yes', (
      tester,
    ) async {
      answers = [true];
      await open(tester);
      final asking = waiting = Completer<bool>();
      final proof = prove(tester);
      waiting = null;
      answers = [false];
      await closeAndOpen(tester);
      asking.complete(true);
      expect(await proof, isFalse);
      await tester.pumpAndSettle();
      expect(page, findsNothing);
    });

    testWidgets('TC24 without the lock around the pages nothing is proved', (
      tester,
    ) async {
      await tester.pumpWidget(const SizedBox());
      expect(
        await AppLock.prove(tester.element(find.byType(SizedBox)), 'Confirm'),
        isFalse,
      );
    });
  });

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
