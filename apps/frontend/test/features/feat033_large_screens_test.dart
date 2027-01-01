// traces: FEAT-033, FEAT-060, FEAT-070, FEAT-088, FEAT-095, FEAT-098
// The new pages on a turned phone, a tablet and an opened foldable: nothing is
// cut, and turning the phone keeps what is open and what was typed.
import 'package:app/features/goals/presentation/state/goals_place.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'goals/feat060_goal_pages_test.dart' as goals;
import 'goals/goals_fake.dart';
import 'goals/goals_host.dart' as tab;
import 'portfolio/feat098_payment_sheet_test.dart' as pay;
import 'portfolio/portfolio_examples.dart' as held;
import 'portfolio/portfolio_page.dart' as page;
import 'watchlist/move_host.dart' as move;

/// Width and height in dp: below 600, 600 to 840 and above 840 wide.
const screens = {
  'a turned phone': Size(915, 412),
  'a small turned phone': Size(640, 360),
  'a foldable': Size(673, 841),
  'a tablet': Size(800, 1280),
  'a turned tablet': Size(1280, 800),
};
const phone = Size(412, 915);

Future<void> turn(WidgetTester tester, Size size) async {
  tester.view.physicalSize = size;
  await tester.pumpAndSettle();
  expect(tester.takeException(), isNull, reason: 'something is cut at $size');
}

/// Walks down all of the page that is open.
Future<void> walk(WidgetTester tester) async {
  final areas = find.byWidgetPredicate(
    (one) => one is Scrollable && one.axisDirection == AxisDirection.down,
  );
  final position = tester.stateList<ScrollableState>(areas).last.position;
  for (var at = 0.0; ; at += 150) {
    position.jumpTo(at.clamp(0, position.maxScrollExtent));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    if (position.extentAfter == 0) return;
  }
}

/// What stands in the box now.
String textOf(WidgetTester tester, Finder box) =>
    tester.widget<EditableText>(box).controller.text;

/// Turns the phone to every screen and back; [same] looks each time.
Future<void> everywhere(
  WidgetTester tester,
  Future<void> Function() same,
) async {
  for (final size in [...screens.values, phone]) {
    await turn(tester, size);
    await same();
    await walk(tester);
  }
}

void main() {
  setUpAll(tab.loadFonts);

  for (final letters in [1.0, 2.0]) {
    testWidgets('FEAT060 TC37 the list turned, letters $letters', (
      tester,
    ) async {
      await tab.openGoals(tester, FakeGoals(), letters: letters);
      await everywhere(tester, () async {
        expect(find.text('GOALS (3)'), findsOne);
      });
    });

    testWidgets('FEAT060 TC31 TC37 the form keeps its values, $letters', (
      tester,
    ) async {
      await tab.openGoals(tester, FakeGoals(), letters: letters);
      await goals.newForm(tester);
      await tester.enterText(goals.typing('Goal name'), 'New car');
      await tester.enterText(goals.typing('Amount monthly'), '5000');
      await tester.pumpAndSettle();
      await everywhere(tester, () async {
        expect(textOf(tester, goals.typing('Goal name')), 'New car');
        expect(textOf(tester, goals.typing('Amount monthly')), '5,000');
      });
    });

    testWidgets('FEAT070 TC25 the page of a goal turned, letters $letters', (
      tester,
    ) async {
      await tab.openGoals(tester, FakeGoals(), letters: letters);
      await tab.openGoal(tester, goals.child);
      await everywhere(tester, () async {
        final place = tab.stateOf(tester).read(goalsPlaceProvider);
        expect((place.view, place.goalId), (GoalsView.goal, 'g1'));
      });
    });

    testWidgets('FEAT088 TC55 the holdings and a bond turned, $letters', (
      tester,
    ) async {
      await page.openPortfolio(tester, held.FakePortfolio(), letters: letters);
      await everywhere(tester, () async {
        expect(find.text('Holdings 5'), findsOneWidget);
      });
      final place = page.state(tester).read(portfolioPlaceProvider.notifier);
      place.openBond('h1');
      await everywhere(tester, () async {
        final now = page.state(tester).read(portfolioPlaceProvider);
        expect(now.bondId, 'h1');
      });
    });

    testWidgets('FEAT095 TC15 Payout Details turned, letters $letters', (
      tester,
    ) async {
      await page.openPortfolio(tester, held.FakePortfolio(), letters: letters);
      await page.openPayouts(tester);
      await everywhere(tester, () async {
        final now = page.state(tester).read(portfolioPlaceProvider);
        expect(now.tab, PortfolioTab.payouts);
      });
    });

    testWidgets('FEAT098 TC34 the payment keeps its amount, $letters', (
      tester,
    ) async {
      await pay.openCell(
        tester,
        held.FakePortfolio(),
        held.housing().company,
        'Dec 2026',
        letters: letters,
      );
      await pay.type(tester, 'e.g. 720', '720');
      await everywhere(tester, () async {
        expect(find.text('Edit Payment · Dec 2026'), findsOneWidget);
        expect(textOf(tester, find.byType(EditableText).first), '720');
      });
    });

    testWidgets('FEAT033 TC34 TC79 the Move keeps its values, $letters', (
      tester,
    ) async {
      await move.openMove(tester, move.FakeMoves(), letters: letters);
      await move.fill(tester);
      await everywhere(tester, () async {
        expect(
          tester
              .widget<TextField>(move.box('Invested Amount'))
              .controller!
              .text,
          '1,00,000',
        );
      });
      await move.tapMove(tester);
      await move.type(tester, 'Amount of 15 Jan 2026', '700');
      await move.leave(tester);
      await everywhere(tester, () async {
        expect(find.text('Did you get these payouts?'), findsOneWidget);
      });
      final first = move.box('Amount of 15 Jan 2026');
      await tester.scrollUntilVisible(
        first,
        -200,
        scrollable: find
            .descendant(
              of: find.byType(CustomScrollView),
              matching: find.byType(Scrollable),
            )
            .first,
      );
      expect(tester.widget<TextField>(first).controller!.text, '700');
    });
  }
}
