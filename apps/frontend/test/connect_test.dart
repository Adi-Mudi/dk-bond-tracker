// traces: FEAT-060, FEAT-070, FEAT-088, FEAT-098
// The whole app with the real stores, against an engine that answers as the
// contract says: tabs, routes, Back and the remembered pages.
import 'package:app/core/network/api_client.dart';
import 'package:app/core/storage/amounts_shown.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/features/goals/presentation/state/goals_reading.dart';
import 'package:app/features/portfolio/presentation/state/today.dart';
import 'package:app/features/watchlist/presentation/pages/watchlist_page.dart';
import 'package:app/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'core/network/contract_engine.dart';

const housing = 'Example Housing Finance Ltd';
const education = 'Child Education Fund';
final plus = find.byType(FloatingActionButton);

Future<void> openApp(WidgetTester tester, ContractEngine engine) async {
  tester.view
    ..physicalSize = const Size(412, 915)
    ..devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  await tester.pumpWidget(
    StateScope(
      overrides: [
        apiProvider.overrideWithValue(engine.api()),
        eyeMemoryProvider.overrideWithValue(EyeMemory(engine.api())),
        todayProvider.overrideWithValue(() => DateTime.utc(2026, 12, 30)),
        goalsClockProvider.overrideWithValue(
          () => DateTime.utc(2026, 12, 30, 6),
        ),
      ],
      child: DkBondAlertApp(
        startEngine: () async => '1.0.0',
        unlock: (_, {required tapped}) async => true,
      ),
    ),
  );
  await tester.pumpAndSettle();
}

Future<void> tab(WidgetTester tester, String name) async {
  await tester.tap(
    find
        .descendant(
          of: find.byType(NavigationBar).evaluate().isEmpty
              ? find.byType(AppFrame)
              : find.byType(NavigationBar),
          matching: find.text(name),
        )
        .last,
  );
  await tester.pumpAndSettle();
}

Future<void> tapOn(WidgetTester tester, Finder what) async {
  await Scrollable.ensureVisible(tester.element(what), alignment: 0.5);
  await tester.pumpAndSettle();
  await tester.tap(what, warnIfMissed: false);
  await tester.pumpAndSettle();
}

/// Back of the phone.
Future<void> back(WidgetTester tester) async {
  await tester.binding.handlePopRoute();
  await tester.pumpAndSettle();
}

int open(WidgetTester tester) =>
    tester.widget<AppFrame>(find.byType(AppFrame)).selected;

final holdings = find.text('Holdings 2');
final goals = find.text('GOALS (3)');
final bondPage = find.text('RETURNS OVERVIEW');
final goalPage = find.text('Linked Bonds');

