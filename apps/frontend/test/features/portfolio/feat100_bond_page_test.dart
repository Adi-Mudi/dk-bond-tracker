import 'dart:async';

import 'package:app/features/portfolio/domain/repositories/portfolio_repository.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'portfolio_examples.dart';
import 'portfolio_page.dart';

/// The value beside a name.
void expectRow(String name, String value) {
  final row = find
      .ancestor(of: find.text(name), matching: find.byType(MergeSemantics))
      .first;
  expect(
    find.descendant(of: row, matching: find.text(value)),
    findsOneWidget,
    reason: '$name: $value',
  );
}

void main() {
  setUpAll(loadFonts);
  late FakePortfolio store;
  setUp(() => store = FakePortfolio());

  Future<void> open(WidgetTester tester, String id) async {
    await openPortfolio(tester, store);
    state(tester).read(portfolioPlaceProvider.notifier).openBond(id);
    await tester.pumpAndSettle();
  }

  testWidgets('FEAT088 TC34 FEAT101 returns of Example Housing', (
    tester,
  ) async {
    await open(tester, 'h1');
    for (final text in [
      'Example Housing Limited',
      'Missed payout',
      'XIRR 7.72%',
      '₹\u00a02,880',
      '2.9% returned',
      'Still to get back: ₹\u00a097,120',
    ]) {
      expect(find.text(text), findsOneWidget, reason: text);
    }
  });

  testWidgets(
    'FEAT088 TC35 FEAT101 more than 100% came back; nothing is paid yet',
    (tester) async {
      await open(tester, 'h4');
      expect(find.text('106.6% returned'), findsOneWidget);
      expect(find.text('Still to get back: ₹\u00a00'), findsOneWidget);
      store.bonds.add(finance());
      state(tester).read(portfolioPlaceProvider.notifier).openBond('fin');
      await tester.pumpAndSettle();
      expect(find.text('XIRR —'), findsOneWidget);
    },
  );

  testWidgets('FEAT088 TC40 FEAT102 the rating since the purchase', (
    tester,
  ) async {
    await open(tester, 'h1');
    expectRow('Rating now', 'CRISIL A-');
    expectRow('Since your purchase', 'Not lowered');
    expectRow('Other agencies', 'No other rating');
    state(tester).read(portfolioPlaceProvider.notifier).openBond('h5');
    await tester.pumpAndSettle();
    expectRow('Since your purchase', 'CARE lowered it\nAA- to A+ in Nov 2026');
    expectRow('Other agencies', 'ICRA AA-');
    expect(
      find.text(
        'A lower rating means more risk for your money. '
        'Agencies differ: the lowest rating counts.',
      ),
      findsOneWidget,
    );
  });

  testWidgets('FEAT088 TC41 FEAT103 interest, purchase and facts', (
    tester,
  ) async {
    await open(tester, 'h1');
    for (final (name, value) in [
      ('Interest before TDS', '₹\u00a0800'),
      ('TDS (10% of the interest)', '− ₹\u00a080'),
      ('Interest after TDS', '₹\u00a0720'),
      ('Number of payouts', '12'),
      ('Interest after TDS, all together', '₹\u00a08,640'),
      ('Purchased Quantity', '100 bonds'),
      ('Invested Amount', '₹\u00a01,00,000'),
      ('Purchase Date', '10 Aug 2026'),
      ('Demat / Broker Ref', 'GoldenPi'),
      ('Issuer Type', 'NCD'),
      ('Payout Cycle', 'Monthly'),
      ('Interest Credit Day', '15th'),
      ('Listed', 'NSE / BSE'),
      ('Maturity Date', '15 Oct 2028'),
      ('Months left', '21 months'),
      ('Payouts received', '4 of 27'),
      ('Payouts due', '1 · 15 Dec 2026'),
      ('Pending payouts', '22'),
    ]) {
      expectRow(name, value);
    }
    expect(
      find.text(
        'This is only interest. Your principal of ₹\u00a01,00,000 comes back '
        'on 15 Oct 2028.',
      ),
      findsOneWidget,
    );
    expect(find.text('Broker in the Watchlist'), findsNothing);
  });

  testWidgets(
    'FEAT088 TC41 FEAT103 a finished bond, and one without an end date',
    (tester) async {
      await open(tester, 'h4');
      expect(find.text('INTEREST YOU WILL GET'), findsNothing);
      expect(find.text('Months left'), findsNothing);
      expect(find.text('Pending payouts'), findsNothing);
      expectRow('Payouts received', '11');
      store.bonds.add(bank());
      state(tester).read(portfolioPlaceProvider.notifier).openBond('bank');
      await tester.pumpAndSettle();
      expectRow('Maturity Date', 'No end date');
      expectRow('Months left', 'No end date');
      expectRow('Purchased Quantity', '1 bond');
      expect(find.textContaining('has no fixed day.'), findsOneWidget);
    },
  );

  testWidgets(
    'FEAT088 TC33 FEAT104 scheduled, then the newest, then Show older',
    (tester) async {
      await open(tester, 'h1');
      double top(String text) => tester.getTopLeft(find.text(text)).dy;
      expect(top('15 Jan 2027'), lessThan(top('15 Dec 2026')));
      expect(top('15 Dec 2026'), lessThan(top('15 Nov 2026')));
      expect(find.text('Enter payment'), findsOneWidget);
      expect(
        find.text('Latest'),
        findsNothing,
        reason: 'under a missed payout',
      );
      expect(find.text('15 Sep 2026'), findsNothing);
      await tapOn(tester, find.text('Show 2 older payments'));
      expect(find.text('15 Aug 2026'), findsOneWidget);
      state(tester).read(portfolioPlaceProvider.notifier).openBond('h3');
      await tester.pumpAndSettle();
      expect(find.text('Latest'), findsOneWidget);
      state(tester).read(portfolioPlaceProvider.notifier).openBond('h4');
      await tester.pumpAndSettle();
      expect(find.text('Latest'), findsNothing, reason: 'a finished bond');
    },
  );

  testWidgets('FEAT060 TC24 FEAT100 the goal card opens the goal', (
    tester,
  ) async {
    await open(tester, 'h1');
    expect(find.text('Saved so far ₹\u00a01,02,880'), findsOneWidget);
    await tapOn(tester, find.text('Child Education Fund'));
    expect(asked, ['goal g1']);
  });

  testWidgets(
    'FEAT060 TC24 FEAT100 linking a goal asks first and is done once',
    (tester) async {
      await open(tester, 'h2');
      Future<void> choose() async {
        await tapOn(tester, find.text('Attach to goal…'));
        expect(find.text('Emergency Fund'), findsNothing, reason: 'completed');
        await tapOn(tester, find.text('Child Education Fund').last);
      }

      await choose();
      expect(find.text('It cannot be changed later.'), findsOneWidget);
      await tapOn(tester, find.text('Go back'));
      expect(store.linked, isEmpty);
      store.full = true;
      await choose();
      await tapOn(tester, find.text('Link to goal'));
      expect(find.text('Could not link the goal'), findsOneWidget);
      store.full = false;
      await tapOn(tester, find.text('Link to goal'));
      expect(store.linked, [('h2', 'g1', 'key-2'), ('h2', 'g1', 'key-2')]);
      expect(find.text('Linked to goal'), findsOneWidget);
      expect(find.textContaining('Saved so far'), findsOneWidget);
      await tester.pump(const Duration(seconds: 4));
    },
  );

  testWidgets('FEAT060 TC24 FEAT100 two goals of one name show their months', (
    tester,
  ) async {
    store.goals['g4'] = (
      name: 'child education fund',
      from: month(2027, 1),
      to: month(2029, 1),
      state: store.goals['g1']!.state,
    );
    await open(tester, 'h2');
    await tapOn(tester, find.text('Attach to goal…'));
    expect(
      find.text('Child Education Fund · Jul 2026 to Oct 2028'),
      findsOneWidget,
    );
    expect(find.text('Family Vacation 2027'), findsOneWidget);
  });

  testWidgets('FEAT060 TC26 FEAT100 no open goal leads to Goals', (
    tester,
  ) async {
    store.goals.clear();
    await open(tester, 'h2');
    await tapOn(tester, find.text('Go to Goals'));
    expect(asked, ['goals']);
  });

  testWidgets('FEAT088 TC48 FEAT114 Sync this bond: done, too early, failed', (
    tester,
  ) async {
    await open(tester, 'h1');
    final button = find.text('Sync this bond');
    await tapOn(tester, button);
    expect(find.text('Synced. Nothing changed.'), findsOneWidget);
    store.refreshed = const RefreshTooEarly(42);
    await tapOn(tester, button);
    expect(
      find.text('Synced just now. Tap Sync again in 42 seconds.'),
      findsOneWidget,
    );
    await tester.pump(const Duration(seconds: 4));
    store.refreshed = const RefreshFailed();
    await tapOn(tester, button);
    expect(find.text('Could not sync'), findsOneWidget);
    expect(find.textContaining('facts from 28 Dec 2026.'), findsOneWidget);
    await tapOn(tester, find.text('Dismiss'));
    expect(find.text('Could not sync'), findsNothing);
  });

  testWidgets('FEAT088 TC48 FEAT100 loading and an error of one bond', (
    tester,
  ) async {
    await openPortfolio(tester, store);
    store.wait = Completer();
    await tester.tap(find.text('Example Housing Limited'));
    await tester.pump();
    await tester.pump();
    expect(find.text('RETURNS OVERVIEW'), findsNothing);
    store.broken = true;
    store.wait!.complete();
    await tester.pumpAndSettle();
    expect(find.text('Could not load this bond'), findsOneWidget);
    store.broken = false;
    await tapOn(tester, find.text('Try again'));
    expect(find.text('RETURNS OVERVIEW'), findsOneWidget);
  });

  testWidgets(
    'FEAT088 TC50 FEAT100 opened from a goal, Back leads to the goal',
    (tester) async {
      await openPortfolio(tester, store);
      state(tester)
          .read(portfolioPlaceProvider.notifier)
          .openBond('h1', toGoal: () => asked.add('goal g1'));
      await tester.pumpAndSettle();
      expect(find.text('Goal'), findsOneWidget);
      await tapOn(tester, find.byTooltip('Back'));
      expect(asked, ['goal g1']);
      expect(find.text('Holdings 5'), findsOneWidget);
    },
  );
}
