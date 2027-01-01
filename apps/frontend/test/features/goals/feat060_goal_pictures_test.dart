// traces: FEAT-060, FEAT-070
// The pages of the Goals tab beside their pictures, each on four phones.
@Tags(['pictures'])
library;

import 'dart:async';

import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../watchlist/feat242_pictures_test.dart'
    show expectPicture, loadAllFonts;
import 'feat060_goal_pages_test.dart'
    show child, family, fill, fund, menu, newForm;
import 'goals_fake.dart';
import 'goals_host.dart';

void main() {
  setUpAll(loadAllFonts);

  Future<void> open(
    WidgetTester tester, [
    FakeGoals? store,
    bool hidden = false,
    bool settle = true,
  ]) => openGoals(
    tester,
    store ?? FakeGoals(),
    width: tester.view.physicalSize.width,
    letters: tester.platformDispatcher.textScaleFactor,
    hidden: hidden,
    settle: settle,
  );

  Future<void> page(
    WidgetTester tester,
    String name, {
    FakeGoals? store,
  }) async {
    await open(tester, store);
    await openGoal(tester, name);
  }

  /// For a picture of something that is not ready yet.
  Future<void> tapAndWait(WidgetTester tester, Finder what) async {
    await tester.ensureVisible(what);
    await tester.pumpAndSettle();
    await tester.tap(what);
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
  }

  final withoutBonds = ExampleGoal(
    'g9',
    const GoalInput(
      name: 'New car',
      start: GoalMonth.of(2027, 3),
      end: GoalMonth.of(2028, 2),
      monthly: 500000,
    ),
    made: thisMonth,
  );

  for (final (name, show) in <(String, Future<void> Function(WidgetTester))>[
    ('goals_list', open),
    ('goals_list_hidden', (t) => open(t, null, true)),
    ('goals_empty', (t) => open(t, FakeGoals([]))),
    (
      'goals_loading',
      (t) => open(t, FakeGoals()..wait = Completer<void>(), false, false),
    ),
    ('goals_failed', (t) => open(t, FakeGoals()..failReads = 1)),
    (
      'goal_form_empty',
      (t) async {
        await open(t);
        await newForm(t);
      },
    ),
    (
      'goal_form_needed',
      (t) async {
        await open(t);
        await newForm(t);
        await tapOn(t, find.text('Save goal'));
      },
    ),
    (
      'goal_form_saving',
      (t) async {
        final store = FakeGoals();
        await open(t, store);
        await newForm(t);
        await fill(t);
        store.wait = Completer<void>();
        await tapAndWait(t, find.text('Save goal'));
      },
    ),
    (
      'goal_form_not_saved',
      (t) async {
        await open(t, FakeGoals()..failWrites = 1);
        await newForm(t);
        await fill(t);
        await tapOn(t, find.text('Save goal'));
      },
    ),
    (
      'goal_form_same_goal',
      (t) async {
        final store = FakeGoals();
        await page(t, child, store: store);
        await menu(t, 'Edit goal');
        store.stored.add(ExampleGoal('other', store.stored.first.input));
        await tapOn(t, find.text('Save changes'));
      },
    ),
  ]) {
    testWidgets(
      'FEAT060 TC37 the picture $name',
      (tester) => expectPicture(tester, name, () => show(tester)),
    );
  }

  for (final (name, show) in <(String, Future<void> Function(WidgetTester))>[
    ('goal_behind', (t) => page(t, child)),
    ('goal_on_track', (t) => page(t, family)),
    ('goal_completed', (t) => page(t, fund, store: FakeGoals([emergency()]))),
    (
      'goal_without_bonds',
      (t) => page(t, 'New car', store: FakeGoals([withoutBonds])),
    ),
    (
      'goal_failed',
      (t) async {
        final store = FakeGoals();
        await open(t, store);
        store.failReads = 1;
        await openGoal(t, child);
      },
    ),
    (
      'goal_loading',
      (t) async {
        final store = FakeGoals();
        await open(t, store);
        store.wait = Completer<void>();
        await tapAndWait(t, find.text(child));
      },
    ),
    (
      'goal_menu',
      (t) async {
        await page(t, child);
        await t.tap(find.byIcon(Icons.more_vert));
        await t.pumpAndSettle();
      },
    ),
    (
      'goal_edit',
      (t) async {
        await page(t, child);
        await menu(t, 'Edit goal');
      },
    ),
    (
      'goal_archived',
      (t) async {
        await page(t, child);
        await menu(t, 'Archive goal');
      },
    ),
  ]) {
    testWidgets(
      'FEAT070 TC25 the picture $name',
      (tester) => expectPicture(
        tester,
        name,
        () => show(tester),
        // A taller phone would close the open menu.
        whole: name != 'goal_menu',
      ),
    );
  }
}