void main() {
  late ContractEngine engine;
  setUp(() => engine = ContractEngine());

  testWidgets('FEAT088 TC58 the tab Portfolio shows the bonds of the engine', (
    tester,
  ) async {
    await openApp(tester, engine);
    await tab(tester, 'Portfolio');
    expect(holdings, findsOne);
    expect(find.text(housing), findsOne);
    expect(find.textContaining('1,00,000'), findsWidgets);
    expect(plus, findsOne);
    await tapOn(tester, find.text('Payout Details'));
    expect(plus, findsNothing);
    expect(find.text('Could not load your portfolio'), findsNothing);
  });

  testWidgets('FEAT088 TC50 bond to goal to bond, and all the way back', (
    tester,
  ) async {
    await openApp(tester, engine);
    await tab(tester, 'Portfolio');
    await tapOn(tester, find.text(housing));
    expect(bondPage, findsOne);
    expect(plus, findsNothing);
    await tapOn(tester, find.text(education));
    expect(open(tester), 3);
    expect(goalPage, findsOne);
    await tapOn(tester, find.text(housing));
    expect(open(tester), 1);
    expect(bondPage, findsOne);
    expect(find.text('Goal'), findsOne);
    await back(tester);
    expect(goalPage, findsOne);
    await back(tester);
    expect(bondPage, findsOne);
    expect(open(tester), 1);
    await back(tester);
    expect(holdings, findsOne);
    await back(tester);
    expect(open(tester), 0);
  });

  testWidgets('FEAT070 TC14 goal to bond and back to the goal', (tester) async {
    await openApp(tester, engine);
    await tab(tester, 'Goals');
    expect(goals, findsOne);
    await tapOn(tester, find.text(education));
    await tapOn(tester, find.text(housing));
    expect(bondPage, findsOne);
    await tester.tap(find.byTooltip('Back'));
    await tester.pumpAndSettle();
    expect(goalPage, findsOne);
    await back(tester);
    expect(goals, findsOne);
    await back(tester);
    expect(open(tester), 0);
  });

  testWidgets('FEAT088 TC49 each tab keeps its page; a second tap: its start', (
    tester,
  ) async {
    await openApp(tester, engine);
    await tab(tester, 'Portfolio');
    await tapOn(tester, find.text(housing));
    await tab(tester, 'Goals');
    await tapOn(tester, find.text(education));
    await tab(tester, 'Portfolio');
    expect(bondPage, findsOne);
    await tab(tester, 'Goals');
    expect(goalPage, findsOne);
    await tab(tester, 'Goals');
    expect(goals, findsOne);
    await tab(tester, 'Portfolio');
    await tab(tester, 'Portfolio');
    expect(holdings, findsOne);
  });

  testWidgets('FEAT060 TC19 + on Goals opens the goal form', (tester) async {
    await openApp(tester, engine);
    await tab(tester, 'Goals');
    await tester.tap(plus);
    await tester.pumpAndSettle();
    expect(find.text('New Goal'), findsWidgets);
    expect(open(tester), 3);
    expect(plus, findsNothing);
    await back(tester);
    expect(goals, findsOne);
    expect(plus, findsOne);
  });

  testWidgets('FEAT088 TC5 + on Portfolio opens the add form of Watchlist', (
    tester,
  ) async {
    await openApp(tester, engine);
    await tab(tester, 'Portfolio');
    await tester.tap(plus);
    await tester.pumpAndSettle();
    expect(open(tester), 2);
    expect(find.byType(WatchlistPage), findsOne);
    expect(plus, findsNothing);
  });

  testWidgets('FEAT070 TC15 Link a bond leads to the Portfolio', (
    tester,
  ) async {
    await openApp(tester, engine);
    await tab(tester, 'Goals');
    await tapOn(tester, find.text('Emergency Fund'));
    await tapOn(tester, find.text('Link a bond'));
    expect(holdings, findsOne);
  });

  testWidgets('FEAT088 TC45 an engine without the operations shows the error', (
    tester,
  ) async {
    engine.missing.addAll(['getBonds', 'getGoals', 'getCashflowMatrix']);
    await openApp(tester, engine);
    await tab(tester, 'Portfolio');
    expect(find.text('Could not load your portfolio'), findsOne);
    expect(find.textContaining('₹'), findsNothing);
    expect(find.textContaining('Example'), findsNothing);
    await tab(tester, 'Goals');
    expect(find.textContaining('Could not load your goals'), findsOne);
    expect(find.textContaining('₹'), findsNothing);
    engine.missing.clear();
    await tapOn(tester, find.text('Try again'));
    expect(goals, findsOne);
    await tab(tester, 'Portfolio');
    expect(holdings, findsOne);
  });

  testWidgets('FEAT060 TC32 what changed on the other tab shows when opened', (
    tester,
  ) async {
    await openApp(tester, engine);
    await tab(tester, 'Portfolio');
    await tapOn(tester, find.text(housing));
    await tab(tester, 'Goals');
    engine.changeGoal('g1', {'name': 'School'});
    await tab(tester, 'Portfolio');
    expect(find.text('School'), findsOne);
    await tab(tester, 'Goals');
    expect(find.text('School'), findsOne);
  });

  testWidgets('FEAT098 TC36 a payment that fails, then the same key again', (
    tester,
  ) async {
    await openApp(tester, engine);
    await tab(tester, 'Portfolio');
    await tapOn(tester, find.text(housing));
    await tapOn(tester, find.textContaining('Enter').first);
    await tester.enterText(find.byType(EditableText).first, '720');
    await tester.pumpAndSettle();
    await tapOn(tester, find.text('On time'));
    engine.next['createPayment'] = [refuse(500, 'internalError')];
    final save = find.text('Save payment');
    await tapOn(tester, save.first);
    await tester.tap(save.last);
    await tester.pumpAndSettle();
    expect(find.text('Could not save the payment'), findsOne);
    await tapOn(tester, find.text('Try again'));
    await tester.tap(save.last);
    await tester.pumpAndSettle();
    expect(find.text('Payment saved'), findsOne);
    expect(engine.keysOf('createPayment').toSet(), hasLength(1));
    expect(engine.payments, hasLength(5));
  });

  Future<void> enterPayment(WidgetTester tester) async {
    await openApp(tester, engine);
    await tab(tester, 'Portfolio');
    await tapOn(tester, find.text(housing));
    await tapOn(tester, find.textContaining('Enter').first);
    await tester.enterText(find.byType(EditableText).first, '720');
    await tester.pumpAndSettle();
    await tapOn(tester, find.text('On time'));
  }

  testWidgets('FEAT098 TC24 a month that was stored meanwhile is shown', (
    tester,
  ) async {
    await enterPayment(tester);
    engine.payments = [
      savedRow('h1', '2026-12', {'remarksChip': 'other'}),
      ...engine.payments,
    ];
    await tapOn(tester, find.text('Save payment').first);
    await tester.tap(find.text('Save payment').last);
    await tester.pumpAndSettle();
    expect(find.text('Correct a payment'), findsOne);
    expect(find.text('Save payment'), findsNothing);
    expect(engine.payments, hasLength(5));
  });

  testWidgets('FEAT060 TC25 a link that is refused reads the bond again', (
    tester,
  ) async {
    await openApp(tester, engine);
    await tab(tester, 'Portfolio');
    await tapOn(tester, find.text('Example Cement Ltd'));
    await tapOn(tester, find.text('Attach to goal…'));
    await tester.tap(find.text(education).last);
    await tester.pumpAndSettle();
    engine.bonds = [
      housingBond(),
      cementBond({'goalId': 'g3', 'goalName': 'Emergency Fund'}),
    ];
    await tester.tap(find.text('Link to goal').last);
    await tester.pumpAndSettle();
    expect(
      find.textContaining('Could not link the goal', findRichText: true),
      findsOne,
    );
    await tester.tap(find.text('Go back'));
    await tester.pumpAndSettle();
    expect(find.text('Emergency Fund'), findsOne);
  });

  Future<void> editGoal(WidgetTester tester) async {
    await openApp(tester, engine);
    await tab(tester, 'Goals');
    await tapOn(tester, find.text(education));
    await tester.tap(find.byTooltip('More for this goal'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Edit goal').last);
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(EditableText).first, 'My own name');
    await tester.pumpAndSettle();
  }

  testWidgets('FEAT060 TC22 newer values stay until the owner saves again', (
    tester,
  ) async {
    await editGoal(tester);
    engine.changeGoal('g1', {'name': 'Newer name'});
    await tapOn(tester, find.text('Save changes'));
    expect(engine.goals['g1']!['name'], 'Newer name');
    expect(
      find.textContaining('Could not save the goal', findRichText: true),
      findsOne,
    );
    expect(find.text('My own name'), findsOne);
    await tapOn(tester, find.text('Try again'));
    expect(engine.goals['g1']!['name'], 'My own name');
    expect(engine.keysOf('updateGoal').toSet(), hasLength(2));
  });

  testWidgets('FEAT060 TC22 a goal that is gone leads back to the list', (
    tester,
  ) async {
    await editGoal(tester);
    engine.goals.remove('g1');
    await tapOn(tester, find.text('Save changes'));
    expect(find.text('GOALS (2)'), findsOne);
  });

  testWidgets('FEAT070 TC20 an archive without an answer leaves the goal', (
    tester,
  ) async {
    await openApp(tester, engine);
    await tab(tester, 'Goals');
    await tapOn(tester, find.text(education));
    engine.missing.add('archiveGoal');
    engine.next['getGoalDetail'] = [refuse(500, 'internalError')];
    await tester.tap(find.byTooltip('More for this goal'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Archive goal').last);
    await tester.pumpAndSettle(const Duration(milliseconds: 100));
    expect(goalPage, findsOne);
    expect(find.textContaining('Could not archive the goal'), findsOne);
  });

  testWidgets('FEAT088 TC59 the eye hides the amounts of every page', (
    tester,
  ) async {
    await openApp(tester, engine);
    await tab(tester, 'Portfolio');
    expect(find.textContaining('1,00,000'), findsWidgets);
    await tester.tap(find.byTooltip('Hide amounts'));
    await tester.pumpAndSettle();
    expect(find.textContaining('1,00,000'), findsNothing);
    expect(engine.hideAmounts, isTrue);
    await tab(tester, 'Goals');
    expect(find.textContaining('••••'), findsWidgets);
    expect(find.textContaining('1,02,880'), findsNothing);
  });
}
