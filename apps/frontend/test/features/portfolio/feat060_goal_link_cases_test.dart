// The cases of the spec FEAT-060 that had no test: a link that fails.

import 'dart:async';

import 'package:app/features/portfolio/presentation/state/portfolio_place.dart';
import 'package:flutter_test/flutter_test.dart';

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

  testWidgets('FEAT060 TC43 a link that fails leaves the bond without a goal', (
    tester,
  ) async {
    store.full = true;
    await open(tester, 'h2');
    await tapOn(tester, find.text('Attach to goal…'));
    await tapOn(tester, find.text('Child Education Fund').last);
    await tapOn(tester, find.text('Link to goal'));
    expect(find.text('Could not link the goal'), findsOneWidget);
    await tapOn(tester, find.text('Go back'));
    expect(store.one('h2').goal, isNull);
    expect(find.textContaining('Saved so far'), findsNothing);
    expect(find.text('Attach to goal…'), findsOneWidget);
  });

  testWidgets('FEAT060 TC58 two taps on Link to goal link once', (
    tester,
  ) async {
    await open(tester, 'h2');
    await tapOn(tester, find.text('Attach to goal…'));
    await tapOn(tester, find.text('Child Education Fund').last);
    final place = tester.getCenter(find.text('Link to goal'));
    final answer = store.wait = Completer<void>();
    await tester.tapAt(place);
    await tester.tapAt(place);
    store.wait = null;
    answer.complete();
    await tester.pumpAndSettle();
    expect(store.linked, hasLength(1));
    expect(find.text('Linked to goal'), findsOneWidget);
    expect(find.textContaining('Saved so far'), findsOneWidget);
    await tester.pump(const Duration(seconds: 4));
  });
}
