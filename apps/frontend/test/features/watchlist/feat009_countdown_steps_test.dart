@Tags(['feat009'])
library;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_countdown_test.dart' show number, over, ring, waits;
import 'feat009_fetch_test.dart'
    show
        FakeEngine,
        answer,
        company,
        fetch,
        fetchIsin,
        isinField,
        ok,
        openAddForm,
        problem,
        retry;

const stateBank = 'INE062A08413';
const shriram = 'INE721A07NU1';
const gujarat = 'INE354H07130';

/// The board watchlist_fetch_countdown_steps.html, picture by picture.
void main() {
  late FakeEngine engine;
  setUp(() => engine = FakeEngine((_) async => problem(502, 'fetchFailed')));

  bool canFetch(WidgetTester tester) =>
      tester.widget<FilledButton>(fetch).onPressed != null;

  void counting(WidgetTester tester, int left) {
    expect(find.text('No answer'), findsOne);
    expect(find.text(waits(left)), findsOne);
    expect(number(left), findsOne);
    expect(
      tester.widget<CircularProgressIndicator>(ring).value,
      closeTo(left / 60, 0.0001),
    );
    expect(canFetch(tester), isFalse);
  }

  Future<void> untilZero(WidgetTester tester) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, stateBank);
    await tester.pumpAndSettle();
    counting(tester, 60);
    for (final (isin, left) in [
      (shriram, 45),
      (gujarat, 30),
      (stateBank, 15),
    ]) {
      await tester.enterText(isinField, isin);
      await tester.pump(const Duration(seconds: 15));
      counting(tester, left);
      expect(find.text(isin), findsOne);
    }
    await tester.pump(const Duration(seconds: 15));
    expect(find.text('No answer'), findsOne);
    expect(find.text(over), findsOne);
    expect(ring, findsNothing);
    expect(retry, findsNothing);
    expect(canFetch(tester), isTrue);
    await tester.pump(const Duration(minutes: 5));
    expect(engine.lookups, 1);
  }

  Future<void> tapFetch(WidgetTester tester) async {
    await tester.tap(fetch);
    await tester.pumpAndSettle();
    expect(engine.lookups, 2);
  }

  String asked() => engine.seen.last.url.queryParameters['isin']!;

  testWidgets('FEAT009 XC44 TC190 pictures 1 to 5 and 6a: the bond is found', (
    tester,
  ) async {
    await untilZero(tester);
    engine.reply = (_) async => ok(answer(stateBank));
    await tapFetch(tester);
    expect(asked(), stateBank);
    expect(find.text('Found'), findsOne);
    expect(find.text('No answer'), findsNothing);
    expect(company, findsOne);
  });

  testWidgets('FEAT009 XC44 TC190 picture 6b: again no answer counts from 60', (
    tester,
  ) async {
    await untilZero(tester);
    await tapFetch(tester);
    counting(tester, 60);
    await tester.pump(const Duration(seconds: 1));
    counting(tester, 59);
  });

  testWidgets('FEAT009 XC44 TC191 Fetch asks for the ISIN in the field', (
    tester,
  ) async {
    await openAddForm(tester, engine);
    await fetchIsin(tester, stateBank);
    await tester.pumpAndSettle();
    await tester.enterText(isinField, gujarat);
    await tester.pump(const Duration(seconds: 60));
    expect(engine.lookups, 1);
    engine.reply = (_) async => ok(answer(gujarat));
    await tapFetch(tester);
    expect(asked(), gujarat);
    expect(find.text('Found'), findsOne);
  });
}
