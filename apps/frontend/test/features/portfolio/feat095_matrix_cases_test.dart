// The cases of the spec FEAT-095 that had no test: no bond, a late answer.

import 'dart:async';

import 'package:app/features/portfolio/domain/entities/cashflow.dart';
import 'package:app/features/portfolio/presentation/widgets/choice_box.dart';
import 'package:flutter_test/flutter_test.dart';

import 'portfolio_examples.dart';
import 'portfolio_page.dart';

/// Each year of the table can wait for itself.
class SlowYears extends FakePortfolio {
  final Map<int, Completer<void>> waits = {};

  @override
  Future<CashflowYear> cashflow(int year) async {
    await waits[year]?.future;
    return super.cashflow(year);
  }
}

void main() {
  setUpAll(loadFonts);
  late FakePortfolio store;
  setUp(() => store = FakePortfolio());

  testWidgets('FEAT095 TC12 Try again shows the table', (tester) async {
    await openPortfolio(tester, store);
    store.broken = true;
    await openPayouts(tester);
    expect(find.text('Cashflow Matrix'), findsNothing);
    store.broken = false;
    await tapOn(tester, find.text('Try again'));
    expect(find.text('Cashflow Matrix'), findsOneWidget);
    expect(find.text('₹\u00a0787.50'), findsOneWidget);
  });

  testWidgets('FEAT095 TC19 Payout Details without a bond', (tester) async {
    store = FakePortfolio([]);
    await openPortfolio(tester, store);
    await openPayouts(tester);
    expect(find.text('No holdings in your portfolio yet'), findsOneWidget);
    expect(find.text('Holdings 0'), findsOneWidget);
    expect(find.text('Cashflow Matrix'), findsNothing);
  });

  testWidgets('FEAT095 TC21 a late answer does not change the chosen year', (
    tester,
  ) async {
    final slow = SlowYears();
    await openPortfolio(tester, slow);
    await openPayouts(tester);
    slow.waits
      ..[2027] = Completer()
      ..[2028] = Completer();
    // Two taps before the next frame: while a year loads, its box is not there.
    final years = tester.widget<ChoiceBox<int>>(
      find.ancestor(
        of: find.text('CY 2026'),
        matching: find.byType(ChoiceBox<int>),
      ),
    );
    years.onChosen(2027);
    await tester.pump();
    years.onChosen(2028);
    await tester.pump();
    expect(find.text('Cashflow Matrix'), findsNothing);
    slow.waits[2028]!.complete();
    await tester.pumpAndSettle();
    expect(find.text('CY 2028'), findsOneWidget);
    expect(find.text('Jan 2028'), findsOneWidget);
    slow.waits[2027]!.complete();
    await tester.pumpAndSettle();
    expect(find.text('CY 2028'), findsOneWidget);
    expect(find.text('Jan 2028'), findsOneWidget);
    expect(find.text('Jan 2027'), findsNothing);
  });
}
