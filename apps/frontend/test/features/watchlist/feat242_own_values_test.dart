import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/own_input.dart';
import 'package:app/features/watchlist/domain/usecases/own_risk.dart';
import 'package:app/features/watchlist/domain/usecases/rating_list.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/own_fact.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show
        FakeEngine,
        answer,
        clear,
        fetchIsin,
        found,
        ok,
        openAddForm,
        problem,
        unknown;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat009_risk_test.dart' show box, colorOf, inBox, show;

final openField = find.descendant(
  of: find.byType(OpenBox),
  matching: find.byType(EditableText),
);
final useIt = find.text('Use it');

Finder pencil(String name) => find.byTooltip('Edit $name');

Future<void> tapOn(WidgetTester tester, Finder what) async {
  await tester.ensureVisible(what);
  await tester.pumpAndSettle();
  await tester.tap(what);
  await tester.pumpAndSettle();
}

Future<void> typeOwn(WidgetTester tester, String name, String text) async {
  await tapOn(tester, pencil(name));
  await tester.enterText(openField, text);
  await tester.testTextInput.receiveAction(TextInputAction.done);
  await tester.pumpAndSettle();
}

Future<void> choose(WidgetTester tester, String name, String value) async {
  await tapOn(tester, pencil(name));
  final row = find.widgetWithText(ListTile, value);
  await tester.scrollUntilVisible(
    row,
    200,
    scrollable: find.descendant(
      of: find.byType(BottomSheet),
      matching: find.byType(Scrollable),
    ),
  );
  await tapOn(tester, row);
}

const care = Agency('care');
const _names = [
  'Company Name',
  'Rating',
  'Rating Agency',
  'Coupon (%)',
  'Face Value (₹)',
  'Payout Cycle',
  'Issuer Type',
  'Listing Status',
  'Maturity Date',
  'Interest Credit Day',
  'Security',
];

