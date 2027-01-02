// traces: FEAT-033, FEAT-060, FEAT-070, FEAT-088, FEAT-095, FEAT-098, FEAT-157
// The journeys of Portfolio and Goals in the whole app with its own engine.
// journeys_test.dart starts them as parts 8 to 11. The bond gets into the
// Portfolio as the owner does it: Details, Move to Portfolio, the old payouts.
import 'dart:io';

import 'package:app/core/utils/state.dart';
import 'package:app/features/settings/data/repositories/app_lock_store.dart';
import 'package:app/features/settings/presentation/widgets/lock_parts.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'journeys_test.dart';

const newGoal = 'House by the sea';
const neverSaved = 'Typed and never saved';
const boughtBond = 'EXAMPLE BANK LIMITED';
const olderGoal = 'Goal of the older app';
const olderBond = 'EXAMPLE ROADS LIMITED';

/// 10.04 percent a year of one bond of ₹ 10,00,000: half a year after TDS.
const halfYear = '₹\u00a045,180';

Finder named(String label) => find.byWidgetPredicate(
  (one) => one is Semantics && one.properties.label == label,
);

Finder typing(String label) =>
    find.descendant(of: named(label), matching: find.byType(EditableText));

String textIn(WidgetTester tester, Finder box) =>
    tester.widget<EditableText>(box).controller.text;

/// What the line says, also when only a part of it is [text].
Finder saying(String text) => find.textContaining(text, findRichText: true);

/// Opens a page of the bottom menu. When a window closes, the Navigator catches
/// every touch until the next picture, so the tab is there but not yet to touch.
Future<void> openTab(WidgetTester tester, String name) async {
  final tab = find.text(name).last;
  await until(tester, tab.hitTestable());
  await tester.tap(tab);
  await rest(tester);
}

/// Closes the keyboard. While it is open the bottom menu is hidden
/// (FEAT-009 XC-24), so nobody can leave the page by the menu.
Future<void> closeKeyboard(WidgetTester tester) async {
  FocusManager.instance.primaryFocus?.unfocus();
  await until(tester, find.text('Watchlist'));
  await rest(tester);
}

Future<void> choose(WidgetTester tester, String label, String value) async {
  await tapOn(tester, named(label));
  final list = find.byType(ListView).last;
  final choice = find.descendant(of: list, matching: find.text(value));
  for (
    var turn = 0;
    turn < 30 && choice.hitTestable().evaluate().isEmpty;
    turn++
  ) {
    await tester.drag(list, const Offset(0, -150));
    await rest(tester);
  }
  await tester.tap(choice);
  await rest(tester);
}

/// Goes down the page until [what] can be touched.
Future<void> downTo(WidgetTester tester, Finder what) async {
  await tester.scrollUntilVisible(
    what,
    200,
    scrollable: find
        .byWidgetPredicate(
          (one) => one is Scrollable && one.axisDirection == AxisDirection.down,
        )
        .hitTestable()
        .last,
  );
  await rest(tester);
}

/// Turns the phone. Without Android only the window changes its shape.
Future<void> turn(WidgetTester tester, {required bool wide}) async {
  if (Platform.isAndroid) {
    await SystemChrome.setPreferredOrientations([
      wide ? DeviceOrientation.landscapeLeft : DeviceOrientation.portraitUp,
    ]);
  } else {
    final Size(:longestSide, :shortestSide) = tester.view.physicalSize;
    tester.view.physicalSize = wide
        ? Size(longestSide, shortestSide)
        : Size(shortestSide, longestSide);
  }
  final clock = Stopwatch()..start();
  while ((tester.view.physicalSize.aspectRatio > 1) != wide) {
    expect(clock.elapsed, lessThan(const Duration(seconds: 30)));
    await tester.pump(const Duration(milliseconds: 100));
  }
  await rest(tester);
  expect(tester.takeException(), isNull);
}

final moveButton = find.widgetWithText(FilledButton, 'Move to Portfolio');
final payoutTicks = find.byWidgetPredicate(
  (one) =>
      one is Semantics &&
      (one.properties.label?.startsWith('Received on ') ?? false),
);

