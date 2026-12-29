import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/own_risk.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart' show found;
import 'feat009_risk_test.dart' show box, colorOf, inBox, show;
import 'feat240_rating_test.dart' show boxes;
import 'feat242_own_values_test.dart' show choose, pencil, tapOn, typeOwn;

void main() {
  final today = DateTime.utc(2026, 12, 27);

  test(
    'FEAT249 AC1 TC31 an orange and a red sign, also beside an own value',
    () {
      const site = BondFacts(
        isin: found,
        rating: 'AA',
        earlyEnd: EarlyEnd(),
        paidLast: PaidLast.perpetual,
      );
      final risk = CountedRisk(
        site,
        OwnValues.none.put(Fact.coupon, 9.6),
        today,
      );
      expect(risk.signs, [RiskSign.earlyEnd, RiskSign.paidLastPerpetual]);
      expect([for (final sign in risk.signs) sign.high], [false, true]);
      expect(risk.blocksSave, isFalse);
    },
  );

  testWidgets('FEAT249 AC1 AC2 TC32 counted, and told in two boxes', (
    tester,
  ) async {
    await show(tester, {
      'earlyEnd': {'from': '2028-06-20'},
      'paidLast': 'subordinated',
    });
    expect(find.text('2 risk signs: Can end early, Paid last'), findsOne);
    expect(
      find.text(
        'The company may pay back from 20 Jun 2028. Then your interest stops.',
      ),
      findsOne,
    );
    expect(find.text('Paid last if the company fails'), findsOne);
    expect(
      find.text(
        'This bond is subordinated: other lenders get their money first.',
      ),
      findsOne,
    );
    expect(boxes(tester), isNotEmpty);
  });

  testWidgets('FEAT249 XC1 TC33 no date, and a perpetual bond', (tester) async {
    await show(tester, {
      'earlyEnd': {'from': null},
      'paidLast': 'perpetual',
    });
    expect(
      find.text(
        'The company may pay back before the end. Then your interest stops.',
      ),
      findsOne,
    );
    expect(
      find.text('This bond is perpetual: other lenders get their money first.'),
      findsOne,
    );
  });

  testWidgets('FEAT249 XC2 TC34 no website says it: no sign', (tester) async {
    await show(tester, {});
    expect(find.textContaining('Can end early'), findsNothing);
    expect(find.textContaining('Paid last'), findsNothing);
    expect(find.textContaining('in parts'), findsNothing);
  });

  const never =
      'This bond never ends. You get your money back only if the company '
      'pays it back early, or if you sell it.';

  testWidgets('FEAT249 AC4 TC35 no end date is a red sign', (tester) async {
    await show(tester, {
      'rating': 'AAA',
      'agency': 'care',
      'unrated': false,
      'maturityDate': null,
      'noEndDate': true,
    });
    expect(find.text('1 risk sign: No end date'), findsOne);
    expect(colorOf(tester, '1 risk sign: No end date'), AppColor.error);
    expect(find.text(never), findsOne);
    expect(
      tester.widget<Text>(inBox('Maturity Date', 'No end date')).style?.color,
      AppColor.error,
    );
  });

  testWidgets('FEAT249 AC4 TC36 the own No end date is the same red sign', (
    tester,
  ) async {
    await show(tester, {'maturityDate': null});
    expect(find.text(never), findsNothing);
    await tapOn(tester, pencil('Maturity Date'));
    await tapOn(tester, find.text('No end date'));
    expect(find.text('1 risk sign: No end date'), findsOne);
    expect(find.text(never), findsOne);
  });

  test('FEAT249 AC4 TC37 the sign stands right after a lowered rating', () {
    expect(
      RiskSign.values.indexOf(RiskSign.noEndDate),
      RiskSign.values.indexOf(RiskSign.lowered) + 1,
    );
    const site = BondFacts(isin: found, noEndDate: true, secured: false);
    expect(CountedRisk(site, OwnValues.none, today).signs, [
      RiskSign.noEndDate,
      RiskSign.unsecured,
    ]);
  });

  testWidgets('FEAT249 AC5 TC38 a coupon of 0 is told in orange', (
    tester,
  ) async {
    await show(tester, {'couponPercent': 0, 'payoutCycle': 'atMaturity'});
    expect(inBox('Coupon (%)', 'No coupon'), findsOne);
    const zero = 'Zero coupon bond: no interest on the way. ';
    const dated = '${zero}All your money comes on 30 Sep 2028.';
    expect(colorOf(tester, 'No coupon'), AppColor.warning);
    expect(colorOf(tester, dated), AppColor.warning);
    expect(find.textContaining('All interest comes on'), findsNothing);
    expect(find.text('1 risk sign: At maturity'), findsOne);
    await tapOn(tester, pencil('Coupon (%)'));
    expect(
      find.descendant(of: box('Coupon (%)'), matching: find.text('No coupon')),
      findsNothing,
      reason: 'the open box holds the number',
    );
    await show(tester, {'couponPercent': 0, 'maturityDate': null});
    expect(
      find.text('${zero}All your money comes when the bond ends.'),
      findsOne,
    );
  });

  testWidgets('FEAT249 AC5 TC39 an own coupon of 0 has the same words', (
    tester,
  ) async {
    await show(tester, {});
    await typeOwn(tester, 'Coupon (%)', '0');
    expect(inBox('Coupon (%)', 'No coupon'), findsOne);
    expect(find.textContaining('Zero coupon bond'), findsOne);
  });

  const deep =
      'Deep discount bond: it pays little interest and is sold far '
      'below its face value.';

  testWidgets('FEAT249 AC6 TC40 a deep discount bond by the words of a '
      'website', (tester) async {
    await show(tester, {'couponPercent': 2, 'deepDiscount': true});
    expect(colorOf(tester, deep), AppColor.warning);
    expect(find.textContaining('risk sign'), findsNothing);
    await show(tester, {'couponPercent': 0, 'deepDiscount': true});
    expect(find.text(deep), findsNothing);
    expect(find.textContaining('Zero coupon bond'), findsOne);
  });

  testWidgets('FEAT249 AC6 TC41 a low coupon alone is no deep discount', (
    tester,
  ) async {
    await show(tester, {'couponPercent': 0.1, 'deepDiscount': false});
    expect(find.text(deep), findsNothing);
  });

  testWidgets('FEAT249 AC2 TC42 paid last is red for a perpetual bond, orange '
      'for a subordinated one', (tester) async {
    for (final (kind, color) in [
      ('perpetual', AppColor.error),
      ('subordinated', AppColor.warning),
    ]) {
      await show(tester, {'paidLast': kind});
      expect(colorOf(tester, 'Paid last if the company fails'), color);
    }
  });

  testWidgets('FEAT249 AC7 TC43 asset details not known is orange', (
    tester,
  ) async {
    await show(tester, {'secured': true});
    expect(colorOf(tester, 'Asset details not known.'), AppColor.warning);
    await choose(tester, 'Security', 'Unsecured');
    expect(find.text('Asset details not known.'), findsNothing);
  });
}
