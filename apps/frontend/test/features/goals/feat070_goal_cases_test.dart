// The cases of the spec FEAT-070 that had no test: a new start, hidden amounts, sizes.

import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../close_app.dart';
import 'feat060_goal_pages_test.dart' show child;
import 'feat060_goal_pages_test.dart' as pages show menu, spoken;
import 'goals_fake.dart';
import 'goals_host.dart';

/// A text of a card.
Finder inCard(String goal, String text) =>
    find.descendant(of: cardOf(goal), matching: find.textContaining(text));

void main() {
  setUpAll(loadFonts);

  testWidgets('FEAT070 TC13 an archived goal has no banner', (tester) async {
    final closed = education()..archived = true;
    await openGoals(tester, FakeGoals([closed]), height: 1500);
    await openGoal(tester, child);
    expect(find.text('Archived'), findsOne);
    expect(find.textContaining('missed'), findsNothing);
    expect(find.text('Jul 2026, Sep 2026, Oct 2026, Nov 2026'), findsNothing);
  });

  testWidgets('FEAT070 TC22 Try again shows the page with its values', (
    tester,
  ) async {
    final store = FakeGoals();
    await openGoals(tester, store, height: 1500);
    store.failReads = 1;
    await openGoal(tester, child);
    expect(find.text('Month by month'), findsNothing);
    await tapOn(tester, find.text('Try again'));
    expect(find.text('1 of 28 months completed'), findsOne);
    expect(
      find.textContaining('₹\u00a01,02,880', findRichText: true),
      findsWidgets,
    );
  });

  testWidgets('FEAT070 TC24 hidden amounts are dots on the page of a goal', (
    tester,
  ) async {
    final sound = tester.ensureSemantics();
    await openGoals(tester, FakeGoals(), height: 1500, hidden: true);
    await openGoal(tester, child);
    await tapOn(tester, find.textContaining('20 more months'));
    expect(
      find.textContaining('₹\u00a0••••', findRichText: true),
      findsWidgets,
    );
    expect(
      find.textContaining(RegExp(r'₹\u00a0\d'), findRichText: true),
      findsNothing,
    );
    expect(pages.spoken(r'₹\u00a0\d'), findsNothing);
    sound.dispose();
  });

  // An overflow fails a test by itself.
  for (final width in [320.0, 412.0]) {
    for (final letters in [1.0, 2.0]) {
      testWidgets(
        'FEAT070 TC25 28 months fit $width dp with letters x$letters',
        (tester) async {
          await openGoals(tester, FakeGoals(), width: width, letters: letters);
          await openGoal(tester, child);
          await tapOn(tester, find.textContaining('20 more months'));
          final page = tester
              .stateList<ScrollableState>(
                find.byWidgetPredicate(
                  (one) =>
                      one is Scrollable &&
                      one.axisDirection == AxisDirection.down,
                ),
              )
              .last
              .position;
          page.jumpTo(0);
          await tester.pumpAndSettle();
          while (true) {
            await expectLater(
              tester,
              meetsGuideline(androidTapTargetGuideline),
            );
            if (page.extentAfter == 0) break;
            page.jumpTo((page.pixels + 400).clamp(0, page.maxScrollExtent));
            await tester.pumpAndSettle();
          }
        },
      );
    }
  }

  testWidgets('FEAT070 TC30 a goal to come tells the month it starts in', (
    tester,
  ) async {
    final later = education()
      ..input = const GoalInput(
        name: child,
        start: GoalMonth.of(2027, 3),
        end: GoalMonth.of(2028, 10),
        monthly: 2500000,
      );
    await openGoals(tester, FakeGoals([later]), height: 1500);
    await openGoal(tester, child);
    expect(find.textContaining('starts in Mar 2027'), findsOne);
    expect(find.textContaining('months left'), findsNothing);
  });

  testWidgets('FEAT070 TC34 after a new start there is no Undo', (
    tester,
  ) async {
    final store = FakeGoals();
    await openGoals(tester, store);
    await openGoal(tester, child);
    await pages.menu(tester, 'Archive goal');
    await tester.pump(const Duration(seconds: 5));
    expect(find.text('Undo'), findsOne);
    await closeApp(tester);
    await openGoals(tester, store);
    expect(find.text('Undo'), findsNothing);
    expect(inCard(child, 'Archived'), findsOne);
    expect(store.writes.map((one) => one.$1), ['archive']);
  });

  testWidgets('FEAT070 TC37 a month before the goal was made shows no text', (
    tester,
  ) async {
    final late = ExampleGoal(
      'g1',
      education().input,
      made: const GoalMonth.of(2026, 10),
    );
    await openGoals(tester, FakeGoals([late]), height: 1500);
    await openGoal(tester, child);
    expect(find.textContaining('2 months missed'), findsWidgets);
    expect(find.textContaining('Oct 2026, Nov 2026'), findsOne);
    expect(find.textContaining('Jul 2026, '), findsNothing);
    expect(find.textContaining('\nless'), findsExactly(2));
  });
}
