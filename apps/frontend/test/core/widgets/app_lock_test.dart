import 'dart:async';
import 'dart:math';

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

  group('FEAT157 a question and the answer of the engine cross', () {
    Future<void> tapUnlock(WidgetTester tester) async {
      await tester.tap(find.text('Unlock'));
      await tester.pump();
    }

    for (final on in [false, true]) {
      testWidgets('TC47 opened below the question, left, back, cancelled: '
          'never an empty page, lock ${on ? 'on' : 'off'}', (tester) async {
        answers = [];
        final slow = Completer<bool>();
        mayOpen = () => slow.future;
        await open(tester);
        final asking = waiting = Completer<bool>();
        await tapUnlock(tester);
        slow.complete(true);
        await tester.pumpAndSettle();
        expect(page, findsOneWidget);

        mayOpen = () async => !on;
        await leave(tester);
        expect(find.text('Unlock'), findsOneWidget);
        waiting = null;
        answers = [false];
        asking.complete(false);
        await tester.pumpAndSettle();
        expect((
          asked,
          page.evaluate().length,
          find.text('Unlock').evaluate().length,
        ), on ? (2, 0, 1) : (1, 1, 0));
      });
    }

    for (final open_ in [false, true]) {
      testWidgets('TC48 Unlock cancelled before the engine says '
          '${open_ ? 'off' : 'on'}: no second question', (tester) async {
        answers = [false];
        final slow = Completer<bool>();
        mayOpen = () => slow.future;
        await open(tester);
        await tapUnlock(tester);
        await tester.pumpAndSettle();
        slow.complete(open_);
        await tester.pumpAndSettle();
        expect((asked, page.evaluate().length), (1, open_ ? 1 : 0));
        answers = [true];
        if (!open_) await tapUnlock(tester);
        await tester.pumpAndSettle();
        expect(page, findsOneWidget);
      });
    }

    testWidgets('TC49 300 random runs: always the app or the lock page, '
        'never open without a yes, one question for each return', (
      tester,
    ) async {
      for (var run = 0; run < 300; run++) {
        final dice = Random(run), steps = <String>[];
        final looks = <Completer<bool>>[], questions = <Completer<bool>>[];
        var away_ = false, allowed = false;
        var wasAsked = false, twice = false;
        mayOpen = () {
          looks.add(Completer<bool>());
          return looks.last.future;
        };
        await tester.pumpWidget(
          MaterialApp(
            theme: appTheme,
            localizationsDelegates: AppLocalizations.localizationsDelegates,
            home: AppLock(
              unlock: (reason, {required tapped}) {
                if (reason != 'Confirm') {
                  twice |= wasAsked && !tapped;
                  wasAsked = true;
                }
                questions.add(Completer<bool>());
                return questions.last.future;
              },
              mayOpen: () => mayOpen!(),
              child: const Scaffold(body: TextField()),
            ),
          ),
        );
        await tester.pump();
        void check() {
          if (away_) return; // Nothing is drawn while the app is away.
          final why = 'run $run: $steps';
          final isOpen = page.evaluate().isNotEmpty;
          final button = find.text('Unlock').evaluate().isNotEmpty;
          final looking = looks.any((one) => !one.isCompleted);
          expect(isOpen && button, isFalse, reason: why);
          expect(isOpen || button || looking, isTrue, reason: why);
          expect(!isOpen || allowed, isTrue, reason: why);
          expect(twice, isFalse, reason: why);
        }

        for (var step = 0; step < 14; step++) {
          final waitingLooks = looks.where((one) => !one.isCompleted).toList();
          final open_ = questions.where((one) => !one.isCompleted).toList();
          final choice = dice.nextInt(6);
          final yes = dice.nextBool();
          if (choice == 0 && !away_) {
            steps.add('leave');
            away_ = true;
            if (page.evaluate().isNotEmpty) allowed = false;
            [
              AppLifecycleState.inactive,
              AppLifecycleState.hidden,
              AppLifecycleState.paused,
            ].forEach(tester.binding.handleAppLifecycleStateChanged);
          } else if (away_ && choice < 3) {
            steps.add('return');
            away_ = false;
            wasAsked = false;
            [
              AppLifecycleState.hidden,
              AppLifecycleState.inactive,
              AppLifecycleState.resumed,
            ].forEach(tester.binding.handleAppLifecycleStateChanged);
          } else if (choice == 3 && waitingLooks.isNotEmpty) {
            steps.add('engine ${yes ? 'open' : 'on'}');
            allowed |= yes;
            waitingLooks.last.complete(yes);
          } else if (choice == 4 && open_.isNotEmpty) {
            steps.add('phone ${yes ? 'yes' : 'no'}');
            allowed |= yes;
            open_.last.complete(yes);
          } else if (choice == 5 && !away_) {
            if (find.text('Unlock').evaluate().isNotEmpty) {
              steps.add('Unlock');
              await tester.tap(find.text('Unlock'));
            } else if (page.evaluate().isNotEmpty) {
              steps.add('prove');
              unawaited(AppLock.prove(tester.element(page), 'Confirm'));
            }
          }
          await tester.pump();
          await tester.pump();
          check();
        }
        // All is answered and the app is in front: no waiting page is left.
        if (away_) {
          away_ = false;
          wasAsked = false;
          [
            AppLifecycleState.hidden,
            AppLifecycleState.inactive,
            AppLifecycleState.resumed,
          ].forEach(tester.binding.handleAppLifecycleStateChanged);
        }
        for (var i = 0; i < 4; i++) {
          for (final one in [...questions, ...looks]) {
            if (!one.isCompleted) one.complete(false);
          }
          await tester.pump();
          await tester.pump();
        }
        steps.add('all answered with no');
        check();
        await tester.pumpWidget(const SizedBox());
      }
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
