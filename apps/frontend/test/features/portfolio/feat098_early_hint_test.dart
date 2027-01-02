// traces: FEAT-098
// The hint above the payment of a missed payout (FE-D-70): where it shows,
// where not, and that nothing else moves.
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat098_payment_sheet_test.dart';
import 'portfolio_examples.dart';
import 'portfolio_page.dart';

const title = 'No money this month?';
const help =
    'It may have come early. Check last month in your bank, and enter that '
    'day as Credit Date.';
final hint = find.text('$title $help', findRichText: true);

void main() {
  setUpAll(loadFonts);
  late FakePortfolio store;
  setUp(() => store = FakePortfolio());

  Finder box() =>
      find.ancestor(of: hint, matching: find.byType(DecoratedBox)).first;

  testWidgets('FEAT098 TC87 the hint stands above a missed payout', (
    tester,
  ) async {
    await openCell(tester, store, housingName, 'Dec 2026');
    expect(hint, findsOneWidget);
    final bold = <String>[];
    tester.widget<RichText>(hint).text.visitChildren((span) {
      if (span is TextSpan && span.style?.fontWeight == FontWeight.w700) {
        bold.add(span.text!);
      }
      return true;
    });
    expect(bold, [title]);
    final place = tester.getRect(box());
    final above = tester.getRect(find.textContaining('Cycle 5 ·'));
    final below = tester.getRect(find.text('PAYMENT'));
    expect(place.left, 16);
    expect(place.right, 412 - 16);
    expect(place.top, above.bottom + 8);
    expect(place.bottom, lessThan(below.top));
  });

  testWidgets('FEAT098 TC88 no hint for a payout to come, also when it came', (
    tester,
  ) async {
    await openCell(tester, store, cementName, 'Feb 2027');
    expect(hint, findsNothing);
    await tapOn(tester, find.text('I already got this payment'));
    expect(find.text('Edit Payment · Feb 2027'), findsOneWidget);
    expect(hint, findsNothing);
  });

  testWidgets('FEAT098 TC88 no hint for a saved payment', (tester) async {
    await openCell(tester, store, housingName, 'Nov 2026');
    expect(find.text('Credit Date'), findsOneWidget);
    expect(hint, findsNothing);
  });

  testWidgets('FEAT098 TC88 no hint where the seller can have got it', (
    tester,
  ) async {
    final one = finance(boughtOn: DateTime.utc(2026, 12, 10));
    store = FakePortfolio([one]);
    await openCell(tester, store, one.company, 'Dec 2026');
    expect(find.text('Nothing in your bank?'), findsOneWidget);
    expect(hint, findsNothing);
  });

  testWidgets('FEAT098 TC88 no hint for an early exit, and back again', (
    tester,
  ) async {
    await openCell(tester, store, housingName, 'Dec 2026');
    Future<void> choose(String from, String to) async {
      await tapOn(tester, find.textContaining(from).first);
      await tester.tap(find.textContaining(to).last);
      await tester.pumpAndSettle();
    }

    await choose('Interest after TDS  ', 'Early exit');
    expect(find.text('Exit Date'), findsOneWidget);
    expect(hint, findsNothing);
    await choose('Early exit', 'Gross interest');
    expect(hint, findsOneWidget);
  });

  testWidgets('FEAT098 TC89 360 wide and large letters: all of it shows', (
    tester,
  ) async {
    for (final (width, letters) in [(360.0, 1.0), (360.0, 2.0), (412.0, 2.0)]) {
      await openCell(
        tester,
        store,
        housingName,
        'Dec 2026',
        width: width,
        letters: letters,
      );
      final place = tester.getRect(box());
      expect((place.left, place.right), (16, width - 16));
      expect(tester.renderObject<RenderBox>(hint).size.height, greaterThan(50));
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
    }
  });

  testWidgets('FEAT098 TC89 a screen reader says it once, as one text', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    await openCell(tester, store, housingName, 'Dec 2026');
    final said = find.bySemanticsLabel(RegExp('No money|come early'));
    expect(said, findsOneWidget);
    final node = tester.getSemantics(said);
    expect(node.label, '$title $help');
    expect(node.flagsCollection.isLiveRegion, isFalse);
    handle.dispose();
  });
}
