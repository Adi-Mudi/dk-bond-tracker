import 'dart:async';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/core/widgets/copy_tag.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/entities/goal_detail.dart';
import 'package:app/features/goals/presentation/pages/goals_page.dart';
import 'package:app/features/goals/presentation/state/goals_place.dart';
import 'package:app/features/goals/presentation/widgets/goal_list.dart';
import 'package:app/features/goals/presentation/widgets/goal_loading.dart';
import 'package:app/features/goals/presentation/widgets/linked_bonds.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'goals_fake.dart';
import 'goals_host.dart';

const child = 'Child Education Fund';
const family = 'Family Vacation 2027';
const fund = 'Emergency Fund';

Finder spoken(String words) => find.bySemanticsLabel(RegExp(words));
Finder box(String label) => find.byWidgetPredicate(
  (one) => one is Semantics && one.properties.label == label,
);
Finder typing(String label) =>
    find.descendant(of: box(label), matching: find.byType(EditableText));

Future<void> newForm(WidgetTester tester) =>
    tapOn(tester, find.textContaining('FORM'));

Future<void> choose(WidgetTester tester, String label, String value) async {
  await tapOn(tester, box(label));
  final choice = find.descendant(
    of: find.byType(ListView).last,
    matching: find.text(value),
  );
  for (
    var turn = 0;
    turn < 20 && choice.hitTestable().evaluate().isEmpty;
    turn++
  ) {
    await tester.drag(find.byType(ListView).last, const Offset(0, -200));
    await tester.pumpAndSettle();
  }
  await tester.tap(choice);
  await tester.pumpAndSettle();
}

Future<void> fill(WidgetTester tester, {String name = 'New car'}) async {
  await tester.enterText(typing('Goal name'), name);
  await choose(tester, 'Start date, month', 'Jan');
  await choose(tester, 'Start date, year', '2027');
  await choose(tester, 'End date, month', 'Dec');
  await choose(tester, 'End date, year', '2027');
  await tester.enterText(typing('Amount monthly'), '5000');
  await tester.pumpAndSettle();
}

Future<void> menu(WidgetTester tester, String choice) async {
  await tester.tap(find.byIcon(Icons.more_vert));
  await tester.pumpAndSettle();
  await tester.tap(find.text(choice));
  await tester.pumpAndSettle();
}