void main() {
  final today = DateTime.utc(2026, 12, 27);
  final past = DateTime.utc(2024, 3, 14);

  CountedRisk risk(BondFacts site, OwnValues own) =>
      CountedRisk(site, own, today);
  OwnValues own(Fact fact, Object value) => OwnValues.none.put(fact, value);

  test(
    'FEAT242 AC7 TC18 TC19 TC42 the worse of both values gives the sign',
    () {
      const rated = BondFacts(isin: found, rating: 'AA', agency: care);
      for (final (row, site, mine, want) in [
        (
          'a',
          const BondFacts(isin: found, rating: 'BB+', agency: care),
          own(Fact.rating, (grade: 'AAA', agency: care)),
          [RiskSign.lowRating],
        ),
        (
          'b',
          rated,
          own(Fact.rating, (grade: 'D', agency: care)),
          [RiskSign.lowRating],
        ),
        (
          'c',
          const BondFacts(isin: found, rating: 'AA', secured: false),
          own(Fact.secured, true),
          [RiskSign.unsecured],
        ),
        (
          'd',
          const BondFacts(isin: found, rating: 'AA', secured: true),
          own(Fact.secured, false),
          [RiskSign.unsecured],
        ),
        (
          'e',
          const BondFacts(isin: found, rating: 'AA', payoutCycle: 'atMaturity'),
          own(Fact.payoutCycle, 'annual'),
          [RiskSign.atMaturity],
        ),
        (
          'i',
          BondFacts(isin: found, rating: 'AA', maturityDate: past),
          own(Fact.maturityDate, (day: DateTime.utc(2030, 3, 14))),
          [RiskSign.ended],
        ),
        ('j', rated, own(Fact.maturityDate, (day: past)), [RiskSign.ended]),
        (
          'k',
          BondFacts(isin: found, rating: 'AA', maturityDate: past),
          own(Fact.maturityDate, (day: null)),
          [RiskSign.ended, RiskSign.noEndDate],
        ),
        (
          'n',
          const BondFacts(
            isin: found,
            rating: 'AA',
            secured: true,
            assetCover: AssetCover(percent: 60),
          ),
          own(Fact.secured, false),
          [RiskSign.unsecured],
        ),
      ]) {
        expect(risk(site, mine).signs, want, reason: 'row $row');
      }
      expect(
        risk(
          BondFacts(isin: found, maturityDate: past),
          own(Fact.maturityDate, (day: DateTime.utc(2023, 1, 10))),
        ).end,
        past,
        reason: 'row l names the date of the website',
      );
      expect(
        risk(
          const BondFacts(isin: found, rating: 'BB+'),
          own(Fact.rating, (grade: 'D', agency: care)),
        ).rating,
        'D',
      );
    },
  );

  test('FEAT242 AC5 TC14 limits of the typed boxes', () {
    for (final (fact, text, want) in <(Fact, String, Object?)>[
      (Fact.coupon, '9.60', 9.6),
      (Fact.coupon, '0', 0.0),
      (Fact.coupon, '100', 100.0),
      (Fact.coupon, '8.3456', 8.3456),
      (Fact.faceValue, '1,000', 100000),
      (Fact.faceValue, '₹ 0.01', 1),
      (Fact.faceValue, '1,00,00,00,000', 100000000000),
      (Fact.creditDay, '1', 1),
      (Fact.creditDay, '31', 31),
      (Fact.company, '  Example   Finance ', 'Example Finance'),
    ]) {
      expect(readOwn(fact, text), (ok: true, value: want), reason: text);
    }
    for (final (fact, text) in [
      (Fact.coupon, '100.01'),
      (Fact.coupon, '-1'),
      (Fact.coupon, '9.12345'),
      (Fact.coupon, 'nine'),
      (Fact.faceValue, '0'),
      (Fact.faceValue, '1,00,00,00,000.01'),
      (Fact.creditDay, '0'),
      (Fact.creditDay, '32'),
      (Fact.creditDay, '1.5'),
      (Fact.company, 'x' * 121),
    ]) {
      expect(readOwn(fact, text).ok, isFalse, reason: text);
    }
  });

  test('FEAT242 AC5 TC14 a company without a letter is an empty box', () {
    for (final text in [
      '\u200d', '\u200b\u2060', '\u3164', '\u2800', '---', ' . ', //
    ]) {
      expect(readOwn(Fact.company, text), (ok: true, value: null));
    }
    for (final text in ['த', '7', 'S&P', 'A\u200d']) {
      expect(readOwn(Fact.company, text), (ok: true, value: text));
    }
  });

  test('FEAT242 AC3 TC8 the value of the website is no own value', () {
    const site = BondFacts(isin: found, couponPercent: 9.5);
    for (final (typed, stays) in [
      ('9.5', false),
      ('9.5000', false),
      ('9.5001', true),
    ]) {
      final value = readOwn(Fact.coupon, typed).value;
      expect(
        withOwn(OwnValues.none, site, Fact.coupon, value).has(Fact.coupon),
        stays,
        reason: typed,
      );
    }
  });

  test('FEAT242 XC12 TC38 26 grades, the best first', () {
    expect(gradeNames, hasLength(26));
    expect(gradeNames.first, 'AAA');
    expect(gradeNames.last, 'D');
    final order = [for (final grade in gradeNames) weaknessOf(grade)!];
    expect(order, [...order]..sort());
    expect(order.toSet(), hasLength(26));
  });

  testWidgets('FEAT242 AC1 TC1 TC3 a coupon of the owner, and Back', (
    tester,
  ) async {
    await show(tester, {});
    expect(pencil('ISIN'), findsNothing);
    expect(pencil('Expected Yield (%)'), findsNothing);
    for (final name in _names) {
      expect(pencil(name), findsOne, reason: name);
    }
    await tapOn(tester, pencil('Coupon (%)'));
    await tester.enterText(openField, '9.70');
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(inBox('Coupon (%)', '9.50'), findsOne);
    expect(useIt, findsNothing);
    await typeOwn(tester, 'Coupon (%)', '9.60');
    expect(inBox('Coupon (%)', '9.60'), findsOne);
    expect(find.text('You changed this. Website: 9.50'), findsOne);
    expect(useIt, findsOne);
    expect(tester.widget<FactBox>(box('Coupon (%)')).own, isTrue);
    expect(tester.widget<FactBox>(box('Face Value (₹)')).own, isFalse);
    await tapOn(tester, useIt);
    expect(inBox('Coupon (%)', '9.50'), findsOne);
    expect(useIt, findsNothing);
  });

  testWidgets('FEAT242 AC1 TC2 XC8 TC33 eleven own values without a call', (
    tester,
  ) async {
    final engine = FakeEngine(
      (_) async => ok({
        ...answer(found),
        'rating': 'AA-',
        'agency': 'care',
        'unrated': false,
        'payoutCycle': 'monthly',
        'listingStatus': 'listed',
        'secured': true,
        'creditDay': 5,
      }),
    );
    await openAddForm(tester, engine);
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    final calls = engine.seen.length;
    await typeOwn(tester, 'Company Name', 'Example Finance');
    await choose(tester, 'Rating', 'AA');
    expect(find.text('You changed this. Website: AA- CARE'), findsOne);
    expect(inBox('Rating Agency', 'CARE'), findsOne);
    await choose(tester, 'Rating Agency', 'ICRA');
    await typeOwn(tester, 'Coupon (%)', '9.60');
    await typeOwn(tester, 'Face Value (₹)', '10000000');
    expect(inBox('Face Value (₹)', '₹\u00a01,00,00,000'), findsOne);
    await choose(tester, 'Payout Cycle', 'Annual');
    await choose(tester, 'Issuer Type', 'SDI');
    await choose(tester, 'Listing Status', 'Unlisted');
    await typeOwn(tester, 'Interest Credit Day', '31');
    await choose(tester, 'Security', 'Unsecured');
    await tapOn(tester, pencil('Maturity Date'));
    await tapOn(tester, find.text('No end date'));
    expect(inBox('Maturity Date', 'No end date'), findsOne);
    expect(find.text('You changed this. Website: 30 Sep 2028'), findsOne);
    // Rating and Rating Agency share one line.
    expect(useIt, findsNWidgets(10));
    for (final name in _names) {
      expect(tester.widget<FactBox>(box(name)).own, isTrue, reason: name);
    }
    expect(engine.seen, hasLength(calls));
  });

  testWidgets('FEAT242 AC2 TC4 TC5 when the boxes can be filled', (
    tester,
  ) async {
    await openAddForm(tester, FakeEngine((_) async => ok(answer(found))));
    expect(pencil('Coupon (%)'), findsNothing);
    for (final (reply, pencils) in [
      (ok(answer(unknown, known: false)), findsOne),
      (problem(500, 'internal'), findsNothing),
    ]) {
      await openAddForm(tester, FakeEngine((_) async => reply));
      await fetchIsin(tester, unknown);
      await tester.pumpAndSettle();
      expect(pencil('Coupon (%)'), pencils);
    }
    await openAddForm(
      tester,
      FakeEngine((_) async => ok(answer(unknown, known: false))),
    );
    await fetchIsin(tester, unknown);
    await tester.pumpAndSettle();
    await typeOwn(tester, 'Coupon (%)', '9.60');
    expect(inBox('Coupon (%)', '9.60'), findsOne);
    expect(find.text('Website: nothing found'), findsOne);
    expect(useIt, findsNothing);
  });

  testWidgets('FEAT242 AC4 TC9 TC10 Fetch again, another ISIN, the cross', (
    tester,
  ) async {
    var coupon = 9.5;
    await openAddForm(
      tester,
      FakeEngine(
        (request) async => ok({
          ...answer(request.url.queryParameters['isin']!),
          'couponPercent': coupon,
        }),
      ),
    );
    Future<void> fetchNow(String isin) async {
      await fetchIsin(tester, isin);
      await tester.pumpAndSettle();
    }

    await fetchNow(found);
    await typeOwn(tester, 'Coupon (%)', '9.60');
    coupon = 9.55;
    await fetchNow(found);
    expect(inBox('Coupon (%)', '9.60'), findsOne);
    expect(find.text('You changed this. Website: 9.55'), findsOne);
    await fetchNow(unknown);
    expect(inBox('Coupon (%)', '9.55'), findsOne);
    expect(useIt, findsNothing);
    await typeOwn(tester, 'Coupon (%)', '9.60');
    await tapOn(tester, clear);
    await fetchNow(unknown);
    expect(useIt, findsNothing);
  });

  testWidgets('FEAT242 AC5 TC12 TC13 a wrong value stays with its message', (
    tester,
  ) async {
    const message = 'Enter a number from 0 to 100, for example 8.34.';
    await show(tester, {});
    await typeOwn(tester, 'Coupon (%)', '950');
    expect(find.text(message), findsOne);
    expect(tester.widget<EditableText>(openField).controller.text, '950');
    await tester.enterText(openField, '9.60');
    await tester.pump();
    expect(find.text(message), findsNothing);
    await tester.testTextInput.receiveAction(TextInputAction.done);
    await tester.pumpAndSettle();
    expect(inBox('Coupon (%)', '9.60'), findsOne);
  });

  testWidgets('FEAT242 AC1 TC1 a tap beside the box keeps the value', (
    tester,
  ) async {
    await show(tester, {});
    await tapOn(tester, pencil('Coupon (%)'));
    await tester.enterText(openField, '9.60');
    await tester.tapAt(tester.getCenter(find.text('B. FINANCIAL ECONOMICS')));
    await tester.pumpAndSettle();
    expect(inBox('Coupon (%)', '9.60'), findsOne);
  });

  testWidgets(
    'FEAT242 AC6 TC17 AC7 TC18 a better own rating keeps the warnings',
    (tester) async {
      await show(tester, {
        'rating': 'BB+',
        'agency': 'care',
        'unrated': false,
        'ratingSignals': [
          {
            'agency': 'care',
            'agencyName': null,
            'signal': 'lowered',
            'from': 'BBB-',
            'to': 'BB+',
            'on': '2026-10-09',
            'first': null,
          },
        ],
      });
      await choose(tester, 'Rating', 'AAA');
      const line = 'Your rating AAA is better than the website: BB+';
      expect(colorOf(tester, line), AppColor.warning);
      expect(
        find.text('To keep you safe, the app uses BB+ for its warnings.'),
        findsOne,
      );
      expect(find.text('Danger: CARE lowered it'), findsOne);
      expect(find.text('2 risk signs: Rating lowered, Rating BB+'), findsOne);
      await choose(tester, 'Rating', 'Unrated');
      expect(inBox('Rating Agency', 'None'), findsOne);
    },
  );

  testWidgets('FEAT242 AC7 TC18 row f no website gives a rating', (
    tester,
  ) async {
    await show(tester, {});
    await choose(tester, 'Rating', 'AA');
    await tapOn(tester, find.widgetWithText(ListTile, 'ICRA'));
    expect(inBox('Rating', 'AA'), findsOne);
    expect(inBox('Rating Agency', 'ICRA'), findsOne);
    expect(
      colorOf(tester, 'No website confirms this rating.'),
      AppColor.warning,
    );
  });

  testWidgets('FEAT242 XC14 TC44 own Security has no tag and no More', (
    tester,
  ) async {
    await show(tester, {'secured': false});
    await choose(tester, 'Security', 'Secured');
    expect(find.text('You changed this. Website: Unsecured'), findsOne);
    expect(colorOf(tester, 'No assets protect your money.'), AppColor.error);
    expect(find.textContaining('covered'), findsNothing);
    expect(find.text('1 risk sign: Unsecured'), findsOne);
  });

  testWidgets(
    'FEAT242 AC1 TC54 a bond that pays at maturity has no credit day',
    (tester) async {
      await show(tester, {'payoutCycle': 'atMaturity'});
      await tapOn(tester, pencil('Interest Credit Day'));
      expect(openField, findsNothing);
      expect(
        find.text('This bond pays at maturity. Change the Payout Cycle first.'),
        findsOne,
      );
    },
  );

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets('FEAT242 XC7 TC32 320 dp and letters at 200 percent', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(320, 700);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await show(tester, {'rating': 'AA-(CE)', 'agency': 'indiaRatings'});
      await typeOwn(tester, 'Coupon (%)', '9.60');
      await tapOn(tester, pencil('Face Value (₹)'));
      expect(tester.takeException(), isNull);
      expect(tester.getSize(pencil('Rating')).width, greaterThanOrEqualTo(48));
    });
  });

  testWidgets('FEAT242 XC13 TC55 a year or a month only turns the page, a day '
      'is the answer', (tester) async {
    await show(tester, {'maturityDate': '2028-09-30'});
    await tapOn(tester, pencil('Maturity Date'));
    final calendar = find.byType(CalendarDatePicker);
    await tapOn(tester, find.text('September 2028'));
    await tapOn(tester, find.text('2031'));
    expect(calendar, findsOne);
    expect(find.text('September 2031'), findsOne);
    await tapOn(tester, find.byTooltip('Next month'));
    expect(calendar, findsOne);
    await tapOn(tester, find.text('17'));
    expect(calendar, findsNothing);
    expect(inBox('Maturity Date', '17 Oct 2031'), findsOne);
  });

  testWidgets('FEAT242 XC13 TC56 a year, the same year too, and then back '
      'changes nothing', (tester) async {
    await show(tester, {'maturityDate': '2028-09-30'});
    for (final year in ['2031', '2028']) {
      await tapOn(tester, pencil('Maturity Date'));
      await tapOn(tester, find.text('September 2028'));
      await tapOn(tester, find.text(year));
      expect(find.byType(CalendarDatePicker), findsOne);
      await tester.binding.handlePopRoute();
      await tester.pumpAndSettle();
      expect(find.byType(CalendarDatePicker), findsNothing);
      expect(inBox('Maturity Date', '30 Sep 2028'), findsOne);
      expect(useIt, findsNothing);
    }
  });
}
