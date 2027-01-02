// The ways of a move through the whole app: Details, the form, Goals and back,
// the Portfolio, and the Watchlist without the bond (FEAT-033 AC-1, 3, 6, 7).
// The engine of Portfolio and Goals answers as the contract says; the
// Watchlist is a stand-in, and real_move_test.dart asks the real engine.
import 'dart:async';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/router/amounts_shown.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_frame.dart';
import 'package:app/features/goals/presentation/state/goals_reading.dart';
import 'package:app/features/goals/presentation/widgets/goal_list.dart';
import 'package:app/features/portfolio/presentation/state/holding_view.dart';
import 'package:app/features/portfolio/presentation/state/today.dart';
import 'package:app/features/watchlist/data/repositories/move_store.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/move_repository.dart';
import 'package:app/features/watchlist/presentation/state/isin_lookup.dart';
import 'package:app/features/watchlist/presentation/state/move_desk.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_view.dart';
import 'package:app/features/watchlist/presentation/widgets/move_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/remove_window.dart';
import 'package:app/features/watchlist/presentation/widgets/saved_groups.dart';
import 'package:app/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'connect_test.dart' show back, open, tab;
import 'core/network/contract_engine.dart';
import 'features/watchlist/move_host.dart';
import 'features/watchlist/watchlist_fake.dart';

const finance = 'Example Finance Limited';
final late = DateTime.utc(2026, 12, 28);
final details = find.byType(SavedGroups);
final form = find.byType(MoveBond);

const _tiers = {
  'infra': BondTier.danger,
  'power': BondTier.maturing,
  'old': BondTier.matured,
};

SavedBond water() =>
    entry('water', company: 'Example Water Limited', isin: 'INE000U01239');

/// What a screen reader or an eye finds at the top of the Watchlist.
final _top = find.byType(Ledger);

WatchedBond _row(SavedBond bond) => WatchedBond(
  id: bond.id,
  isin: bond.isin,
  companyKey: bond.site.company!.toLowerCase(),
  company: bond.site.company,
  tier: _tiers[bond.id] ?? BondTier.watching,
  ratingLowered: bond.id == 'infra',
  expectedYield: bond.input.expectedYield,
  broker: bond.input.broker,
  payoutCycle: bond.site.payoutCycle,
  maturityDate: bond.site.maturityDate,
);

/// A Watchlist and a Portfolio that change with a move, as in the engine.
class Both extends FakeMoves {
  Both(List<SavedBond> bonds) {
    for (final bond in bonds) {
      list.stored[bond.id] = bond;
    }
    _show();
  }

  final list = FakeWatchlist();
  final engine = ContractEngine();

  void _show() => list.pages = [
    LedgerPage(
      rows: [for (final bond in list.stored.values) _row(bond)],
      watching: list.stored.length,
      lowered: list.stored.containsKey('infra') ? 1 : 0,
      groups: {
        for (final tier in BondTier.values)
          tier: [
            for (final id in list.stored.keys)
              if ((_tiers[id] ?? BondTier.watching) == tier) id,
          ].length,
      },
    ),
  ];

  /// Every entry of the same ISIN leaves the Watchlist.
  void leave(String bondId) {
    final isin = list.stored[bondId]!.isin;
    gone.addAll([
      for (final bond in list.stored.values)
        if (bond.isin == isin) bond.id,
    ]);
    list.stored.removeWhere((_, bond) => bond.isin == isin);
    _show();
  }

  @override
  Future<List<OpenGoal>> openGoals() async => [
    for (final one in engine.goals.values)
      if (one['status'] == 'active')
        goal(one['id']! as String, name: one['name']! as String),
  ];

  @override
  Future<MoveOutcome> move(
    String bondId,
    BondMove move, {
    required String key,
  }) async {
    final moved = list.stored[bondId];
    final answer = await super.move(bondId, move, key: key);
    if (answer is! Moved || moved == null) return answer;
    engine.bonds.add(
      housingBond({
        'id': bondId,
        'isin': moved.isin,
        'company': moved.site.company,
        'companyKey': moved.site.company!.toLowerCase(),
        'name': moved.site.company,
        'status': 'On-going',
        'dangerReason': null,
        'brokerRef': move.brokerRef,
        'goalId': move.goalId,
      }),
    );
    leave(bondId);
    return answer;
  }
}

