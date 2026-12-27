@Tags(['feat009'])
library;

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/presentation/widgets/fetch_button.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show
        FakeEngine,
        answer,
        clear,
        company,
        fetch,
        fetchIsin,
        found,
        isinField,
        isinInput,
        noAnswer,
        ok,
        openAddForm,
        problem,
        retry;
import 'feat009_large_letters_test.dart' show loadFonts;

const over = 'Bond websites down. Tap Fetch again.';
String waits(int left) =>
    'Bond websites down. Tap Fetch again in $left '
    '${left == 1 ? 'second' : 'seconds'}.';

Finder get ring => find.descendant(
  of: find.byType(FetchButton),
  matching: find.byType(CircularProgressIndicator),
);
Finder number(int left) =>
    find.descendant(of: find.byType(FetchButton), matching: find.text('$left'));

void main() {
  setUpAll(loadFonts);

  late FakeEngine engine;
  setUp(() => engine = FakeEngine((_) async => problem(502, 'fetchFailed')));

  bool canFetch(WidgetTester tester) =>
      tester.widget<FilledButton>(fetch).onPressed != null;

  Future<void> fail(
    WidgetTester tester, {
    DateTime Function()? now,
    TextScaler? letters,
    bool? still,
  }) async {
    await openAddForm(tester, engine, now: now, letters: letters, still: still);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
  }

  testWidgets('FEAT009 XC23 TC176 no answer counts 60 seconds down', (
    tester,
  ) async {
    await fail(tester);
    expect(find.text('No answer'), findsOne);
    expect(retry, findsNothing);
    for (final left in [60, 59, 45, 2, 1]) {
      final shown = tester.widget<CircularProgressIndicator>(ring).value!;
      final before = (shown * 60).round();
      await tester.pump(Duration(seconds: before - left));
      expect(find.text(waits(left)), findsOne);
      expect(number(left), findsOne);
      expect(
        tester.widget<CircularProgressIndicator>(ring).value,
        closeTo(left / 60, 0.0001),
      );
      expect(canFetch(tester), isFalse);
    }
    await tester.pump(const Duration(seconds: 1));
    expect(find.text(over), findsOne);
    expect(find.text('No answer'), findsOne);
    expect(ring, findsNothing);
    expect(retry, findsNothing);
    engine.reply = (_) async => ok(answer(found));
    await tester.tap(fetch);
    await tester.pumpAndSettle();
    expect(engine.lookups, 2);
    expect(find.text('Found'), findsOne);
  });

  testWidgets(
    'FEAT009 AC7 TC177 a website that asks for a pause has the ring',
    (tester) async {
      engine.reply = (_) async => problem(429, 'rateLimited', wait: 5);
      await fail(tester);
      expect(number(5), findsOne);
      expect(tester.widget<CircularProgressIndicator>(ring).value, 1);
      await tester.pump(const Duration(seconds: 4));
      expect(number(1), findsOne);
      expect(
        find.text('A bond website asked us to wait. Try again in 1 second.'),
        findsOne,
      );
      await tester.pump(const Duration(seconds: 1));
      expect(find.textContaining('asked us to wait'), findsNothing);
      expect(canFetch(tester), isTrue);
    },
  );

  for (final (name, connected, reply, again) in [
    ('Offline', false, () => ok(answer(found)), true),
    ('App error', true, () => problem(500, 'internalError'), true),
    ('Not Found', true, () => ok(answer(found, known: false)), false),
    (
      'old data',
      true,
      () => ok({
        ...answer(found),
        'staleData': true,
        'olderFacts': ['maturityDate'],
      }),
      false,
    ),
  ]) {
    testWidgets('FEAT009 XC23 TC178 $name has no countdown', (tester) async {
      engine.reply = (_) async => reply();
      await openAddForm(tester, engine, connected: () async => connected);
      await fetchIsin(tester, found);
      await tester.pumpAndSettle();
      expect(ring, findsNothing);
      expect(canFetch(tester), isTrue);
      expect(retry, again ? findsOne : findsNothing);
    });
  }

  testWidgets('FEAT009 XC23 TC179 the number is right after the background', (
    tester,
  ) async {
    var asleep = Duration.zero;
    await fail(tester, now: () => tester.binding.clock.now().add(asleep));
    asleep = const Duration(seconds: 40);
    await tester.pump(const Duration(seconds: 1));
    expect(find.text(waits(19)), findsOne);
    expect(number(19), findsOne);
    asleep = const Duration(minutes: 5);
    await tester.pump(const Duration(seconds: 1));
    expect(find.text(over), findsOne);
    expect(canFetch(tester), isTrue);
  });

  testWidgets('FEAT009 XC23 TC179 a clock set back adds no waiting', (
    tester,
  ) async {
    var moved = Duration.zero;
    await fail(tester, now: () => tester.binding.clock.now().add(moved));
    moved = const Duration(hours: -1);
    await tester.pump(const Duration(seconds: 1));
    expect(number(59), findsOne);
    await tester.pump(const Duration(seconds: 59));
    expect(canFetch(tester), isTrue);
  });

  testWidgets('FEAT009 XC23 TC180 nothing the owner types ends the wait', (
    tester,
  ) async {
    engine.reply = (_) async => ok(answer(found));
    await fail(tester);
    expect(company, findsOne);
    engine.reply = (_) async => problem(502, 'fetchFailed');
    await tester.tap(fetch);
    await tester.pumpAndSettle();
    expect(company, findsOne);
    await tester.tap(clear);
    await tester.pump(const Duration(seconds: 1));
    expect(company, findsNothing);
    expect(find.text(waits(59)), findsOne);
    await tester.enterText(isinField, 'INE0I5X07125');
    await tester.pump(const Duration(seconds: 1));
    expect(number(58), findsOne);
    expect(canFetch(tester), isFalse);
    await tester.showKeyboard(isinInput);
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pump();
    expect(engine.lookups, 2);
    await tester.pump(const Duration(seconds: 58));
    expect(find.text(over), findsOne);
    await tester.enterText(isinField, found);
    await tester.pump();
    expect(find.text(over), findsNothing);
    expect(find.text('No answer'), findsNothing);
  });

  testWidgets('FEAT009 XC23 TC181 reduced motion shows the number only', (
    tester,
  ) async {
    await fail(tester, still: true);
    expect(number(60), findsOne);
    expect(ring, findsNothing);
    await tester.pump(const Duration(seconds: 1));
    expect(number(59), findsOne);
  });

  testWidgets('FEAT009 XC23 TC182 the sentence is announced twice', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await fail(tester);
    bool live(String text) => tester
        .getSemantics(find.text(text))
        .getSemanticsData()
        .flagsCollection
        .isLiveRegion;
    expect(live(noAnswer), isTrue);
    for (final left in [59, 58, 1]) {
      final gone = left == 1 ? 57 : 1;
      await tester.pump(Duration(seconds: gone));
      expect(live(waits(left)), isFalse, reason: '$left');
      expect(find.bySemanticsLabel('$left'), findsNothing);
      expect(find.bySemanticsLabel('Fetch'), findsOne);
    }
    await tester.pump(const Duration(seconds: 1));
    expect(live(over), isTrue);
    handle.dispose();
  });

  for (final (width, scale) in [(412.0, 1.0), (412.0, 2.0), (320.0, 2.0)]) {
    testWidgets(
      'FEAT009 XC23 TC183 same button at $width dp, letters x$scale',
      (tester) async {
        tester.view.physicalSize = Size(width, 900);
        tester.view.devicePixelRatio = 1;
        addTearDown(tester.view.reset);
        engine.reply = (_) async => ok(answer(found));
        await fail(tester, letters: TextScaler.linear(scale));
        final before = tester.getRect(fetch);
        final field = tester.getRect(find.byType(TextField).first);
        engine.reply = (_) async => problem(502, 'fetchFailed');
        await tester.tap(fetch);
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
        final box = tester.getRect(fetch);
        expect(box.size, before.size);
        expect(box.overlaps(field), isFalse);
        final circle = tester.getRect(ring);
        expect(circle.size, const Size.square(AppSize.ring));
        expect(box.contains(circle.topLeft), isTrue);
        expect(box.contains(circle.bottomRight), isTrue);
        final digits = tester.getRect(number(60));
        expect(digits.width, lessThanOrEqualTo(AppSize.ring));
      },
    );
  }
}
