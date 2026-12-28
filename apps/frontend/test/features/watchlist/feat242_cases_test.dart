import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/own_risk.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm, unknown;
import 'feat009_risk_test.dart' show box, colorOf, inBox, show;
import 'feat240_cases_test.dart' show howSecured, tones;
import 'feat240_rating_test.dart'
    show boxes, careLowered, history, rated, shownRating;
import 'feat240_security_test.dart' show charge, cover, more, noAssets;
import 'feat242_own_values_test.dart'
    show care, choose, openField, pencil, tapOn, typeOwn, useIt;

const support = 'Extra support (CE)';

void main() {
  testWidgets('FEAT242 AC3 TC6 TC7 Use it, or an emptied box', (tester) async {
    await show(tester, {'faceValue': null});
    await typeOwn(tester, 'Coupon (%)', '9.60');
    await tapOn(tester, useIt);
    expect(find.textContaining('Website:'), findsNothing);
    await typeOwn(tester, 'Coupon (%)', '9.60');
    await typeOwn(tester, 'Coupon (%)', '');
    expect(inBox('Coupon (%)', '9.50'), findsOne);
    await typeOwn(tester, 'Face Value (₹)', '1000');
    expect(find.text('Website: nothing found'), findsOne);
    expect(useIt, findsNothing);
    await typeOwn(tester, 'Face Value (₹)', '');
    expect(find.text('Website: nothing found'), findsNothing);
  });

  testWidgets('FEAT242 AC4 TC11 the ISIN is changed and changed back', (
    tester,
  ) async {
    await show(tester, {});
    await typeOwn(tester, 'Coupon (%)', '9.60');
    await tester.enterText(find.byType(EditableText).first, unknown);
    await tester.pumpAndSettle();
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(inBox('Coupon (%)', '9.60'), findsOne);
  });

  testWidgets('FEAT242 AC6 TC15 TC16 the pair stays at a later Fetch', (
    tester,
  ) async {
    var reply = shownRating('AA-', 'care');
    await openAddForm(
      tester,
      FakeEngine((_) async => ok({...answer(found), ...reply})),
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await choose(tester, 'Rating', 'AA');
    reply = {
      ...shownRating('A+', 'icra'),
      'agencyRatings': [
        rated('icra', 'A+', '2026-10-09'),
        rated('crisil', 'AAA', '2026-03-02'),
      ],
    };
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(inBox('Rating', 'AA'), findsOne);
    expect(inBox('Rating Agency', 'CARE'), findsOne);
    expect(find.text('You changed this. Website: A+ ICRA'), findsOne);
    expect(
      [for (final (_, texts) in boxes(tester)) ...texts],
      [
        'Your rating AA is better than the website: A+',
        'To keep you safe, the app uses A+ for its warnings.',
        'All ratings',
        ...['ICRA', 'A+', 'Oct 2026', 'Latest'],
        ...['CRISIL', 'AAA', 'Mar 2026', 'Latest'],
        'You changed 2 details',
        'Rating and Rating Agency do not match the website. '
            'Check them, or save as they are.',
      ],
    );
    await tapOn(tester, useIt.first);
    expect(inBox('Rating', 'A+'), findsOne);
    expect(inBox('Rating Agency', 'ICRA'), findsOne);
  });

  test('FEAT242 AC7 TC20 BBB- has no sign, BB+ is red', () {
    for (final (grade, signs) in [
      ('BBB-', isEmpty),
      ('BB+', [RiskSign.lowRating]),
    ]) {
      final own = OwnValues.none.put(Fact.rating, (grade: grade, agency: care));
      const site = BondFacts(isin: found, rating: 'AA');
      expect(
        CountedRisk(site, own, DateTime.utc(2026, 12, 27)).signs,
        signs,
        reason: grade,
      );
    }
  });

  testWidgets('FEAT242 XC2 TC26 Hide amounts leaves the face value', (
    tester,
  ) async {
    await show(tester, {});
    await typeOwn(tester, 'Face Value (₹)', '1000');
    if (find.byTooltip('Hide amounts').evaluate().isNotEmpty) {
      await tester.tap(find.byTooltip('Hide amounts'));
      await tester.pumpAndSettle();
    }
    expect(find.byTooltip('Show amounts'), findsOne);
    expect(inBox('Face Value (₹)', '₹\u00a01,000'), findsOne);
  });

  testWidgets('FEAT242 XC6 TC30 words and size for TalkBack', (tester) async {
    final handle = tester.ensureSemantics();
    tester.view.physicalSize = const Size(412 * 3, 2600 * 3);
    addTearDown(tester.view.reset);
    await show(tester, {});
    await typeOwn(tester, 'Coupon (%)', '9.60');
    expect(
      find.bySemanticsLabel(RegExp(r'Coupon \(%\)[\s\S]*your value')),
      findsOne,
    );
    expect(find.bySemanticsLabel(RegExp(r'^Use .*Coupon')), findsOne);
    for (final name in ['Coupon (%)', 'Rating', 'Security']) {
      final size = tester.getSize(pencil(name));
      expect(size.width, greaterThanOrEqualTo(48), reason: name);
      expect(size.height, greaterThanOrEqualTo(48), reason: name);
    }
    await tester.ensureVisible(useIt);
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    handle.dispose();
  });

  testWidgets('FEAT242 XC10 TC35 commas come while typing', (tester) async {
    await show(tester, {});
    await tapOn(tester, pencil('Face Value (₹)'));
    TextEditingController typed() =>
        tester.widget<EditableText>(openField).controller;
    await tester.enterText(openField, '10000000');
    expect(typed().text, '1,00,00,000');
    tester.testTextInput.updateEditingValue(
      const TextEditingValue(
        text: '1,00,00,000',
        selection: TextSelection.collapsed(offset: 3),
      ),
    );
    await tester.pump();
    tester.testTextInput.updateEditingValue(
      const TextEditingValue(
        text: '1,050,00,000',
        selection: TextSelection.collapsed(offset: 4),
      ),
    );
    await tester.pump();
    expect(typed().text, '10,50,00,000');
    expect(typed().selection.baseOffset, 4);
  });

  testWidgets('FEAT242 AC7 TC42 TC43 rows i, j and k, an end date', (
    tester,
  ) async {
    const past = '14 Mar 2010';
    await show(tester, {'maturityDate': '2010-03-14'});
    await tapOn(tester, pencil('Maturity Date'));
    await tapOn(tester, find.text('No end date'));
    expect(find.text('2 risk signs: Already ended, No end date'), findsOne);
    expect(find.textContaining('already ended on $past'), findsWidgets);
    expect(find.text('You changed this. Website: $past'), findsOne);
  });

  testWidgets('FEAT242 AC7 TC46 TC48 row n, Unsecured counts once', (
    tester,
  ) async {
    await show(tester, cover(60, text: charge));
    await choose(tester, 'Security', 'Unsecured');
    expect(find.text('1 risk sign: Unsecured'), findsOne);
    expect(find.text('60% covered'), findsNothing);
    expect(find.text(howSecured), findsNothing);
    await tapOn(tester, useIt);
    expect(find.text('1 risk sign: Low asset cover'), findsOne);
    expect(find.text('60% covered'), findsOne);
  });

  testWidgets('FEAT242 XC14 TC44 rows 10, 11 and 12', (tester) async {
    await show(tester, cover(110, text: charge));
    await choose(tester, 'Security', 'Unsecured');
    expect(find.text('You changed this. Website: Secured'), findsOne);
    expect(colorOf(tester, noAssets), AppColor.error);
    expect(more, findsNothing);
    await tapOn(tester, useIt);
    expect(find.text('110% covered'), findsOne);
    expect(more, findsOne);
    await show(tester, {});
    await choose(tester, 'Security', 'Secured');
    expect(find.text('Website: nothing found'), findsOne);
    expect(find.text(noAssets), findsNothing);
    expect(find.text('Cover not known'), findsNothing);
  });

  testWidgets('FEAT242 XC13 TC45 No end date of the owner', (tester) async {
    for (final (date, line) in [
      (null, 'Website: nothing found'),
      ('2032-01-19', 'You changed this. Website: 19 Jan 2032'),
    ]) {
      await show(tester, {'maturityDate': date});
      await tapOn(tester, pencil('Maturity Date'));
      await tapOn(tester, find.widgetWithText(TextButton, 'No end date'));
      expect(inBox('Maturity Date', 'No end date'), findsOne);
      expect(find.text(line), findsOne);
      expect(find.textContaining('Next interest'), findsNothing);
    }
  });

  testWidgets('FEAT242 AC7 TC47 rows g and p, the websites are still told', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA-', 'care'),
      'ratingSignals': [careLowered],
    });
    await choose(tester, 'Rating', 'AA');
    expect(tones(tester), contains(MessageTone.danger));
    expect(find.text('1 risk sign: Rating lowered'), findsOne);
    await show(tester, {
      ...shownRating('AA', 'care'),
      'negativeWatches': [
        {'agency': 'care', 'agencyName': null},
      ],
    });
    const watch = 'CARE watches this rating, it may be lowered';
    await choose(tester, 'Rating', 'AAA');
    expect(find.text(watch), findsOne);
    await tapOn(tester, useIt.first);
    expect(find.text(watch), findsOne);
  });

  testWidgets('FEAT242 XC15 TC49 the own rating is in no list and window', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AAA(CE)', 'care'),
      'ratingHistory': [
        history('care', [('AAA(CE)', '2026-10-09', 'first')]),
      ],
    });
    expect(find.text(support), findsOne);
    await choose(tester, 'Rating', 'AAA');
    expect(find.text(support), findsNothing);
    await choose(tester, 'Rating', 'BBB');
    await tapOn(tester, more);
    expect(
      find.descendant(of: find.byType(AlertDialog), matching: find.text('BBB')),
      findsNothing,
    );
  });

  testWidgets('FEAT242 XC15 TC50 own rating beside a lowered one', (
    tester,
  ) async {
    await show(tester, {
      ...shownRating('AA-', 'care'),
      'ratingSignals': [careLowered],
    });
    await choose(tester, 'Rating', 'AA');
    expect(tester.widget<FactBox>(box('Rating')).alarm, isTrue);
  });
}