/// Types [day] into the calendar of the form.
Future<void> chooseDay(WidgetTester tester, DateTime day) async {
  await tapOn(
    tester,
    find.byWidgetPredicate(
      (one) =>
          one is Semantics &&
          one.properties.label == 'Purchase Date' &&
          (one.properties.button ?? false),
    ),
  );
  await tapOn(tester, find.byTooltip('Switch to input'));
  await type(
    tester,
    find.descendant(
      of: find.byType(DatePickerDialog),
      matching: find.byType(EditableText),
    ),
    '${day.month}/${day.day}/${day.year}',
  );
  await tapText(tester, 'OK');
  await until(tester, find.byType(DatePickerDialog), gone: true);
}

/// How many bonds the Watchlist holds: more after the update of an older app.
Future<int> countWatched(WidgetTester tester) async {
  final all = find.textContaining(RegExp(r'^All \d+$'));
  await until(tester, all);
  return int.parse(tester.widget<Text>(all).data!.split(' ').last);
}

/// Moves [third], bought 14 months ago, with every old payout but the newest.
Future<void> moveBond(WidgetTester tester) async {
  await reach(tester, find.text(boughtBond));
  await tapOn(tester, find.text(boughtBond).first);
  await tapOn(tester, moveButton);
  await see(tester, 'YOUR PURCHASE');
  await type(tester, typing('Purchased Quantity'), '1');
  await type(tester, typing('Invested Amount'), '90000');
  await type(tester, typing('Demat / Broker Ref'), 'Grip');
  await closeKeyboard(tester);
  final now = DateTime.now();
  await chooseDay(tester, DateTime.utc(now.year, now.month - 14));
  await tapOn(tester, moveButton);
  await see(tester, 'Did you get these payouts?');
  expect(payoutTicks.evaluate().length, greaterThanOrEqualTo(2));
  await tapOn(tester, payoutTicks.last);
  await see(tester, 'Stays Due');
  await tapOn(tester, saying('Move with '));
  await see(tester, 'Moved to Portfolio');
}

/// Opens the page of [company] from the list of the bought bonds.
Future<void> openBought(WidgetTester tester, String company) async {
  await openTab(tester, 'Portfolio');
  await tapText(tester, company);
  await see(tester, 'Sync this bond');
}

/// Opens the sheet of the payout that has not come yet.
Future<void> openDue(WidgetTester tester) async {
  await downTo(tester, find.text('Enter payment'));
  await tapText(tester, 'Enter payment');
  await until(tester, find.textContaining('Edit Payment · '));
}

/// Opens a payout of next year that is still to come, from Payout Details.
Future<void> openScheduled(WidgetTester tester) async {
  final chip = find.textContaining(RegExp('^Scheduled ')).first;
  await until(tester, chip);
  await Scrollable.ensureVisible(tester.element(chip), alignment: 0.5);
  await rest(tester);
  final table = find
      .byWidgetPredicate(
        (one) => one is Scrollable && one.axisDirection == AxisDirection.right,
      )
      .last;
  // The names of the bonds stay on top of the first columns.
  final box = tester.getRect(table);
  for (var turn = 0; turn < 30; turn++) {
    final at = tester.getCenter(chip).dx;
    if (at > box.left + 230 && at < box.right - 30) break;
    await tester.drag(table, Offset(at > box.center.dx ? -60 : 60, 0));
    await rest(tester);
  }
  await tester.tap(chip);
  await until(tester, find.textContaining('Expected payout · '));
}