void main() {
  setUpAll(loadFonts);

  group('FEAT054 list', () {
    testWidgets('FEAT060 TC1 open goals first, closed ones last', (
      tester,
    ) async {
      await openGoals(tester, FakeGoals());
      expect(find.text('GOALS (3)'), findsOne);
      expect(find.text('FORM (0)'), findsOne);
      final names = tester
          .widgetList<GoalCard>(find.byType(GoalCard))
          .map((card) => card.goal.name);
      expect(names, [family, child, fund]);
      expect(find.text('4 months missed'), findsOne);
      expect(find.text('1/14 months ✓'), findsOne);
      expect(find.text('₹\u00a01,02,880'), findsOne);
      expect(find.text('Jan 2026 to Jun 2026'), findsOne);
    });

    testWidgets('FEAT060 TC27 without a goal the page offers the first one', (
      tester,
    ) async {
      await openGoals(tester, FakeGoals([]));
      expect(find.text('GOALS (0)'), findsOne);
      expect(find.text('0/12'), findsOne);
      await tapOn(tester, find.text('+ Create first goal'));
      expect(find.text('New Goal'), findsOne);
    });

    testWidgets('FEAT060 TC28 bars stand in until the answer comes', (
      tester,
    ) async {
      final store = FakeGoals()..wait = Completer();
      await openGoals(tester, store, settle: false);
      expect(find.byType(LoadingGoals), findsOne);
      expect(find.text('GOALS'), findsOne);
      store.wait!.complete();
      await tester.pumpAndSettle();
      expect(find.text('GOALS (3)'), findsOne);
    });

    testWidgets('FEAT060 TC28 a failure has Try again and Dismiss', (
      tester,
    ) async {
      await openGoals(tester, FakeGoals()..failReads = 1);
      expect(find.text('Could not load your goals'), findsNothing);
      expect(
        find.textContaining('Could not load your goals', findRichText: true),
        findsOne,
      );
      expect(find.text('Dismiss'), findsOne);
      await tapOn(tester, find.text('Try again'));
      expect(find.byType(GoalCard), findsExactly(3));
    });

    testWidgets('FEAT060 TC60 after Dismiss without values Try again stays', (
      tester,
    ) async {
      final store = FakeGoals()..failReads = 2;
      await openGoals(tester, store);
      await tapOn(tester, find.text('Dismiss'));
      expect(
        find.textContaining('Could not load your goals', findRichText: true),
        findsNothing,
      );
      expect(find.text('GOALS'), findsOne);
      await tapOn(tester, find.text('Try again'));
      expect(
        find.textContaining('Could not load your goals', findRichText: true),
        findsOne,
      );
      await tapOn(tester, find.text('Dismiss'));
      await tapOn(tester, find.text('Try again'));
      expect(find.byType(GoalCard), findsExactly(3));
    });

    testWidgets(
      'FEAT060 TC29 after a failed second read Dismiss brings the values back',
      (tester) async {
        final store = FakeGoals();
        await openGoals(tester, store);
        store.failReads = 1;
        await showHost(tester, store, GoalsHost(Asked(), seen: false));
        await showHost(tester, store, GoalsHost(Asked()));
        await tester.pumpAndSettle();
        expect(find.byType(GoalCard), findsNothing);
        await tapOn(tester, find.text('Dismiss'));
        expect(find.byType(GoalCard), findsExactly(3));
      },
    );

    testWidgets('FEAT060 TC32 each opening of the tab reads again', (
      tester,
    ) async {
      final store = FakeGoals();
      await openGoals(tester, store);
      expect(store.reads, 1);
      await showHost(tester, store, GoalsHost(Asked(), seen: false));
      await showHost(tester, store, GoalsHost(Asked()));
      await tester.pumpAndSettle();
      expect(store.reads, 2);
    });

    testWidgets(
      'FEAT060 TC36 hidden amounts are dots and are spoken as hidden',
      (tester) async {
        final sound = tester.ensureSemantics();
        await openGoals(tester, FakeGoals(), hidden: true);
        expect(find.textContaining('1,02,880'), findsNothing);
        expect(find.textContaining('••••'), findsWidgets);
        expect(spoken('hidden a month'), findsWidgets);
        await openGoal(tester, child);
        expect(find.textContaining('25,000', findRichText: true), findsNothing);
        expect(find.textContaining('2,880', findRichText: true), findsNothing);
        expect(spoken('25,000'), findsNothing);
        sound.dispose();
      },
    );

    testWidgets('FEAT060 TC32 Back from a goal finds the list where it was', (
      tester,
    ) async {
      await openGoals(tester, FakeGoals(), height: 500);
      await tester.drag(find.byType(GoalCard).first, const Offset(0, -250));
      await tester.pumpAndSettle();
      final before = tester.getTopLeft(cardOf(child));
      await tester.tapAt(
        tester.getTopLeft(cardOf(child)) + const Offset(60, 60),
      );
      await tester.pumpAndSettle();
      expect(find.text('Month by month'), findsOne);
      await tester.tap(find.byTooltip('Back'));
      await tester.pumpAndSettle();
      expect(tester.getTopLeft(cardOf(child)), before);
    });

    testWidgets('FEAT060 TC33 after one screen ↑ TOP leads back', (
      tester,
    ) async {
      await openGoals(tester, FakeGoals(), height: 400);
      expect(find.text('↑ TOP'), findsNothing);
      await tester.drag(find.byType(GoalCard).first, const Offset(0, -500));
      await tester.pumpAndSettle();
      await tester.tap(find.text('↑ TOP'));
      await tester.pumpAndSettle();
      expect(find.text('↑ TOP'), findsNothing);
      expect(tester.getTopLeft(cardOf(family)).dy, greaterThan(100));
    });

    for (final still in [true, false]) {
      testWidgets('FEAT060 TC33 ↑ TOP moves at once without motion: $still', (
        tester,
      ) async {
        tester.platformDispatcher.accessibilityFeaturesTestValue =
            FakeAccessibilityFeatures(disableAnimations: still);
        await openGoals(tester, FakeGoals(), height: 400);
        final first = tester.getTopLeft(cardOf(family)).dy;
        await tester.drag(find.byType(GoalCard).first, const Offset(0, -500));
        await tester.pumpAndSettle();
        await tester.tap(find.text('↑ TOP'));
        await tester.pump();
        final list = tester.state<ScrollableState>(
          find.byType(Scrollable).last,
        );
        expect(list.position.pixels == 0, still);
        await tester.pumpAndSettle();
        expect(tester.getTopLeft(cardOf(family)).dy, first);
      });
    }

    testWidgets(
      'FEAT060 TC29 a failed Sync says from which day the facts are',
      (tester) async {
        final asked = await openGoals(tester, FakeGoals());
        stateOf(tester)
            .read(frameProvider.notifier)
            .synced(SyncStatus.failed, since: const Duration(days: 2));
        await tester.pumpAndSettle();
        expect(find.textContaining('28 Dec 2026'), findsOne);
        await tapOn(tester, find.text('Try again'));
        expect(asked.sync, 1);
        await tapOn(tester, find.text('Dismiss'));
        expect(find.textContaining('28 Dec 2026'), findsNothing);
      },
    );
  });

  group('FEAT060 form', () {
    testWidgets(
      'FEAT060 TC14 an empty Save shows all four, and each name leads to its box',
      (tester) async {
        final store = FakeGoals();
        await openGoals(tester, store);
        await newForm(tester);
        await tapOn(tester, find.text('Save goal'));
        expect(
          find.textContaining('4 details still needed', findRichText: true),
          findsOne,
        );
        expect(find.text('Needed'), findsExactly(4));
        expect(store.writes, isEmpty);
        await tapOn(tester, find.widgetWithText(TextButton, 'Amount'));
        final amount = tester.widget<EditableText>(typing('Amount monthly'));
        expect(amount.focusNode.hasFocus, isTrue);
      },
    );

    testWidgets('FEAT060 TC17 the name "---" is still needed', (tester) async {
      final store = FakeGoals();
      await openGoals(tester, store);
      await newForm(tester);
      await fill(tester);
      await tester.enterText(typing('Goal name'), '---');
      await tapOn(tester, find.text('Save goal'));
      expect(
        find.textContaining('1 detail still needed', findRichText: true),
        findsOne,
      );
      expect(find.text('Needed'), findsOne);
      expect(store.writes, isEmpty);
    });

    testWidgets(
      'FEAT060 TC19 a complete goal is saved and stands in the list',
      (tester) async {
        final store = FakeGoals();
        await openGoals(tester, store);
        await newForm(tester);
        await fill(tester);
        expect(find.text('12 (Jan 2027 to Dec 2027)'), findsOne);
        expect(find.text('₹\u00a060,000 (Amount × months)'), findsOne);
        await tapOn(tester, find.text('Save goal'));
        expect(find.text('GOALS (4)'), findsOne);
        expect(find.text('Goal saved'), findsOne);
        expect(store.writes, hasLength(1));
        expect(store.stored.last.input.monthly, 500000);
        await tester.pumpAndSettle(const Duration(seconds: 4));
      },
    );

    testWidgets(
      'FEAT060 TC20 a repeat after a failure has the same key, a change a new one',
      (tester) async {
        final store = FakeGoals()..failWrites = 2;
        await openGoals(tester, store);
        await newForm(tester);
        await fill(tester);
        await tapOn(tester, find.text('Save goal'));
        expect(
          find.textContaining('Could not save the goal', findRichText: true),
          findsOne,
        );
        await tapOn(tester, find.text('Try again'));
        expect(store.writes[1].$2, store.writes[0].$2);
        await tester.ensureVisible(typing('Goal name'));
        await tester.enterText(typing('Goal name'), 'Other car');
        await tapOn(tester, find.text('Save goal'));
        expect(store.writes[2].$2, isNot(store.writes[0].$2));
        expect(find.text('Other car'), findsOne);
        await tester.pumpAndSettle(const Duration(seconds: 4));
      },
    );

    testWidgets('FEAT060 TC20 two taps on Save store one goal', (tester) async {
      final store = FakeGoals();
      await openGoals(tester, store);
      await newForm(tester);
      await fill(tester);
      store.wait = Completer();
      await tester.ensureVisible(find.text('Save goal'));
      await tester.pumpAndSettle();
      final place = tester.getCenter(find.text('Save goal'));
      await tester.tapAt(place);
      await tester.pump();
      expect(find.text('Saving…'), findsOne);
      await tester.tapAt(place);
      store.wait!.complete();
      await tester.pumpAndSettle();
      expect(store.writes, hasLength(1));
      await tester.pumpAndSettle(const Duration(seconds: 4));
    });

    testWidgets(
      'FEAT060 TC61 two taps before the next picture store one goal',
      (tester) async {
        final store = FakeGoals();
        await openGoals(tester, store);
        await newForm(tester);
        await fill(tester);
        await tester.ensureVisible(find.text('Save goal'));
        await tester.pumpAndSettle();
        // The answer comes later than the second tap.
        final ready = store.wait = Completer<void>();
        await tester.tap(find.text('Save goal'));
        await tester.tap(find.text('Save goal'));
        ready.complete();
        await tester.pumpAndSettle();
        expect(store.writes, hasLength(1));
        await tester.pumpAndSettle(const Duration(seconds: 4));
      },
    );

    testWidgets('FEAT060 TC59 while it saves the form is locked', (
      tester,
    ) async {
      final store = FakeGoals();
      await openGoals(tester, store);
      await openGoal(tester, child);
      await menu(tester, 'Edit goal');
      await tester.enterText(typing('Goal name'), 'School');
      await tester.pumpAndSettle();
      final ready = store.wait = Completer<void>();
      await tester.ensureVisible(find.text('Save changes'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Save changes'));
      await tester.pump();
      expect(find.text('Saving…'), findsOne);
      await tester.tap(find.text('Cancel'), warnIfMissed: false);
      await tester.pump();
      await tester.binding.handlePopRoute();
      await tester.pump();
      await tester.tap(find.byTooltip('Back'), warnIfMissed: false);
      await tester.pump();
      expect(find.text('Saving…'), findsOne, reason: 'the form stays');
      for (final name in ['Goal name', 'Amount monthly']) {
        await tester.ensureVisible(typing(name));
        await tester.pump();
        await tester.tap(typing(name), warnIfMissed: false);
        await tester.pump();
        expect(tester.testTextInput.isVisible, isFalse, reason: name);
      }
      await tester.ensureVisible(box('Start date, month'));
      await tester.pump();
      await tester.tap(box('Start date, month'), warnIfMissed: false);
      await tester.pump(const Duration(seconds: 1));
      expect(find.byType(ListView), findsNothing, reason: 'no list of months');
      store.wait = null;
      ready.complete();
      await tester.pumpAndSettle();
      expect(find.text('Goal changed'), findsOne);
      expect(find.text('School'), findsOne);
      expect(find.text('Month by month'), findsOne);
      await tester.pumpAndSettle(const Duration(seconds: 4));
    });

    testWidgets('FEAT060 TC16 the same name with the same months is refused', (
      tester,
    ) async {
      final store = FakeGoals();
      await openGoals(tester, store);
      await openGoal(tester, child);
      await menu(tester, 'Edit goal');
      store.stored.add(ExampleGoal('other', store.stored.first.input));
      await tapOn(tester, find.text('Save changes'));
      expect(
        find.textContaining('You already have this goal', findRichText: true),
        findsOne,
      );
      await tester.ensureVisible(typing('Goal name'));
      await tester.enterText(typing('Goal name'), 'Another');
      await tester.pumpAndSettle();
      expect(
        find.textContaining('You already have this goal', findRichText: true),
        findsNothing,
      );
    });

    testWidgets(
      'FEAT060 TC21 a change leads back to the goal with its new name',
      (tester) async {
        await openGoals(tester, FakeGoals());
        await openGoal(tester, child);
        await menu(tester, 'Edit goal');
        expect(find.text('Edit goal'), findsOne);
        await tester.enterText(typing('Goal name'), 'School');
        await tapOn(tester, find.text('Save changes'));
        expect(find.text('School'), findsOne);
        expect(find.text('Month by month'), findsOne);
        await tester.pumpAndSettle(const Duration(seconds: 4));
      },
    );

    testWidgets('FEAT060 TC31 Back keeps what was typed, Cancel clears it', (
      tester,
    ) async {
      await openGoals(tester, FakeGoals());
      await newForm(tester);
      await tester.enterText(typing('Goal name'), 'Boat');
      await tester.pump();
      await tapOn(tester, find.byTooltip('Back'));
      expect(find.text('FORM (1)'), findsOne);
      await newForm(tester);
      expect(find.text('Boat'), findsOne);
      await tapOn(tester, find.text('Cancel'));
      expect(find.text('FORM (0)'), findsOne);
      await newForm(tester);
      expect(find.text('Boat'), findsNothing);
    });

    testWidgets(
      'FEAT060 TC17 a pasted name is cut at 120 letters, and the form says it',
      (tester) async {
        await openGoals(tester, FakeGoals());
        await newForm(tester);
        await tester.enterText(typing('Goal name'), 'x' * 130);
        await tester.pump();
        expect(find.text('120/120'), findsOne);
        expect(find.textContaining('Only 120 characters fit'), findsOne);
        await tester.enterText(typing('Goal name'), 'x' * 119);
        await tester.pump();
        expect(find.textContaining('Only 120 characters fit'), findsNothing);
      },
    );

    testWidgets(
      'FEAT060 TC36 a hidden amount is dots until its box is tapped',
      (tester) async {
        await openGoals(tester, FakeGoals(), hidden: true);
        await openGoal(tester, child);
        await menu(tester, 'Edit goal');
        expect(find.text('••••'), findsOne);
        await tester.tap(typing('Amount monthly'));
        await tester.pumpAndSettle();
        expect(find.text('••••'), findsNothing);
      },
    );

    testWidgets('FEAT060 TC23 a move that waits gets the new goal', (
      tester,
    ) async {
      final asked = await openGoals(tester, FakeGoals(), move: true);
      await tapOn(tester, find.text('← Back to Move to Portfolio'));
      expect(asked.backToMove, 1);
      await newForm(tester);
      await fill(tester);
      await tapOn(tester, find.text('Save goal'));
      expect(asked.made, ['n3']);
      await tester.pumpAndSettle(const Duration(seconds: 4));
    });
  });

  group('FEAT066 goal page', () {
    testWidgets('FEAT070 TC1 missed months, the table and its sum', (
      tester,
    ) async {
      final sound = tester.ensureSemantics();
      await openGoals(tester, FakeGoals(), height: 1500);
      await openGoal(tester, child);
      expect(find.text('Jul 2026, Sep 2026, Oct 2026, Nov 2026'), findsOne);
      expect(find.text('1 of 28 months completed'), findsOne);
      expect(
        spoken(
          'Sep 2026, Target ₹\u00a025,000, Invested —, ₹\u00a024,280 less, '
          'Returns ₹\u00a0720, Running Total ₹\u00a01,01,440',
        ),
        findsOne,
      );
      expect(spoken(r'Dec 2026.*₹\u00a025,000 to go'), findsOne);
      expect(
        spoken('28 months · 1 completed, Target ₹\u00a07,00,000'),
        findsOne,
      );
      sound.dispose();
    });

    testWidgets('FEAT070 TC5 a month before the goal was made says nothing', (
      tester,
    ) async {
      final sound = tester.ensureSemantics();
      final late = ExampleGoal(
        'late',
        const GoalInput(
          name: 'Example Goal',
          start: GoalMonth.of(2026, 10),
          end: GoalMonth.of(2027, 2),
          monthly: 1000000,
        ),
        made: const GoalMonth.of(2026, 11),
      );
      final store = FakeGoals([late]);
      expect(
        [for (final row in (await store.goal('late'))!.months) row.state],
        [
          GoalMonthState.later,
          GoalMonthState.missed,
          GoalMonthState.open,
          GoalMonthState.later,
          GoalMonthState.later,
        ],
      );
      await openGoals(tester, store, height: 1500);
      await openGoal(tester, 'Example Goal');
      expect(spoken('^Oct 2026, .*(less|to go)'), findsNothing);
      expect(spoken('^Oct 2026, '), findsOne);
      expect(spoken('^Nov 2026, .*less'), findsOne);
      expect(find.textContaining('1 month missed'), findsOne);
      sound.dispose();
    });

    testWidgets('FEAT070 TC7 a tap opens the hidden months', (tester) async {
      final sound = tester.ensureSemantics();
      await openGoals(tester, FakeGoals(), height: 1500);
      await openGoal(tester, child);
      expect(spoken('^Feb 2027'), findsNothing);
      await tapOn(tester, find.textContaining('20 more months'));
      expect(spoken('^Feb 2027'), findsOne);
      expect(find.textContaining('more months'), findsNothing);
      sound.dispose();
    });

    testWidgets(
      'FEAT070 TC10 Before and After rows stand only where money is',
      (tester) async {
        final sound = tester.ensureSemantics();
        final late = education()
          ..input = const GoalInput(
            name: child,
            start: GoalMonth.of(2026, 9),
            end: GoalMonth.of(2026, 10),
            monthly: 20000000,
          );
        await openGoals(tester, FakeGoals([late]), height: 1500);
        await openGoal(tester, child);
        expect(spoken('^Before Sep 2026.*1,00,720'), findsOne);
        expect(spoken('^After Oct 2026.*1,02,880'), findsOne);
        await tapOn(tester, find.byTooltip('Back'));
        sound.dispose();
      },
    );

    testWidgets(
      'FEAT070 TC4 a completed goal has no missed months and no time left',
      (tester) async {
        await openGoals(tester, FakeGoals(), height: 1500);
        await openGoal(tester, fund);
        expect(find.textContaining('missed'), findsNothing);
        expect(find.textContaining('months left'), findsNothing);
        expect(
          find.textContaining('₹.*less', findRichText: true),
          findsNothing,
        );
      },
    );

    testWidgets('FEAT070 TC14 TC41 a linked bond opens, its name is copied', (
      tester,
    ) async {
      String? copied;
      tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
        SystemChannels.platform,
        (call) async {
          if (call.method == 'Clipboard.setData') {
            copied = (call.arguments as Map)['text'] as String;
          }
          return null;
        },
      );
      final asked = await openGoals(tester, FakeGoals(), height: 1500);
      await openGoal(tester, child);
      expect(
        find.descendant(
          of: find.byType(LinkedBonds),
          matching: find.byType(CopyTag),
        ),
        findsExactly(2),
        reason: 'the one shared part (PF-A7)',
      );
      final row = find.ancestor(
        of: find.byType(CopyTag).first,
        matching: find.byType(InkWell),
      );
      expect(tester.getSize(row.first).height, 106, reason: 'as approved');
      await tapOn(tester, find.byTooltip('Copy company name and ISIN'));
      expect(copied, 'Example Housing Limited INE000S07086');
      expect(asked.bonds, isEmpty);
      await tapOn(tester, find.text('interest received'));
      expect(asked.bonds, ['h1']);
      await tester.pumpAndSettle(const Duration(seconds: 4));
    });

    testWidgets('FEAT070 TC15 without bonds the page leads to the Portfolio', (
      tester,
    ) async {
      final asked = await openGoals(
        tester,
        FakeGoals([vacation()..bonds = []]),
        height: 1500,
      );
      await openGoal(tester, family);
      await tapOn(tester, find.text('Link a bond'));
      expect(asked.portfolio, 1);
    });

    testWidgets('FEAT070 TC21 a goal that is gone leads back to the list', (
      tester,
    ) async {
      final store = FakeGoals();
      await openGoals(tester, store);
      store.stored.removeAt(0);
      await openGoal(tester, child);
      expect(find.text('GOALS (2)'), findsOne);
    });

    testWidgets('FEAT070 TC21 a goal that does not load can be tried again', (
      tester,
    ) async {
      final store = FakeGoals();
      await openGoals(tester, store);
      store.failReads = 1;
      await openGoal(tester, child);
      expect(
        find.textContaining('Could not load this goal', findRichText: true),
        findsOne,
      );
      expect(find.byIcon(Icons.more_vert), findsNothing);
      await tapOn(tester, find.text('Dismiss'));
      expect(
        find.textContaining('Could not load this goal', findRichText: true),
        findsNothing,
      );
      await tapOn(tester, find.text('Try again'));
      expect(find.text('Month by month'), findsOne);
    });
  });

  group('FEAT070 TC16 archive', () {
    testWidgets('FEAT070 TC16 Undo brings the goal back', (tester) async {
      final store = FakeGoals();
      await openGoals(tester, store);
      await openGoal(tester, child);
      await menu(tester, 'Archive goal');
      expect(find.text('Goal archived'), findsOne);
      expect(find.text('Archived'), findsOne);
      await tester.tap(find.text('Undo'));
      await tester.pumpAndSettle();
      expect(find.text('Goal is back'), findsOne);
      expect(find.text('Archived'), findsNothing);
      expect(store.writes.map((one) => one.$1), ['archive', 'restore']);
      await tester.pumpAndSettle(const Duration(seconds: 4));
    });

    testWidgets('FEAT070 TC16 a second tap while it is saved does nothing', (
      tester,
    ) async {
      final store = FakeGoals();
      await openGoals(tester, store);
      await openGoal(tester, child);
      final ready = store.wait = Completer<void>();
      await menu(tester, 'Archive goal');
      expect(find.text('Goal archived'), findsNothing);
      await menu(tester, 'Archive goal');
      store.wait = null;
      ready.complete();
      await tester.pumpAndSettle();
      expect(find.text('Goal archived'), findsOne);
      expect(store.writes.map((one) => one.$1), ['archive']);
      await tester.pumpAndSettle(const Duration(seconds: 4));
    });

    for (final wait in [0, 50, 150]) {
      testWidgets(
        'FEAT070 TC40 a second tap on Close after $wait ms does nothing',
        (tester) async {
          final asked = await openGoals(tester, FakeGoals());
          await openGoal(tester, child);
          await tester.tap(find.byIcon(Icons.more_vert));
          await tester.pumpAndSettle();
          final place = tester.getCenter(find.text('Close'));
          await tester.tapAt(place);
          if (wait > 0) {
            await tester.pump();
            await tester.pump(Duration(milliseconds: wait));
          }
          await tester.tapAt(place);
          await tester.pumpAndSettle();
          expect(find.text('Month by month'), findsOne);
          expect(asked.bonds, isEmpty);
        },
      );
    }

    testWidgets('FEAT070 TC17 after 10 seconds the goal stays archived', (
      tester,
    ) async {
      await openGoals(tester, FakeGoals());
      await openGoal(tester, child);
      await menu(tester, 'Archive goal');
      await tester.pump(const Duration(seconds: 9));
      expect(find.text('Undo'), findsOne);
      await tester.pump(const Duration(seconds: 2));
      expect(find.text('Undo'), findsNothing);
      await openGoal(tester, child);
      await tester.tap(find.byIcon(Icons.more_vert));
      await tester.pumpAndSettle();
      expect(find.text('Edit goal'), findsOne);
      expect(find.text('Archive goal'), findsNothing);
    });

    testWidgets('FEAT070 TC20 a failure leaves the goal as it was', (
      tester,
    ) async {
      final store = FakeGoals();
      await openGoals(tester, store);
      await openGoal(tester, child);
      store.failWrites = 1;
      await menu(tester, 'Archive goal');
      expect(find.text('Undo'), findsNothing);
      expect(find.text('Month by month'), findsOne);
      expect(store.stored.first.archived, isFalse);
      await tester.pumpAndSettle(const Duration(seconds: 4));
    });
  });

  testWidgets(
    'FEAT060 TC32 FEAT076 Back of the phone goes one step at a time',
    (tester) async {
      await openGoals(tester, FakeGoals());
      final places = stateOf(tester).read(goalsPlaceProvider.notifier);
      await openGoal(tester, child);
      await menu(tester, 'Edit goal');
      expect(places.back(), isTrue);
      await tester.pumpAndSettle();
      expect(find.text('Month by month'), findsOne);
      expect(places.back(), isTrue);
      expect(places.back(), isFalse);
      await tester.pumpAndSettle();
      expect(find.byType(GoalCard), findsExactly(3));
    },
  );

  // An overflow fails a test by itself.
  for (final (width, letters) in [(360.0, 1.0), (360.0, 2.0), (320.0, 2.0)]) {
    testWidgets(
      'FEAT060 TC37 FEAT054 every page fits $width dp with letters x$letters',
      (tester) async {
        final long = education()
          ..input = const GoalInput(
            name: longName,
            start: GoalMonth.of(2026, 7),
            end: GoalMonth.of(2028, 10),
            monthly: 2500000,
          );
        await openGoals(
          tester,
          FakeGoals([long, vacation()]),
          width: width,
          letters: letters,
        );
        await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
        await openGoal(tester, longName);
        await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
        await tapOn(tester, find.textContaining('20 more months'));
        await menu(tester, 'Edit goal');
        await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
        await tapOn(tester, find.text('Cancel'));
        await tapOn(tester, find.byTooltip('Back'));
        await newForm(tester);
        await tapOn(tester, find.text('Save goal'));
        await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
        await tapOn(tester, find.byTooltip('Back'));
        expect(find.byType(GoalsPage), findsOne);
      },
    );
  }
}
