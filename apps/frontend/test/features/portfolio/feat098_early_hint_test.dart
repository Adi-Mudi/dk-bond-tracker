// The hint of a missed payout: the money may have come early (FE-D-70).
import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat098_payment_sheet_test.dart' show cementName, housingName, openCell;
import 'portfolio_examples.dart';
import 'portfolio_page.dart';

const _text =
    'No money this month? It may have come early. Check last month in your '
    'bank, and enter that day as Credit Date.';

void main() {
  setUpAll(loadFonts);
  late FakePortfolio store;
  setUp(() => store = FakePortfolio());

  final hint = find.text(_text, findRichText: true);

  testWidgets('FEAT098 TC87 it stands between the cycle and the card', (
    tester,
  ) async {
    await openCell(tester, store, housingName, 'Dec 2026');
    expect(hint, findsOneWidget);
    final box = find.ancestor(of: hint, matching: find.byType(Container)).first;
    final place = tester.getRect(box);
    expect((place.left, place.right), (16, 412 - 16));
    final cycle = tester.getRect(find.textContaining('Cycle 5 ·'));
    final card = tester.getRect(find.text('PAYMENT'));
    expect(place.top, greaterThan(cycle.bottom));
    expect(place.bottom, lessThan(card.top));
    final look = tester.widget<Container>(box).decoration! as BoxDecoration;
    expect(look.color, AppColor.warningSoft);
    expect((look.border! as Border).top.color, AppColor.warning);
    final bold = <String>[];
    tester
        .widget<Text>(find.textContaining('No money'))
        .textSpan!
        .visitChildren((one) {
          if (one.style?.fontWeight == FontWeight.w700) {
            bold.add((one as TextSpan).text!);
          }
          return true;
        });
    expect(bold, ['No money this month?']);
  });

  testWidgets('FEAT098 TC87 it is read at large letters in a small window', (
    tester,
  ) async {
    await openCell(
      tester,
      store,
      housingName,
      'Dec 2026',
      width: 320,
      letters: 2,
    );
    expect(hint, findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('FEAT098 TC88 not for an early exit, and back with the payment', (
    tester,
  ) async {
    await openCell(tester, store, housingName, 'Dec 2026');
    await tapOn(tester, find.text('Interest after TDS  ₹\u00a0720'));
    await tapOn(tester, find.text('Early exit').last);
    expect(find.text('EARLY EXIT'), findsOneWidget);
    expect(hint, findsNothing);
  });

  testWidgets('FEAT098 TC88 not for a payout that is still to come', (
    tester,
  ) async {
    await openCell(tester, store, cementName, 'Feb 2027');
    expect(hint, findsNothing);
    await tapOn(tester, find.text('I already got this payment'));
    expect(find.text('Edit Payment · Feb 2027'), findsOneWidget);
    expect(hint, findsNothing);
  });

  testWidgets('FEAT098 TC88 not for a month that is done', (tester) async {
    await openCell(tester, store, housingName, 'Nov 2026');
    expect(find.text('Payment · Nov 2026'), findsOneWidget);
    expect(hint, findsNothing);
  });

  testWidgets('FEAT098 TC88 not for a payout that the seller got', (
    tester,
  ) async {
    store.bonds.first.saved[month(2026, 12)] = const NotForMe();
    await openCell(tester, store, housingName, 'Dec 2026');
    expect(find.text('Not for me'), findsWidgets);
    expect(hint, findsNothing);
  });

  testWidgets('FEAT098 TC88 not for a month without a payout', (tester) async {
    await openCell(tester, store, cementName, 'Jan 2027');
    expect(hint, findsNothing);
  });
}
