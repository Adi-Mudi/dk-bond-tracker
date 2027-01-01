// The cases of the spec FEAT-060 that had no test: a new start, a Sync that runs.

import 'package:app/core/router/app_router.dart';
import 'package:app/core/widgets/frame_state.dart';
import 'package:app/features/goals/presentation/widgets/goal_list.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../close_app.dart';
import 'feat060_goal_pages_test.dart' show box, child, family, fund, typing;
import 'feat060_goal_pages_test.dart' as pages show fill, newForm;
import 'goals_fake.dart';
import 'goals_host.dart';

/// A text of a card.
Finder inCard(String goal, String text) =>
    find.descendant(of: cardOf(goal), matching: find.textContaining(text));

void main() {
  setUpAll(loadFonts);

  testWidgets('FEAT060 TC13 months and target are told, not asked', (
    tester,
  ) async {
    await openGoals(tester, FakeGoals());
    await pages.newForm(tester);
    expect(find.text('Total months'), findsOne);
    expect(find.text('Target amount'), findsOne);
    for (final told in ['Total months', 'Target amount']) {
      expect(typing(told), findsNothing);
      expect(box(told), findsNothing);
    }
    await pages.fill(tester);
    expect(find.textContaining('12 (Jan 2027 to Dec 2027)'), findsOne);
    expect(find.textContaining('₹\u00a060,000'), findsOne);
  });

  testWidgets('FEAT060 TC30 while a Sync runs the cards keep their values', (
    tester,
  ) async {
    await openGoals(tester, FakeGoals());
    double turned() => tester
        .widget<RotationTransition>(
          find
              .ancestor(
                of: find.byIcon(Icons.sync),
                matching: find.byType(RotationTransition),
              )
              .first,
        )
        .turns
        .value;
    stateOf(tester).read(frameProvider.notifier).synced(SyncStatus.running);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 100));
    final was = turned();
    await tester.pump(const Duration(milliseconds: 100));
    expect(turned(), isNot(was));
    expect(find.byType(GoalCard), findsExactly(3));
    expect(inCard(child, '1,02,880'), findsOne);
    stateOf(tester).read(frameProvider.notifier).synced(SyncStatus.idle);
    await tester.pumpAndSettle();
  });

  testWidgets('FEAT060 TC42 the months left and the months on each card', (
    tester,
  ) async {
    await openGoals(tester, FakeGoals(), height: 1500);
    expect(inCard(child, '22 months left'), findsOne);
    expect(inCard(child, '4 months missed'), findsOne);
    expect(inCard(family, '12 months left'), findsOne);
    expect(inCard(family, '1/14 months ✓'), findsOne);
    for (final none in ['left', 'missed', '✓']) {
      expect(inCard(fund, none), findsNothing, reason: none);
    }
  });

  testWidgets('FEAT060 TC46 after a new start the started form is empty', (
    tester,
  ) async {
    final store = FakeGoals();
    await openGoals(tester, store);
    await pages.newForm(tester);
    await tester.enterText(typing('Goal name'), 'Boat');
    await tester.pumpAndSettle();
    await closeApp(tester);
    await openGoals(tester, store);
    expect(find.byType(GoalCard), findsExactly(3));
    expect(find.text('FORM (0)'), findsOne);
    await pages.newForm(tester);
    expect(find.text('Boat'), findsNothing);
    expect(store.writes, isEmpty);
  });
}