/// Part 8: after the parts before, one bond at Grip is on the Watchlist.
void portfolioAndGoals() {
  testWidgets('FEAT060 TC19 a goal is made in the whole app', (tester) async {
    websites();
    await openWatchlist(tester);
    await openTab(tester, 'Goals');
    await tapText(tester, 'FORM (0)');
    await tapText(tester, 'Save goal');
    await until(tester, saying('4 details still needed'));
    await type(tester, typing('Goal name'), newGoal);
    final year = DateTime.now().year;
    await choose(tester, 'Start date, month', 'Jan');
    await choose(tester, 'Start date, year', '$year');
    await choose(tester, 'End date, month', 'Dec');
    await choose(tester, 'End date, year', '${year + 2}');
    await type(tester, typing('Amount monthly'), '25000');
    await turn(tester, wide: true);
    expect(textIn(tester, typing('Goal name')), newGoal);
    expect(textIn(tester, typing('Amount monthly')), '25,000');
    await turn(tester, wide: false);
    await tapText(tester, 'Save goal');
    await until(tester, find.text('Save goal'), gone: true);
    await see(tester, newGoal);
  });

  testWidgets('FEAT033 TC63 a bond is moved to the Portfolio', (tester) async {
    await openWatchlist(tester);
    final before = await countWatched(tester);
    await moveBond(tester);
    await see(tester, boughtBond);
    await see(tester, 'Payout Details');
    await openTab(tester, 'Watchlist');
    await see(tester, 'All ${before - 1}');
    await until(tester, find.text(boughtBond), gone: true);
  });

  testWidgets('FEAT088 TC58 a bought bond, its page and its goal', (
    tester,
  ) async {
    await openWatchlist(tester);
    await openBought(tester, boughtBond);
    await tapText(tester, 'Attach to goal…');
    await see(tester, newGoal);
    await tapOn(tester, find.text(newGoal).last);
    await see(tester, 'Link to goal');
    await tapOn(tester, find.text('Link to goal').last);
    await see(tester, 'Linked to goal');
    await see(tester, newGoal);
    await turn(tester, wide: true);
    expect(find.text('Sync this bond'), findsOne);
    await turn(tester, wide: false);
    await tapText(tester, newGoal);
    await see(tester, 'Month by month');
    await downTo(tester, find.text(boughtBond));
    await tapText(tester, boughtBond);
    await see(tester, 'Sync this bond');
    await back(tester);
    await see(tester, 'Month by month');
    await back(tester);
    await see(tester, 'Sync this bond');
    await back(tester);
    await see(tester, 'Payout Details');
  });

  testWidgets('FEAT098 TC17 a payment is saved in the whole app', (
    tester,
  ) async {
    await openWatchlist(tester);
    await openBought(tester, boughtBond);
    await openDue(tester);
    await tapText(tester, 'After TDS $halfYear');
    await see(tester, 'Reconciled');
    await tapText(tester, 'On time');
    await tapText(tester, 'Save payment');
    await see(tester, 'It cannot be changed later.');
    await tapOn(tester, find.text('Save payment').last);
    await see(tester, 'Payment saved');
    await until(tester, find.text('Enter payment'), gone: true);
    await until(tester, find.text('Payment saved'), gone: true);
    await back(tester);
    await tapText(tester, 'Payout Details');
    await see(tester, 'Cashflow Matrix');
    await see(tester, boughtBond);
    await turn(tester, wide: true);
    expect(tester.takeException(), isNull);
    await turn(tester, wide: false);
    await see(tester, 'Cashflow Matrix');
  });

  testWidgets('FEAT098 TC97 a month to come always opens with both choices', (
    tester,
  ) async {
    const got = 'I already got this payment';
    const ended = 'The bond ended early';
    final amount = typing('Amount you see in bank');
    await openWatchlist(tester);
    await openTab(tester, 'Portfolio');
    await tapText(tester, 'Payout Details');
    final year = DateTime.now().year;
    await tapText(tester, 'CY $year');
    await tapOn(tester, find.text('CY ${year + 1}').last);
    for (final choice in [got, ended]) {
      for (final way in ['Cancel', 'cross', 'Back']) {
        await openScheduled(tester);
        expect(find.text(got), findsOne, reason: 'before $choice, $way');
        expect(find.text(ended), findsOne, reason: 'before $choice, $way');
        await tapText(tester, choice);
        await see(tester, choice == got ? 'PAYMENT' : 'EARLY EXIT');
        if (choice == got) {
          expect(textIn(tester, amount), way == 'Back' ? '650' : '');
          await type(tester, amount, '650');
          FocusManager.instance.primaryFocus?.unfocus();
          await rest(tester);
        }
        switch (way) {
          case 'Cancel':
            await tapText(tester, 'Cancel');
          case 'cross':
            await tapOn(tester, find.byTooltip('Close'));
          default:
            await back(tester);
        }
        await until(tester, find.text('Save payment'), gone: true);
      }
    }
    await openScheduled(tester);
    expect(find.text(got), findsOne);
    expect(find.text(ended), findsOne);
    await tapOn(tester, find.byTooltip('Close'));
    await until(tester, find.text(got), gone: true);
  });

  testWidgets('FEAT088 TC59 the eye hides every amount of the Portfolio', (
    tester,
  ) async {
    await openWatchlist(tester);
    await openBought(tester, boughtBond);
    await see(tester, '₹\u00a090,000');
    await tapOn(tester, find.byTooltip('Hide amounts'));
    await until(tester, saying('90,000'), gone: true);
    expect(saying('45,180'), findsNothing);
    await tapOn(tester, find.byTooltip('Show amounts'));
    await see(tester, '₹\u00a090,000');
  });

  testWidgets('FEAT157 TC34 the switch of the app lock with the own engine', (
    tester,
  ) async {
    await openWatchlist(tester);
    final more = find.text('More');
    final reading = StateScope.containerOf(tester.element(more));
    Future<void> settings() async {
      await openTab(tester, 'More');
      await tapText(tester, 'Settings');
      await until(tester, find.byType(LockSwitch));
    }

    await settings();
    await tapOn(tester, find.byType(LockSwitch));
    await see(tester, 'Turn off the app lock?');
    await tapText(tester, 'Pause');
    await see(tester, 'How long? Then it comes back by itself.');
    await back(tester); // closes the window only
    await until(tester, find.text('Pause the app lock'), gone: true);
    await tapOn(tester, find.byType(LockSwitch));
    await tapText(tester, 'Turn off');
    await tapText(tester, 'Keep the lock');
    expect(saying('Paused until'), findsNothing);
    expect(saying('App lock is off'), findsNothing);

    // The window of Android has no journey here, so the engine gets the pause.
    await reading.read(appLockRepositoryProvider).pause(60);
    await openTab(tester, 'Watchlist');
    await settings();
    await until(tester, saying('Paused until'));
    await tapText(tester, 'Resume now');
    await until(tester, saying('Paused until'), gone: true);
    await see(tester, 'App lock is on');
  });
}

