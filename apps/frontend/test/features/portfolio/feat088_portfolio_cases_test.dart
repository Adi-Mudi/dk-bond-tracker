// The cases of the spec FEAT-088 that had no test: a new start, ratings, a sold bond.

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/usecases/holding_filter.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../close_app.dart';
import 'feat100_bond_page_test.dart' show expectRow;
import 'portfolio_examples.dart';
import 'portfolio_page.dart';

void main() {
  setUpAll(loadFonts);
  late FakePortfolio store;
  setUp(() => store = FakePortfolio());

  Future<void> open(WidgetTester tester, String id) async {
    await openPortfolio(tester, store);
    state(tester).read(portfolioPlaceProvider.notifier).openBond(id);
    await tester.pumpAndSettle();
  }

  Future<void> goTo(WidgetTester tester, String id) async {
    state(tester).read(portfolioPlaceProvider.notifier).openBond(id);
    await tester.pumpAndSettle();
  }

  testWidgets('FEAT088 TC42 a sold bond with a payout that is still due', (
    tester,
  ) async {
    store.one('h1').saved
      ..remove(month(2026, 10))
      ..[month(2026, 11)] = EarlyExit(
        on: DateTime.utc(2026, 11, 20),
        proceedsMinor: 9850000,
        reason: ExitReason.marketSale,
        remark: 'Sold',
      );
    await open(tester, 'h1');
    expectRow('Payouts due', '1 · 15 Oct 2026');
    expect(
      tester.widget<Text>(find.text('1 · 15 Oct 2026')).style?.color,
      AppColor.error,
    );
  });

  testWidgets('FEAT088 TC42 a payout of the seller is not counted', (
    tester,
  ) async {
    store.one('h1').saved[month(2026, 8)] = const NotForMe();
    await open(tester, 'h1');
    expectRow('Payouts received', '3 of 26');
  });

  testWidgets('FEAT088 TC43 raised again by CARE, or raised by ICRA alone', (
    tester,
  ) async {
    ExampleBond rated(String id, RatingFall? fall) => ExampleBond(
      id: id,
      company: 'Example $id Limited',
      isin: 'INE000R07104',
      agency: 'CARE',
      rating: fall == null ? 'AA-' : fall.to,
      coupon: 920,
      faceValue: 1000,
      cycle: PayoutCycle.halfYearly,
      type: IssuerType.corporateBond,
      endsOn: DateTime.utc(2029, 9, 25),
      creditDay: 25,
      quantity: 20,
      boughtOn: DateTime.utc(2026, 4, 2),
      broker: 'GoldenPi',
      fall: fall,
      others: const [(agency: 'ICRA', rating: 'AA')],
    );
    store.bonds
      ..add(rated('back', null))
      ..add(rated('low', energy().fall));
    await open(tester, 'back');
    expectRow('Since your purchase', 'Not lowered');
    expect(find.text('Rating lowered'), findsNothing);
    await goTo(tester, 'low');
    expect(find.text('Rating lowered'), findsWidgets);
    expectRow('Since your purchase', 'CARE lowered it\nAA- to A+ in Nov 2026');
  });

  test('FEAT088 TC44 the filter Broker offers names, never a demat number', () {
    HeldBond of(String id, String broker, String ref) => HeldBond(
      id: id,
      company: id,
      isin: id,
      investedMinor: 1,
      state: BondState.onGoing,
      payoutLabel: PayoutLabel.next,
      broker: broker,
      brokerRef: ref,
    );
    expect(
      countsOf([
        of('a', 'IndiaBonds', 'Zerodha-Kite'),
        of('b', 'Grip', '1208160012345678'),
      ], FilterPart.broker),
      {'Zerodha-Kite': 1, 'Grip': 1},
    );
  });

  testWidgets('FEAT088 TC61 no Latest on a finished and on a missed bond', (
    tester,
  ) async {
    await open(tester, 'h4');
    expect(find.text('Latest'), findsNothing);
    await goTo(tester, 'h1');
    expect(find.text('Latest'), findsNothing);
    expect(find.text('Due'), findsOneWidget);
    expect(find.text('Enter payment'), findsOneWidget);
  });

  testWidgets('FEAT088 TC64 after a new start the list shows at its start', (
    tester,
  ) async {
    await openPortfolio(tester, store);
    final top = tester.getTopLeft(find.text('Holdings 5'));
    await openBond(tester, 'Example Energy Limited');
    expect(find.text('RETURNS OVERVIEW'), findsOneWidget);
    await closeApp(tester);
    await openPortfolio(tester, store);
    expect(find.text('RETURNS OVERVIEW'), findsNothing);
    expect(tester.getTopLeft(find.text('Holdings 5')), top);
    expect(find.text('Showing 5 of 5'), findsOneWidget);
  });
}