Future<void> openApp(WidgetTester tester, Both both) async {
  tester.view
    ..physicalSize = const Size(412, 915)
    ..devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  var key = 0;
  await tester.pumpWidget(
    StateScope(
      overrides: [
        apiProvider.overrideWithValue(both.engine.api()),
        eyeMemoryProvider.overrideWithValue(EyeMemory(both.engine.api())),
        watchlistRepositoryProvider.overrideWithValue(both.list),
        moveRepositoryProvider.overrideWithValue(both),
        nowProvider.overrideWithValue(() => now),
        newKeyProvider.overrideWithValue(() => 'key ${++key}'),
        todayProvider.overrideWithValue(() => today),
        goalsClockProvider.overrideWithValue(() => now),
      ],
      child: DkBondAlertApp(
        startEngine: () async => '1.0.0',
        unlock: (_, {required tapped}) async => true,
      ),
    ),
  );
  await tester.pumpAndSettle();
  await tab(tester, 'Watchlist');
}

/// Opens the form of the first entry of [company], over its Details.
Future<void> openForm(WidgetTester tester, String company) async {
  await tapOn(tester, find.text(company).first);
  expect(details, findsOne);
  await tapOn(tester, moveButton);
  expect(form, findsOne);
}

/// Fills the form with a day that has no old payout, and says yes.
Future<void> moveNow(WidgetTester tester) async {
  await fill(tester, on: late);
  await tapMove(tester);
  await tester.tap(moveButton.last);
  await tester.pumpAndSettle();
}

StateBox stateOf(WidgetTester tester) => StateScope.containerOf(
  tester.element(find.byType(AppFrame)),
  listen: false,
);