/// Types a name into the form of a goal, and looks at a bond without a save.
Future<void> typeAndLeave(WidgetTester tester) async {
  await openWatchlist(tester);
  await openTab(tester, 'Goals');
  await tapText(tester, 'FORM (0)');
  await type(tester, typing('Goal name'), neverSaved);
  await closeKeyboard(tester);
  await openBought(tester, boughtBond);
  await openTab(tester, 'Goals');
  expect(textIn(tester, typing('Goal name')), neverSaved);
}

/// Part 9: Android ends the app in the background while a form is open.
void killedByAndroid() {
  testWidgets('FEAT060 TC46 Android ends the app', (tester) async {
    await typeAndLeave(tester);
    debugPrint('JOURNEYS: the app is closed now');
    await Future<void>.delayed(const Duration(minutes: 3));
    fail('the app is still open');
  });
}

/// Part 10: the next start, also after an update.
void afterKill() {
  testWidgets('FEAT060 TC46 the saved goal is there, the form is empty', (
    tester,
  ) async {
    await openWatchlist(tester);
    await openTab(tester, 'Goals');
    await see(tester, newGoal);
    expect(find.text(neverSaved), findsNothing);
    await tapText(tester, 'FORM (0)');
    await until(tester, typing('Goal name'));
    expect(textIn(tester, typing('Goal name')), isEmpty);
  });

  testWidgets('FEAT088 TC64 the bought bond and its payments are there', (
    tester,
  ) async {
    await openWatchlist(tester);
    await openBought(tester, boughtBond);
    await see(tester, newGoal);
    await see(tester, '₹\u00a090,000');
    await downTo(tester, find.textContaining('Paid $halfYear').first);
    expect(find.text('Enter payment'), findsNothing);
  });
}

/// Part 11: the rows of apps/backend/tests/bought_data.py, which stood in the
/// database of the older app before the update.
void boughtInTheOlderApp() {
  testWidgets('FEAT098 TC39 the pages show what an older app had stored', (
    tester,
  ) async {
    await openWatchlist(tester);
    await openTab(tester, 'Goals');
    await see(tester, olderGoal);
    await openBought(tester, olderBond);
    await see(tester, olderGoal);
    await see(tester, '₹\u00a090,000');
    await downTo(tester, find.textContaining('Paid $halfYear').first);
    await openDue(tester);
  });
}
