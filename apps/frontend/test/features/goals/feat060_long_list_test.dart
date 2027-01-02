// A long list builds only the goals in sight, and keeps its place.
import 'package:app/core/router/app_router.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/presentation/widgets/goal_list.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'goals_fake.dart';
import 'goals_host.dart';

/// Cards of two heights: every third goal is closed.
FakeGoals _many(int count) => FakeGoals([
  for (var at = 0; at < count; at++)
    ExampleGoal(
      'g$at',
      GoalInput(
        name: 'Goal $at',
        start: const GoalMonth.of(2026, 7),
        end: const GoalMonth.of(2028, 10),
        monthly: 2500000,
      ),
    )..archived = at % 3 == 0,
]);

ScrollPosition _place(WidgetTester tester) => tester
    .stateList<ScrollableState>(
      find.byWidgetPredicate(
        (one) => one is Scrollable && one.axisDirection == AxisDirection.down,
      ),
    )
    .last
    .position;

void main() {
  setUpAll(loadFonts);

  testWidgets('FEAT060 TC56 of 1,000 goals only those in sight are built', (
    tester,
  ) async {
    await openGoals(tester, _many(1000));
    expect(find.text('GOALS (1000)'), findsOne);
    final built = find.byType(GoalCard, skipOffstage: false);
    expect(built.evaluate().length, inInclusiveRange(4, 12));
    await tester.fling(
      find.byType(GoalCard).first,
      const Offset(0, -500),
      9000,
    );
    await tester.pumpAndSettle();
    expect(_place(tester).pixels, greaterThan(2000));
    expect(built.evaluate().length, lessThan(14));
  });

  testWidgets('FEAT060 TC56 Back finds goal 120 of a long list again', (
    tester,
  ) async {
    await openGoals(tester, _many(200));
    final name = find.text('Goal 121');
    await tester.scrollUntilVisible(
      name,
      600,
      scrollable: find.byWidgetPredicate(
        (one) => one is Scrollable && one.axisDirection == AxisDirection.down,
      ),
    );
    await tester.pumpAndSettle();
    final before = tester.getTopLeft(name);
    await tester.tap(name);
    await tester.pumpAndSettle();
    expect(find.text('Month by month'), findsOne);
    await tester.tap(find.byTooltip('Back'));
    await tester.pumpAndSettle();
    expect(tester.getTopLeft(name), before);
    await tester.tap(find.text('↑ TOP'));
    await tester.pumpAndSettle();
    expect(_place(tester).pixels, 0);
  });

  testWidgets('FEAT060 TC56 a note above the list moves it by its own height', (
    tester,
  ) async {
    await openGoals(tester, _many(50));
    _place(tester).jumpTo(900);
    await tester.pumpAndSettle();
    final name = find.byType(GoalCard).first;
    final goal = tester.widget<GoalCard>(name).goal.name;
    final before = tester.getTopLeft(find.text(goal)).dy;
    stateOf(tester).read(frameProvider.notifier).synced(SyncStatus.failed);
    await tester.pumpAndSettle();
    final moved =
        tester.getTopLeft(find.text(goal, skipOffstage: false)).dy - before;
    expect(_place(tester).pixels, 900);
    _place(tester).jumpTo(0);
    await tester.pumpAndSettle();
    final note = tester.getTopLeft(find.byType(GoalCard).first).dy;
    await tester.tap(find.text('Dismiss'));
    await tester.pumpAndSettle();
    expect(moved, note - tester.getTopLeft(find.byType(GoalCard).first).dy);
  });
}
