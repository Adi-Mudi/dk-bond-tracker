// Every page, window and state of Goals: the contrast of each text, and a name
// and 48 dp for each control.
import 'dart:async';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/presentation/widgets/goal_list.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../contrast.dart';
import 'feat060_goal_pages_test.dart'
    show box, child, family, fill, fund, menu, newForm, typing;
import 'goals_fake.dart';
import 'goals_host.dart';

typedef Scene = Future<void> Function(WidgetTester tester, FakeGoals store);

Future<void> _save(WidgetTester tester, String text) async {
  await tapOn(tester, find.text(text));
}

ExampleGoal _later() => education()
  ..input = const GoalInput(
    name: child,
    start: GoalMonth.of(2027, 3),
    end: GoalMonth.of(2028, 10),
    monthly: 2500000,
  );

/// The list and the form: FEAT-060.
final Map<String, Scene> _list = {
  'the list': (tester, store) => openGoals(tester, store, height: 2400),
  'the list with hidden amounts': (tester, store) =>
      openGoals(tester, store, height: 2400, hidden: true),
  'the list with an archived goal and one without bonds':
      (tester, store) async {
        store.stored
          ..first.archived = true
          ..last.bonds = []
          ..add(_later());
        await openGoals(tester, store, height: 2400);
      },
  'the first page': (tester, store) async {
    store.stored.clear();
    await openGoals(tester, store, height: 2400);
  },
  'the list while it loads': (tester, store) async {
    store.wait = Completer();
    await openGoals(tester, store, height: 2400, settle: false);
  },
  'the list that does not load': (tester, store) async {
    store.failReads = 1;
    await openGoals(tester, store, height: 2400);
    expect(find.text('Try again'), findsOne);
  },
  'the list after a failed second reading': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    store.failReads = 1;
    await openGoal(tester, child);
    await tapOn(tester, find.byTooltip('Back'));
    for (final seen in [false, true]) {
      await showHost(tester, store, GoalsHost(Asked(), seen: seen));
      await tester.pumpAndSettle();
    }
  },
  'the list after a failed Sync': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    stateOf(tester)
        .read(frameProvider.notifier)
        .synced(SyncStatus.failed, since: const Duration(days: 2));
    await tester.pumpAndSettle();
    expect(find.textContaining('28 Dec 2026'), findsOne);
  },
  'the list while a move waits': (tester, store) async {
    await openGoals(tester, store, height: 2400, move: true);
  },
  'the button back to the top': (tester, store) async {
    await openGoals(tester, store, height: 400);
    await tester.drag(find.byType(GoalCard).first, const Offset(0, -500));
    await tester.pumpAndSettle();
    expect(find.text('↑ TOP'), findsOne);
  },
  'the form': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await newForm(tester);
  },
  'the form without its values': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await newForm(tester);
    await _save(tester, 'Save goal');
    expect(find.text('Needed'), findsExactly(4));
  },
  'the form with wrong values': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await newForm(tester);
    await fill(tester);
    await tester.enterText(typing('Amount monthly'), '0');
    await _save(tester, 'Save goal');
    expect(find.textContaining('marked'), findsOne);
  },
  'the form with a name that was cut': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await newForm(tester);
    await tester.enterText(typing('Goal name'), 'a' * 130);
    await tester.pumpAndSettle();
    expect(find.textContaining('120'), findsWidgets);
  },
  'the filled form with hidden amounts': (tester, store) async {
    await openGoals(tester, store, height: 2400, hidden: true);
    await newForm(tester);
    await fill(tester);
    FocusManager.instance.primaryFocus?.unfocus();
    await tester.pumpAndSettle();
  },
  'the form with the same goal': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await newForm(tester);
    await fill(tester, name: 'Twin');
    store.stored.add(
      ExampleGoal(
        'twin',
        const GoalInput(
          name: 'Twin',
          start: GoalMonth.of(2027, 1),
          end: GoalMonth.of(2027, 12),
          monthly: 500000,
        ),
      ),
    );
    await _save(tester, 'Save goal');
    expect(store.writes, hasLength(1));
  },
  'the form that is not saved': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await newForm(tester);
    await fill(tester);
    store.failWrites = 1;
    await _save(tester, 'Save goal');
    expect(find.text('Try again'), findsOne);
  },
  'the form while it saves': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await newForm(tester);
    await fill(tester);
    await tester.ensureVisible(find.text('Save goal'));
    await tester.pumpAndSettle();
    store.wait = Completer();
    await tester.tap(find.text('Save goal'));
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    expect(find.text('Saving…'), findsOne);
  },
  'the line after a save': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await newForm(tester);
    await fill(tester);
    await _save(tester, 'Save goal');
  },
  'the open list of the months': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await newForm(tester);
    await tapOn(tester, box('Start date, month'));
    expect(find.text('Mar'), findsWidgets);
  },
};

