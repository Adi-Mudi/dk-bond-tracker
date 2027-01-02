import 'dart:async';

import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'portfolio_examples.dart';
import 'portfolio_page.dart';

void main() {
  setUpAll(loadFonts);
  late FakePortfolio store;
  setUp(() => store = FakePortfolio());

  Future<void> open(WidgetTester tester, {bool hidden = false}) async {
    await openPortfolio(tester, store, hidden: hidden);
    await openPayouts(tester);
  }

  testWidgets(
    'FEAT095 TC4 FEAT099 this month first, then the next three, then back',
    (tester) async {
      await open(tester);
      double left(String text) => tester.getTopLeft(find.text(text)).dx;
      final order = [
        'Dec 2026',
        'Jan 2027',
        'Mar 2027',
        'Nov 2026',
        'Jan 2026',
      ];
      for (var at = 1; at < order.length; at++) {
        expect(left(order[at]), greaterThan(left(order[at - 1])));
      }
    },
  );

  testWidgets(
    'FEAT095 TC9 FEAT097 the total, its TDS, and the due amount apart',
    (tester) async {
      await open(tester);
      expect(find.text('₹\u00a067.50'), findsWidgets);
      expect(find.text('TDS ₹\u00a07.50'), findsOneWidget);
      expect(find.text('+ ₹\u00a0720 due'), findsOneWidget);
      expect(find.text('₹\u00a0787.50'), findsOneWidget);
    },
  );

  testWidgets('FEAT095 TC10 FEAT097 the total follows the search', (
    tester,
  ) async {
    await open(tester);
    await tapOn(tester, find.byTooltip('Search this page'));
    await tester.enterText(find.byType(TextField), 'housing');
    await tester.pumpAndSettle();
    expect(find.text('₹\u00a0787.50'), findsNothing);
    expect(find.text('1 bond'), findsOneWidget);
  });

  testWidgets('FEAT095 TC7 FEAT096 every kind of cell', (tester) async {
    final handle = tester.ensureSemantics();
    store.bonds.first.saved[month(2026, 8)] = const NotForMe();
    await open(tester);
    Finder inCell(String company, String month, String text) =>
        find.descendant(of: cell(company, month), matching: find.text(text));
    for (final (company, month, text) in [
      ('Example Housing Limited', 'Dec 2026', 'Due 15 Dec'),
      ('Example Housing Limited', 'Jan 2027', 'Scheduled 15 Jan'),
      ('Example Housing Limited', 'Nov 2026', '✓ ₹\u00a0720'),
      ('Example Housing Limited', 'Aug 2026', 'Bought 10 Aug'),
      ('Example Housing Limited', 'Aug 2026', 'Not for me'),
      ('Example Steel Limited', 'Nov 2026', 'Matured'),
      ('Example Steel Limited', 'Nov 2026', '✓ ₹\u00a030,180'),
      ('Example Energy Limited', 'Dec 2026', 'No payout'),
      ('Example Energy Limited', 'Apr 2026', 'Bought\n2 Apr'),
    ]) {
      expect(inCell(company, month, text), findsOneWidget, reason: text);
    }
    expect(
      find.bySemanticsLabel('Example Housing Limited, Jul 2026: not your bond'),
      findsOneWidget,
    );
    handle.dispose();
  });

  testWidgets('FEAT095 TC1 the names stay while the months move', (
    tester,
  ) async {
    await open(tester);
    final name = find.text('Example Housing Limited');
    final first = find.text('Dec 2026');
    final at = tester.getTopLeft(name).dx;
    final was = tester.getTopLeft(first).dx;
    await tester.drag(first, const Offset(-250, 0));
    await tester.pumpAndSettle();
    expect(tester.getTopLeft(name).dx, moreOrLessEquals(at));
    expect(tester.getTopLeft(first).dx, lessThan(was - 200));
    await tester.tap(name);
    await tester.pumpAndSettle();
    expect(find.text('RETURNS OVERVIEW'), findsOneWidget);
  });

  testWidgets('FEAT095 TC5 another year begins with January', (tester) async {
    await open(tester);
    await tapOn(tester, find.text('CY 2026'));
    await tapOn(tester, find.text('CY 2027').last);
    expect(
      tester.getTopLeft(find.text('Jan 2027')).dx,
      lessThan(tester.getTopLeft(find.text('Feb 2027')).dx),
    );
    expect(find.text('Dec 2026'), findsNothing);
  });

  testWidgets('FEAT095 TC14 FEAT117 hidden amounts are hidden in every cell', (
    tester,
  ) async {
    await open(tester, hidden: true);
    expect(find.textContaining('720'), findsNothing);
    expect(find.text('+ ₹\u00a0•••• due'), findsOneWidget);
  });

  testWidgets('FEAT095 TC11 loading and an error', (tester) async {
    await openPortfolio(tester, store);
    store
      ..wait = Completer()
      ..broken = true;
    await tester.tap(find.text('Payout Details'));
    await tester.pump();
    await tester.pump();
    expect(find.text('Cashflow Matrix'), findsNothing);
    store.wait!.complete();
    await tester.pumpAndSettle();
    expect(find.text('Could not load your portfolio'), findsOneWidget);
    store.broken = false;
    await tapOn(tester, find.text('Try again'));
    expect(find.text('Cashflow Matrix'), findsOneWidget);
  });

  testWidgets('FEAT095 TC26 no number in the tab while the table is missing', (
    tester,
  ) async {
    await openPortfolio(tester, store);
    expect(find.text('Holdings 5'), findsOneWidget);
    store.wait = Completer();
    await tester.tap(find.text('Payout Details'));
    await tester.pump();
    expect(find.text('Holdings'), findsOneWidget);
    store.broken = true;
    store.wait!.complete();
    await tester.pumpAndSettle();
    expect(find.text('Could not load your portfolio'), findsOneWidget);
    expect(find.text('Holdings'), findsOneWidget);
    store.broken = false;
    await tapOn(tester, find.text('Try again'));
    expect(find.text('Holdings 5'), findsOneWidget);
  });
}
