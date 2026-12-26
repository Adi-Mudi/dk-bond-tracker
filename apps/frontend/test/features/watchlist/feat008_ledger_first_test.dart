import 'package:app/features/watchlist/presentation/state/watchlist_view.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, found, isinField, ok, openAddForm;

const ledger = 'Your watched bonds will appear here.';
final form = find.text('Quick ISIN Lookup');
final addTab = find.text('ADD FORM');
final ledgerTab = find.text('LEDGER');
final plus = find.byType(FloatingActionButton);

Future<void> tap(WidgetTester tester, Finder what) async {
  await tester.tap(what);
  await tester.pumpAndSettle();
}

Future<void> back(WidgetTester tester) async {
  await tester.binding.handlePopRoute();
  await tester.pumpAndSettle();
}

void expectFirstPage() {
  expect(find.text(ledger), findsOne);
  expect(form, findsNothing);
  expect(addTab, findsNothing);
  expect(ledgerTab, findsNothing);
  expect(plus, findsOne);
}

void expectForm() {
  expect(form, findsOne);
  expect(addTab, findsOne);
  expect(ledgerTab, findsOne);
  expect(plus, findsNothing);
}

void expectLedgerTab() {
  expect(find.text(ledger), findsOne);
  expect(form, findsNothing);
  expect(addTab, findsOne);
  expect(ledgerTab, findsOne);
  expect(plus, findsNothing);
}

void main() {
  late FakeEngine engine;
  setUp(() => engine = FakeEngine((_) async => ok(answer(found))));
  Finder menu(String name) => find.text(name).last;

  test(
    'FEAT-008 TC-1 a: after a fresh start Watchlist shows the ledger first',
    () {
      final app = ProviderContainer();
      addTearDown(app.dispose);
      expect(app.read(watchlistViewProvider), WatchlistView.first);
    },
  );

  testWidgets(
    'FEAT-008 TC-1 b TC-2: only the ledger shows first; plus opens the form with both tabs',
    (tester) async {
      await openAddForm(tester, engine, beforeAdd: expectFirstPage);
      expectForm();
    },
  );

  testWidgets(
    'FEAT-008 TC-3: LEDGER keeps both tabs and ADD FORM shows the typed ISIN again',
    (tester) async {
      await openAddForm(tester, engine);
      await tester.enterText(isinField, found);
      await tap(tester, ledgerTab);
      expectLedgerTab();
      await tap(tester, addTab);
      expectForm();
      expect(find.text(found), findsOne);
    },
  );

  testWidgets('FEAT-008 TC-4: every way back to Watchlist shows the ledger', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    for (final tab in [addTab, ledgerTab]) {
      await tap(tester, tab);
      await tap(tester, menu('Dashboard'));
      await tap(tester, menu('Watchlist'));
      expectFirstPage();
      for (final page in ['Portfolio', 'Goals']) {
        await tap(tester, plus);
        await tap(tester, menu(page));
        await tap(tester, menu('Watchlist'));
        expectFirstPage();
      }
      for (final page in ['Search', 'Settings', 'About']) {
        await tap(tester, plus);
        await tap(tester, menu('More'));
        await tap(tester, menu(page));
        await tap(tester, menu('Watchlist'));
        expectFirstPage();
      }
      await tap(tester, plus);
      await tap(tester, find.byTooltip('Alerts'));
      await tap(tester, menu('Watchlist'));
      expectFirstPage();
      await tap(tester, plus);
      await tap(tester, menu('Watchlist'));
      expectFirstPage();
      await tap(tester, plus);
    }
  });

  testWidgets('FEAT-008 TC-5: Back goes form, LEDGER, first page, Dashboard', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await back(tester);
    expectLedgerTab();
    await back(tester);
    expectFirstPage();
    await back(tester);
    expect(find.text(ledger), findsNothing);
    expect(plus, findsOne);
  });

  testWidgets(
    'FEAT-008 TC-6: plus on Dashboard and Portfolio opens the form, on Goals not',
    (tester) async {
      await openAddForm(tester, engine);
      for (final page in ['Dashboard', 'Portfolio']) {
        await tap(tester, menu(page));
        expect(plus, findsOne);
        await tap(tester, plus);
        expectForm();
      }
      await tap(tester, menu('Goals'));
      await tap(tester, plus);
      expect(form, findsNothing);
      await tap(tester, menu('Watchlist'));
      expectFirstPage();
    },
  );
}