/// The page of one goal: FEAT-070.
final Map<String, Scene> _goal = {
  'a goal with missed months': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await openGoal(tester, child);
  },
  'a goal with hidden amounts': (tester, store) async {
    await openGoals(tester, store, height: 2400, hidden: true);
    await openGoal(tester, child);
  },
  'all months of a goal': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await openGoal(tester, child);
    await tapOn(tester, find.textContaining('20 more months'));
  },
  'a goal on track': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await openGoal(tester, family);
  },
  'a completed goal': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await openGoal(tester, fund);
  },
  'an archived goal': (tester, store) async {
    store.stored.first.archived = true;
    await openGoals(tester, store, height: 2400);
    await openGoal(tester, child);
  },
  'a goal to come, without bonds': (tester, store) async {
    store.stored.first
      ..input = _later().input
      ..bonds = [];
    await openGoals(tester, store, height: 2400);
    await openGoal(tester, child);
  },
  'a goal while it loads': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    store.wait = Completer();
    await tester.tap(cardOf(child));
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
  },
  'a goal that does not load': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    store.failReads = 1;
    await openGoal(tester, child);
    expect(find.text('Try again'), findsOne);
  },
  'the menu of a goal': (tester, store) async {
    await openGoals(tester, store);
    await openGoal(tester, child);
    await tester.tap(find.byIcon(Icons.more_vert));
    await tester.pumpAndSettle();
    expect(find.text('Archive goal'), findsOne);
  },
  'the form of a goal': (tester, store) async {
    await openGoals(tester, store, height: 2400);
    await openGoal(tester, child);
    await menu(tester, 'Edit goal');
  },
  'the line with Undo': (tester, store) async {
    await openGoals(tester, store);
    await openGoal(tester, child);
    await menu(tester, 'Archive goal');
    expect(find.text('Undo'), findsOne);
  },
  'the line after an archive that failed': (tester, store) async {
    await openGoals(tester, store);
    await openGoal(tester, child);
    store.failWrites = 1;
    await menu(tester, 'Archive goal');
  },
};

/// The contrast of every text, and a name and 48 dp for every control.
Future<void> _check(WidgetTester tester, Scene open) async {
  final sound = tester.ensureSemantics();
  final store = FakeGoals();
  await open(tester, store);
  expect(await tooPale(tester), isEmpty);
  await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
  await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
  if (store.wait case final wait? when !wait.isCompleted) wait.complete();
  await tester.pumpAndSettle(const Duration(seconds: 4));
  await tester.pump(const Duration(seconds: 10));
  sound.dispose();
}

void main() {
  setUpAll(loadFonts);

  for (final MapEntry(key: name, value: open) in _list.entries) {
    testWidgets(
      'FEAT060 TC53 TC54 $name: contrast and names',
      (tester) => _check(tester, open),
    );
  }
  for (final MapEntry(key: name, value: open) in _goal.entries) {
    testWidgets(
      'FEAT070 TC38 TC39 $name: contrast and names',
      (tester) => _check(tester, open),
    );
  }
}