void main() {
  setUpAll(loadFonts);

  late Both both;
  setUp(() => both = Both([atGrip(), atZerodha(), power(), infra(), old()]));

  testWidgets('FEAT033 AC1 TC1 the button of the Details opens the form', (
    tester,
  ) async {
    await openApp(tester, both);
    await openForm(tester, finance);
    expect(find.text('INE000X01234'), findsOne);
    expect(find.textContaining('9.75%'), findsOne);
    expect(find.textContaining('Broker: Grip'), findsOne);
    await fill(tester);
    expect(find.textContaining('still needed'), findsNothing);
    await back(tester);
    expect(details, findsOne);
    await tapOn(tester, moveButton);
    expect(
      tester.widget<TextField>(box('Purchased Quantity')).controller!.text,
      '100',
      reason: 'the typed values stay',
    );
  });

  testWidgets('FEAT033 AC3 TC19 to a goal and back to the waiting move', (
    tester,
  ) async {
    await openApp(tester, both);
    await openForm(tester, finance);
    await fill(tester);
    await tapOn(tester, find.text('Update goals →'));
    expect(open(tester), 3);
    expect(find.text('Your move is waiting'), findsOne);
    await tapOn(tester, find.byType(GoalCard).first);
    expect(find.text('Linked Bonds'), findsOne, reason: 'the page of a goal');
    expect(find.text('Your move is waiting'), findsOne);
    await tapOn(tester, find.text('← Back to Move to Portfolio'));
    expect(open(tester), 2);
    for (final (name, text) in [
      ('Purchased Quantity', '100'),
      ('Invested Amount', '1,00,000'),
      ('Demat / Broker Ref', 'Grip'),
    ]) {
      expect(
        tester.widget<TextField>(box(name)).controller!.text,
        text,
        reason: name,
      );
    }
    expect(find.text('10 Jan 2026'), findsOne);
    await tab(tester, 'Goals');
    expect(find.text('Your move is waiting'), findsNothing);
  });

  testWidgets('FEAT033 TC103 the question never opens over another tab', (
    tester,
  ) async {
    await openApp(tester, both);
    await openForm(tester, finance);
    await fill(tester, on: late);
    final answer = Completer<void>();
    both.hold = () => answer.future;
    await tapMove(tester);
    await tab(tester, 'Goals');
    answer.complete();
    await tester.pumpAndSettle();
    expect(find.text('Go back'), findsNothing);
    expect(open(tester), 3);
    both.hold = null;
    await tab(tester, 'Watchlist');
    await openForm(tester, finance);
    await tapMove(tester);
    expect(find.text('Go back'), findsOne);
  });

  testWidgets('FEAT033 AC6 TC61 an entry that was moved meanwhile', (
    tester,
  ) async {
    both.outcomes = [const MoveNotFound()];
    await openApp(tester, both);
    await openForm(tester, finance);
    await fill(tester, on: late);
    await tapMove(tester);
    both.leave('grip');
    final reads = both.list.reads;
    await tester.tap(moveButton.last);
    await tester.pumpAndSettle();
    expect(find.text('Could not move the bond'), findsOne);
    expect(both.list.reads, greaterThan(reads));
    await tab(tester, 'Watchlist');
    expect(find.text('Example Power Limited'), findsOne);
    expect(find.text(finance), findsNothing);
  });

  testWidgets('FEAT033 AC7 TC63 the moved bond stands in the Portfolio', (
    tester,
  ) async {
    both = Both([atGrip(), atZerodha(), power(), infra(), old(), water()]);
    await openApp(tester, both);
    expect(find.text('All 6'), findsOne);
    stateOf(tester).read(holdingViewProvider.notifier).search('nothing');
    await openForm(tester, finance);
    await moveNow(tester);
    expect(both.sent, hasLength(1));
    expect(open(tester), 1);
    expect(find.text('Holdings 3'), findsOne, reason: 'all groups again');
    expect(find.text('Moved to Portfolio'), findsOne);
    await tester.scrollUntilVisible(
      find.text(finance),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    await tester.pump(const Duration(seconds: 5));
    await tab(tester, 'Watchlist');
    expect(details, findsNothing);
    for (final text in ['4', '1', 'All 4', 'Watching 1']) {
      expect(
        find.descendant(of: _top, matching: find.text(text)),
        findsAtLeast(1),
        reason: text,
      );
    }
    expect(find.text(finance), findsNothing, reason: 'both entries are gone');
    expect(stateOf(tester).read(moveDraftsProvider).find('grip'), isNull);
    await tester.tap(find.byType(FloatingActionButton));
    await tester.pumpAndSettle();
    expect(find.text('LEDGER 4'), findsOne);
  });

  testWidgets('FEAT033 AC7 TC70 the last entry leaves an empty Watchlist', (
    tester,
  ) async {
    both = Both([atGrip()]);
    await openApp(tester, both);
    await openForm(tester, finance);
    await moveNow(tester);
    await tester.pump(const Duration(seconds: 5));
    await tab(tester, 'Watchlist');
    expect(find.text('No bonds in your watchlist yet'), findsOne);
    expect(find.text('nothing yet'), findsOne);
    expect(details, findsNothing);
    expect(form, findsNothing);
  });

  testWidgets('FEAT033 AC6 TC62 a removed bond ends its detour and its draft', (
    tester,
  ) async {
    await openApp(tester, both);
    await openForm(tester, finance);
    await fill(tester);
    await tapOn(tester, find.text('Update goals →'));
    await tab(tester, 'Watchlist');
    await tab(tester, 'Watchlist');
    await tapOn(tester, find.text(finance).first);
    await tapOn(tester, find.byTooltip('More actions'));
    await tapOn(tester, find.text('Remove from Watchlist'));
    final state = stateOf(tester);
    expect(state.read(moveDraftsProvider).find('grip'), isNotNull);
    await remove(tester);
    expect(both.list.removed, ['grip']);
    expect(state.read(moveDraftsProvider).find('grip'), isNull);
    expect(state.read(moveDetourProvider), isNull);
  });
}

/// Types the ISIN and holds the button for its two seconds.
Future<void> remove(WidgetTester tester) async {
  final typed = find.descendant(
    of: find.byType(Dialog),
    matching: find.byType(TextField),
  );
  for (var end = 1; end <= atGrip().isin.length; end++) {
    await tester.enterText(typed, atGrip().isin.substring(0, end));
  }
  await tester.pumpAndSettle();
  final hold = find.byType(HoldButton);
  await tester.ensureVisible(hold);
  await tester.pumpAndSettle();
  final finger = await tester.startGesture(tester.getCenter(hold));
  for (var at = 0; at < 120; at++) {
    await tester.pump(const Duration(milliseconds: 20));
  }
  await finger.up();
  await tester.pumpAndSettle();
}
