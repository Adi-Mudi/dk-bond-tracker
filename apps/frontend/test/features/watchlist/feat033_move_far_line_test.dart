// traces: FEAT-033
// The list of old payouts with more lines than the screen holds: a wrong line
// far away from the button is brought to the screen.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'move_host.dart';

/// Scrolls the list of old payouts.
ScrollPosition listOf(WidgetTester tester) => tester
    .state<ScrollableState>(
      find
          .descendant(
            of: find.byType(CustomScrollView),
            matching: find.byType(Scrollable),
          )
          .first,
    )
    .position;

/// Goes down in small steps until [what] is built.
Future<void> goDownTo(WidgetTester tester, Finder what) async {
  final list = listOf(tester)..jumpTo(0);
  await tester.pumpAndSettle();
  while (what.evaluate().isEmpty) {
    expect(list.extentAfter, greaterThan(0), reason: '$what is not there');
    list.jumpTo((list.pixels + 300).clamp(0, list.maxScrollExtent));
    await tester.pumpAndSettle();
  }
}

/// To the button, which only the end of the list holds.
Future<void> tapYes(WidgetTester tester) async {
  final list = listOf(tester);
  while (list.extentAfter > 0) {
    list.jumpTo(list.maxScrollExtent);
    await tester.pumpAndSettle();
  }
  await tester.tap(find.byType(FilledButton).last);
  await tester.pumpAndSettle();
}

bool hasCursor(WidgetTester tester, Finder box) =>
    box.evaluate().isNotEmpty &&
    tester.widget<TextField>(box).focusNode!.hasFocus;

void main() {
  setUpAll(loadFonts);

  // 120 payouts since January 2017.
  final since2017 = DateTime.utc(2017, 1, 10);

  for (final (place, month) in [
    ('in the middle', 'Jun 2021'),
    ('just above the end', 'Mar 2026'),
    ('near the start', 'Mar 2017'),
  ]) {
    testWidgets('FEAT033 TC31 a wrong line $place of 120 gets the cursor', (
      tester,
    ) async {
      final moves = FakeMoves();
      final ways = await openMove(tester, moves);
      await fill(tester, on: since2017);
      await tapMove(tester);
      final wrong = box('Amount of 15 $month');
      await goDownTo(tester, wrong);
      await type(tester, 'Amount of 15 $month', '0');
      await leave(tester);

      await tapYes(tester);

      expect(moves.sent, isEmpty);
      expect(ways.moved, 0);
      expect(hasCursor(tester, wrong), isTrue);
      final seen = tester.getRect(find.byType(CustomScrollView));
      expect(seen.contains(tester.getCenter(wrong)), isTrue);
    });
  }

  testWidgets('FEAT033 TC31 the first of two wrong lines gets the cursor', (
    tester,
  ) async {
    final moves = FakeMoves();
    await openMove(tester, moves);
    await fill(tester, on: since2017);
    await tapMove(tester);
    for (final month in ['Jun 2024', 'Jun 2019']) {
      await goDownTo(tester, box('Amount of 15 $month'));
      await type(tester, 'Amount of 15 $month', '0');
      await leave(tester);
    }
    await tapYes(tester);
    expect(hasCursor(tester, box('Amount of 15 Jun 2019')), isTrue);

    await type(tester, 'Amount of 15 Jun 2019', '700');
    await leave(tester);
    await tapYes(tester);
    expect(hasCursor(tester, box('Amount of 15 Jun 2024')), isTrue);
    expect(moves.sent, isEmpty);

    await type(tester, 'Amount of 15 Jun 2024', '700');
    await leave(tester);
    await tapYes(tester);
    expect(moves.sent, hasLength(1));
  });
}
