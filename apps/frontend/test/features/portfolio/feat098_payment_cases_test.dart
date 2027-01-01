// The cases of the spec FEAT-098 that had no test: days, chips, the background.

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../close_app.dart';
import 'feat098_payment_sheet_test.dart' show housingName, openCell, type;
import 'portfolio_examples.dart';
import 'portfolio_page.dart';

void main() {
  setUpAll(loadFonts);
  late FakePortfolio store;
  setUp(() => store = FakePortfolio());

  testWidgets('FEAT098 TC42 late, early and on the day', (tester) async {
    await openCell(tester, store, housingName, 'Dec 2026');
    var shown = '15 Dec 2026';
    for (final (day, words) in [
      (17, '2 days late'),
      (14, '1 day early'),
      (15, 'on the day'),
    ]) {
      await tapOn(tester, find.text(shown).last);
      await tester.tap(find.text('$day'));
      await tester.tap(find.text('OK'));
      await tester.pumpAndSettle();
      expect(find.text('Scheduled 15 Dec 2026 · $words'), findsOneWidget);
      shown = '$day Dec 2026';
    }
  });

  testWidgets('FEAT098 TC43 the two ways to take the planned amount', (
    tester,
  ) async {
    await openCell(tester, store, housingName, 'Dec 2026');
    Finder typed(String amount) => find.descendant(
      of: find.byType(EditableText),
      matching: find.text(amount),
    );
    String amount() => tester
        .widget<EditableText>(find.byType(EditableText).first)
        .controller
        .text;
    expect(typed('720'), findsNothing);
    await tapOn(tester, find.text('After TDS ₹\u00a0720'));
    expect(amount(), '720');
    expect(find.textContaining('Interest after TDS'), findsWidgets);
    await tapOn(tester, find.text('Without TDS ₹\u00a0800'));
    expect(amount(), '800');
    expect(find.textContaining('Gross interest'), findsWidgets);
  });

  testWidgets(
    'FEAT098 TC48 the background keeps the amount, a start does not',
    (tester) async {
      await openCell(tester, store, housingName, 'Dec 2026');
      await type(tester, 'e.g. 720', '650');
      for (final now in [
        AppLifecycleState.inactive,
        AppLifecycleState.hidden,
        AppLifecycleState.paused,
        AppLifecycleState.hidden,
        AppLifecycleState.inactive,
        AppLifecycleState.resumed,
      ]) {
        tester.binding.handleAppLifecycleStateChanged(now);
      }
      await tester.pumpAndSettle();
      expect(find.text('650'), findsOneWidget);
      await closeApp(tester);
      await openCell(tester, store, housingName, 'Dec 2026');
      expect(find.text('Edit Payment · Dec 2026'), findsOneWidget);
      expect(find.text('650'), findsNothing);
      expect(store.sent, isEmpty);
    },
  );
}
