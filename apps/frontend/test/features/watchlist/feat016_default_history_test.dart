import 'dart:ui' show Tristate;

import 'package:app/features/watchlist/presentation/widgets/default_history.dart';
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;
import 'feat009_large_letters_test.dart' show Android14Letters, loadFonts;
import 'feat009_risk_test.dart' show box;

const help =
    'Later, the app will check if this company ever missed a payment on any of its bonds.';
const texts = ['Default History', 'COMING SOON', 'Not checked yet', help];
final history = find.byType(DefaultHistory);

Finder inHistory(String text) =>
    find.descendant(of: history, matching: find.text(text));

void expectSwitchedOff() {
  for (final text in texts) {
    expect(inHistory(text), findsOne, reason: text);
  }
}

void main() {
  late FakeEngine engine;
  setUp(
    () => engine = FakeEngine(
      (_) async => ok({
        ...answer(found),
        'rating': 'D',
        'agency': 'crisil',
        'secured': false,
      }),
    ),
  );

  testWidgets('FEAT-016 TC-1: the same before and after Fetch, in its place', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    expectSwitchedOff();
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expectSwitchedOff();
    final place = tester.getRect(history);
    expect(
      place.top,
      greaterThan(tester.getRect(box('Interest Credit Day')).bottom),
    );
    expect(place.bottom, lessThan(tester.getRect(find.text('Unsecured')).top));
  });

  testWidgets('FEAT-016 TC-2: nothing can be typed or tapped', (tester) async {
    await openAddForm(tester, engine);
    await tester.ensureVisible(history);
    await tester.pumpAndSettle();
    for (final part in [EditableText, InkWell, GestureDetector, Focus]) {
      expect(
        find.descendant(of: history, matching: find.byType(part)),
        findsNothing,
        reason: '$part',
      );
    }
    for (final text in texts) {
      await tester.tap(inHistory(text));
      await tester.longPress(inHistory(text));
      await tester.pumpAndSettle();
    }
    expect(find.text('Copy'), findsNothing);
    expect(tester.testTextInput.isVisible, isFalse);
    expect(engine.seen, isEmpty);
    expectSwitchedOff();
  });

  testWidgets('FEAT-016 TC-3: a screen reader hears it once, switched off', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await openAddForm(tester, engine);
    await tester.ensureVisible(history);
    await tester.pumpAndSettle();
    final read = [
      for (final node in tester.semantics.simulatedAccessibilityTraversal())
        if (texts.first.allMatches(node.label).isNotEmpty) node,
    ];
    expect(read.single.label, texts.join('\n'));
    expect(read.single.flagsCollection.isEnabled, Tristate.isFalse);
    expect(
      read.single.getSemanticsData().hasAction(SemanticsAction.tap),
      isFalse,
    );
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    handle.dispose();
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    for (final (at, (width, letters)) in const [
      (320.0, TextScaler.linear(2)),
      (320.0, Android14Letters()),
      (320.0, TextScaler.noScaling),
      (360.0, TextScaler.linear(1.3)),
    ].indexed) {
      testWidgets(
        'FEAT-016 TC-4 ${'abcd'[at]}: all fits at $width dp, $letters',
        (tester) async {
          tester.view.physicalSize = Size(width, 915);
          tester.view.devicePixelRatio = 1;
          addTearDown(tester.view.reset);
          await openAddForm(tester, engine, letters: letters);
          expect(tester.takeException(), isNull);
          final place = tester.getRect(history);
          for (final text in texts) {
            final one = tester.getRect(inHistory(text));
            expect(place.expandToInclude(one), place, reason: text);
          }
        },
      );
    }
  });
}
