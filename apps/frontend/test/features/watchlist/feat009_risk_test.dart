@Tags(['feat009'])
library;

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/state_pill.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;

Finder box(String label) => find.widgetWithText(FactBox, label);

Finder inBox(String label, String value) =>
    find.descendant(of: box(label), matching: find.text(value));

Future<void> show(WidgetTester tester, Map<String, Object?> facts) async {
  final engine = FakeEngine((_) async => ok({...answer(found), ...facts}));
  await openAddForm(tester, engine);
  await fetchIsin(tester, found);
  await tester.pumpAndSettle();
}

Color? colorOf(WidgetTester tester, String text) =>
    tester.widget<Text>(find.text(text)).style?.color;

void main() {
  const plain = BondFacts(isin: found);

  test('FEAT009 XC31 TC111 which ratings are a risk sign', () {
    const signs = {
      'AAA': null,
      'AA-': null,
      'A-(CE)': null,
      'BBB+': null,
      'BBB-(CE)': null,
      'BB+': RiskSign.lowRating,
      'B': RiskSign.lowRating,
      'CCC+': RiskSign.lowRating,
      'CC': RiskSign.lowRating,
      'C': RiskSign.lowRating,
      'D': RiskSign.lowRating,
    };
    for (final MapEntry(key: rating, value: sign) in signs.entries) {
      final facts = BondFacts(isin: found, rating: rating, unrated: false);
      expect(ratingRisk(facts), sign, reason: rating);
    }
    expect(ratingRisk(plain), RiskSign.unknownRating);
    expect(riskSigns(plain), isEmpty);
  });

  test('FEAT009 XC31 TC112 a government bond is not called a risk', () {
    const byIsin = BondFacts(
      isin: 'IN0020200294',
      unrated: true,
      secured: false,
    );
    const byType = BondFacts(
      isin: found,
      issuerType: 'government',
      unrated: true,
      secured: false,
    );
    expect(riskSigns(byIsin), isEmpty);
    expect(riskSigns(byType), isEmpty);
  });

  testWidgets(
    'FEAT009 XC31 TC113 three risk signs show with colour and words',
    (tester) async {
      await show(tester, {
        'unrated': true,
        'secured': false,
        'payoutCycle': 'atMaturity',
      });
      const line = '3 risk signs: Unrated, Unsecured, At maturity';
      expect(find.widgetWithText(StatePill, line), findsOne);
      expect(colorOf(tester, line), AppColor.error);
      expect(inBox('Rating', 'Unrated'), findsOne);
      expect(inBox('Rating Agency', 'None'), findsOne);
      expect(colorOf(tester, 'Unrated'), AppColor.error);
      expect(colorOf(tester, 'None'), AppColor.error);
      expect(
        find.descendant(
          of: box('Rating Agency'),
          matching: find.byIcon(Icons.warning_amber_rounded),
        ),
        findsOne,
      );
      expect(
        find.text('No agency has rated this bond. Treat it as high risk.'),
        findsOne,
      );
      expect(inBox('Payout Cycle', 'At maturity'), findsOne);
      const until = 'All interest comes on 30 Sep 2028. No early warning.';
      expect(colorOf(tester, until), AppColor.warning);
      expect(inBox('Interest Credit Day', 'At maturity'), findsOne);
      expect(colorOf(tester, 'Unsecured'), AppColor.error);
      expect(find.text('No assets protect your money.'), findsOne);
      expect(find.text('Secured bond'), findsNothing);
    },
  );

  testWidgets('FEAT009 XC31 TC114 a rating of BBB has no mark, of BB red', (
    tester,
  ) async {
    await show(tester, {'rating': 'BBB', 'agency': 'icra', 'unrated': false});
    expect(inBox('Rating', 'BBB'), findsOne);
    expect(find.textContaining('risk'), findsNothing);
    await show(tester, {'rating': 'BB+', 'agency': 'icra', 'unrated': false});
    expect(colorOf(tester, '1 risk sign: Rating BB+'), AppColor.error);
    expect(find.text('High risk: you may not get your money back.'), findsOne);
  });

  testWidgets('FEAT009 XC31 TC115 a good bond has no mark', (tester) async {
    await show(tester, {
      'rating': 'AA',
      'unrated': false,
      'secured': true,
      'payoutCycle': 'quarterly',
    });
    expect(find.textContaining('risk'), findsNothing);
    expect(find.text('Secured bond'), findsOne);
    expect(find.text('Not known'), findsNothing);
  });

  testWidgets('FEAT009 XC31 TC138 the agency of a rated bond has no mark', (
    tester,
  ) async {
    final mark = find.descendant(
      of: box('Rating Agency'),
      matching: find.byIcon(Icons.warning_amber_rounded),
    );
    await show(tester, {'rating': 'D', 'agency': 'icra', 'unrated': false});
    expect(inBox('Rating Agency', 'ICRA'), findsOne);
    expect(mark, findsNothing);
    await show(tester, {'unrated': true, 'issuerType': 'government'});
    expect(inBox('Rating Agency', 'None'), findsOne);
    expect(mark, findsNothing);
  });

  testWidgets('FEAT009 XC36 TC139 a silent website leaves the rating unknown', (
    tester,
  ) async {
    const note = 'Rating not known. Tap Fetch again.';
    await show(tester, {});
    for (final label in ['Rating', 'Rating Agency']) {
      expect(inBox(label, 'Not known'), findsOne, reason: label);
      final icon = find.descendant(
        of: box(label),
        matching: find.byIcon(Icons.warning_amber_rounded),
      );
      expect(tester.widget<Icon>(icon).color, AppColor.warning);
    }
    expect(colorOf(tester, note), AppColor.warning);
    expect(find.textContaining('risk sign'), findsNothing);
    await show(tester, {'rating': ' '});
    expect(inBox('Rating', 'Not known'), findsOne);
    await show(tester, {'agency': 'icra'});
    expect(inBox('Rating', 'Not known'), findsOne);
    expect(inBox('Rating Agency', 'ICRA'), findsOne);
    await show(tester, {'rating': 'AA', 'unrated': false});
    expect(find.text(note), findsNothing);
    expect(inBox('Rating Agency', '—'), findsOne);
  });

  testWidgets('FEAT009 XC36 TC140 a government bond needs no rating', (
    tester,
  ) async {
    await show(tester, {'issuerType': 'government'});
    expect(inBox('Rating', '—'), findsOne);
    expect(inBox('Rating Agency', '—'), findsOne);
    expect(find.text('Not known'), findsNothing);
  });

  testWidgets('FEAT009 XC31 TC116 without an end date the words fit', (
    tester,
  ) async {
    await show(tester, {'payoutCycle': 'atMaturity', 'maturityDate': null});
    expect(
      find.text('All interest comes when the bond ends. No early warning.'),
      findsOne,
    );
  });

  testWidgets('FEAT009 XC32 TC117 the next interest date', (tester) async {
    await show(tester, {
      'payoutCycle': 'monthly',
      'creditDay': 12,
      'nextInterestDate': '2027-01-14',
      'nextInterestEstimated': false,
    });
    expect(inBox('Interest Credit Day', '12'), findsOne);
    expect(find.text('Next interest: 14 Jan 2027'), findsOne);
    await show(tester, {
      'payoutCycle': 'monthly',
      'nextInterestDate': '2026-12-30',
      'nextInterestEstimated': true,
    });
    expect(inBox('Interest Credit Day', '30'), findsOne);
    expect(find.text('Next interest: 30 Dec 2026 (estimated)'), findsOne);
  });

  testWidgets('FEAT009 XC31 TC118 the marks fit 360 dp and 200 % letters', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(360, 800);
    tester.view.devicePixelRatio = 1;
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.view.reset);
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    await show(tester, {
      'unrated': true,
      'secured': false,
      'payoutCycle': 'atMaturity',
    });
    expect(tester.takeException(), isNull);
    await show(tester, {});
    expect(tester.takeException(), isNull);
  });

  testWidgets('FEAT009 XC41 TC164 different ratings show in one amber line', (
    tester,
  ) async {
    await show(tester, {
      'rating': 'AA',
      'agency': 'crisil',
      'unrated': false,
      'agencyRatings': [
        {'agency': 'crisil', 'rating': 'AA'},
        {'agency': 'care', 'rating': 'A+'},
      ],
    });
    const line = 'Agencies differ: CRISIL AA, CARE A+';
    expect(colorOf(tester, line), AppColor.warning);
    expect(inBox('Rating', 'AA'), findsOne);
    expect(inBox('Rating Agency', 'CRISIL'), findsOne);
    expect(find.textContaining('risk'), findsNothing);
  });

  testWidgets('FEAT009 XC41 TC165 no line when the agencies agree', (
    tester,
  ) async {
    await show(tester, {'rating': 'AA', 'agency': 'crisil', 'unrated': false});
    expect(find.textContaining('Agencies differ'), findsNothing);
  });

  testWidgets('FEAT009 XC41 TC165 six ratings fit with large letters', (
    tester,
  ) async {
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    await show(tester, {
      'rating': 'AAA(CE)',
      'agency': 'crisil',
      'unrated': false,
      'agencyRatings': [
        for (final name in [
          'crisil',
          'icra',
          'care',
          'acuite',
          'indiaRatings',
          'other',
        ])
          {'agency': name, 'rating': name == 'care' ? 'AA-(CE)' : 'AAA(CE)'},
      ],
    });
    expect(tester.takeException(), isNull);
    expect(find.textContaining('CARE AA-(CE)'), findsOne);
  });
}
