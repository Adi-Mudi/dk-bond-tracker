import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/changed_values.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';
import 'package:app/features/watchlist/domain/usecases/own_input.dart';
import 'package:app/features/watchlist/domain/usecases/own_risk.dart';
import 'package:app/features/watchlist/presentation/state/own_values.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/info_window.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat009_risk_test.dart' show box, colorOf, inBox, show;
import 'feat022_card_line_test.dart' show tall;
import 'feat022_ledger_test.dart' show fourBonds, openLedger;
import 'feat034_details_test.dart' show dots, saved;
import 'feat242_own_values_test.dart' show choose, tapOn, typeOwn, useIt;
import 'watchlist_fake.dart';

const care = Agency('care');
const rated = {'rating': 'BB+', 'agency': 'care', 'unrated': false};
const one = 'Coupon does not match the website. Check it, or save as it is.';
final count = find.textContaining('You changed ');

/// Every fact as the websites say it, and another value for each.
final site = BondFacts(
  isin: found,
  company: 'Example Finance Limited',
  rating: 'AA-',
  agency: care,
  unrated: false,
  couponPercent: 9.5,
  faceValueMinor: 10000000,
  payoutCycle: 'monthly',
  issuerType: 'ncd',
  listingStatus: 'listed',
  maturityDate: DateTime.utc(2032, 1, 19),
  creditDay: 19,
  secured: true,
);
final others = <Fact, Object>{
  Fact.company: 'Other Limited',
  Fact.rating: (grade: 'A', agency: const Agency('icra')),
  Fact.coupon: 9.6,
  Fact.faceValue: 100000,
  Fact.payoutCycle: 'annual',
  Fact.issuerType: 'corporate_bond',
  Fact.listingStatus: 'unlisted',
  Fact.maturityDate: (day: DateTime.utc(2033, 1, 19)),
  Fact.creditDay: 20,
  Fact.secured: false,
};

void main() {
  test('FEAT242 XC19 TC76 each of the 11 boxes can be changed', () {
    expect(others.keys, unorderedEquals(Fact.values));
    for (final MapEntry(key: fact, :value) in others.entries) {
      final own = OwnValues.none.put(fact, value);
      expect(isChanged(fact, site, own), isTrue, reason: fact.name);
      expect(
        isChanged(fact, const BondFacts(isin: found), own),
        isFalse,
        reason: '${fact.name}: no website told it',
      );
      final same = OwnValues.none.put(fact, siteValue(fact, site));
      expect(
        isChanged(fact, site, same),
        isFalse,
        reason: '${fact.name}: same',
      );
    }
    var all = OwnValues.none;
    others.forEach((fact, value) => all = all.put(fact, value));
    final boxes = changedBoxes(site, all);
    expect(boxes, hasLength(11));
    expect(boxes.take(3), [
      NeededBox.company,
      NeededBox.rating,
      NeededBox.agency,
    ]);
    expect(changedBoxes(site, OwnValues.none), isEmpty);
  });

  testWidgets('FEAT242 XC19 TC77 orange box, the line, and above Save', (
    tester,
  ) async {
    tall(tester);
    await show(tester, {});
    expect(count, findsNothing);
    await typeOwn(tester, 'Coupon (%)', '9.60');
    const line = 'You changed this. Website: 9.50';
    expect(colorOf(tester, line), AppColor.warning);
    expect(
      tester.getTopLeft(find.text(line)).dy,
      greaterThan(tester.getTopLeft(box('Coupon (%)')).dy),
    );
    expect(
      tester.getTopLeft(useIt).dx,
      greaterThan(tester.getTopRight(find.text(line)).dx),
    );
    expect(find.text('You changed 1 detail'), findsOne);
    expect(find.text(one), findsOne);
    final save = find.widgetWithText(FilledButton, 'Save to Watchlist');
    expect(
      tester.getBottomLeft(find.text(one)).dy,
      lessThan(tester.getTopLeft(save).dy),
    );
    await tapOn(tester, useIt);
    expect(count, findsNothing);
    expect(find.text(line), findsNothing);
  });

  testWidgets('FEAT242 XC19 TC78 three details, and it never stops a Save', (
    tester,
  ) async {
    tall(tester);
    final list = FakeWatchlist();
    await openAddForm(
      tester,
      FakeEngine(
        (_) async => ok({
          ...answer(found),
          'rating': 'AA',
          'agency': 'care',
          'unrated': false,
        }),
      ),
      watchlist: list,
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await choose(tester, 'Rating', 'Unrated');
    await typeOwn(tester, 'Coupon (%)', '9.60');
    expect(find.text('You changed 3 details'), findsOne);
    expect(
      find.text(
        'Rating, Rating Agency and Coupon do not match the website. '
        'Check them, or save as they are.',
      ),
      findsOne,
    );
    await tapOn(tester, find.widgetWithText(FilledButton, 'Save to Watchlist'));
    expect(list.saves, hasLength(1));
    expect(find.text('Saved to Watchlist'), findsOne);
  });

  testWidgets('FEAT242 XC19 TC79 what no website told does not count', (
    tester,
  ) async {
    await show(tester, {'faceValue': null});
    await typeOwn(tester, 'Face Value (₹)', '1000');
    expect(find.text('Website: nothing found'), findsOne);
    expect(colorOf(tester, 'Website: nothing found'), isNot(AppColor.warning));
    expect(count, findsNothing);
  });

  testWidgets('FEAT242 XC19 TC79 the same value as the website shows nothing', (
    tester,
  ) async {
    tall(tester);
    const told = {
      'company': 'Example Finance Limited',
      'rating': 'AA-',
      'agency': 'care',
      'unrated': false,
      'faceValue': {'amountMinor': 10000000, 'currency': 'INR'},
      'payoutCycle': 'monthly',
      'listingStatus': 'listed',
      'maturityDate': '2032-01-19',
      'creditDay': 19,
      'secured': true,
    };
    var reply = answer(found, known: false);
    await openAddForm(tester, FakeEngine((_) async => ok(reply)));
    Future<void> fetchNow() async {
      await fetchIsin(tester, found);
      await tester.pumpAndSettle();
    }

    await fetchNow();
    final store = StateScope.containerOf(
      tester.element(find.byType(BondFactsView)),
    ).read(ownValuesProvider.notifier);
    for (final fact in Fact.values) {
      store.put(fact, siteValue(fact, site));
    }
    await tester.pumpAndSettle();
    final lines = find.textContaining('You changed this. Website:');
    expect(find.text('Website: nothing found'), findsNWidgets(10));
    reply = {...answer(found), ...told};
    await fetchNow();
    expect(inBox('Coupon (%)', '9.50'), findsOne);
    expect(find.text('Website: nothing found'), findsNothing);
    expect(lines, findsNothing);
    expect(useIt, findsNothing);
    expect(count, findsNothing);
    reply = {...reply, 'couponPercent': 9.55};
    await fetchNow();
    expect(find.text('You changed this. Website: 9.55'), findsOne);
    expect(lines, findsOne);
    expect(useIt, findsOne);
  });

  testWidgets('FEAT242 XC19 TC79 a saved value the website tells by now', (
    tester,
  ) async {
    tall(tester);
    final list = fourBonds()
      ..stored = {
        'b1': SavedBond(
          id: 'b1',
          version: '"v1"',
          site: saved.site,
          input: saved.input,
          own: OwnValues.none.put(
            Fact.coupon,
            siteValue(Fact.coupon, saved.site),
          ),
        ),
      };
    await openLedger(tester, list);
    await tapOn(tester, firstRow);
    expect(find.textContaining('You typed this.'), findsNothing);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    expect(inBox('Coupon (%)', '9.10'), findsOne);
    expect(find.textContaining('You changed '), findsNothing);
    expect(useIt, findsNothing);
  });

  testWidgets('FEAT242 XC19 TC155 a company name in other capital letters', (
    tester,
  ) async {
    tall(tester);
    const told = 'GOVERNMENT OF INDIA';
    await show(tester, {'company': told});
    await typeOwn(tester, 'Company Name', 'Government of India');
    expect(inBox('Company Name', 'Government of India'), findsOne);
    expect(tester.widget<FactBox>(box('Company Name')).mark, isNull);
    expect(useIt, findsNothing);
    expect(count, findsNothing);
    await typeOwn(tester, 'Company Name', 'Government of Kerala');
    expect(inBox('Company Name', 'Government of Kerala'), findsOne);
    expect(tester.widget<FactBox>(box('Company Name')).mark, BoxMark.notice);
    expect(find.text('You changed this. Website: $told'), findsOne);
    expect(useIt, findsOne);
    expect(find.text('You changed 1 detail'), findsOne);
  });

  test('FEAT242 XC19 TC155 capital letters count in every other box', () {
    final small = <Fact, Object>{
      for (final fact in Fact.values)
        if ((fact, siteValue(fact, site)) case (
          != Fact.company,
          final String told,
        ))
          fact: told.toUpperCase(),
      Fact.rating: (grade: 'aa-', agency: care),
    };
    expect(small.keys, {
      Fact.rating,
      Fact.payoutCycle,
      Fact.issuerType,
      Fact.listingStatus,
    });
    for (final MapEntry(key: fact, :value) in small.entries) {
      final own = OwnValues.none.put(fact, value);
      expect(isChanged(fact, site, own), isTrue, reason: fact.name);
    }
  });

  test('FEAT242 XC19 TC155 only capital letters of a name are looked past', () {
    bool changed(String typed) =>
        isChanged(Fact.company, site, OwnValues.none.put(Fact.company, typed));
    expect(changed('EXAMPLE finance LIMITED'), isFalse);
    for (final typed in [
      'Example  Finance Limited',
      'ExampleFinance Limited',
      ' Example Finance Limited',
      'Example Finance Limited ',
      'Example Finance Ltd',
      'Example Finance Limited.',
    ]) {
      expect(changed(typed), isTrue, reason: '"$typed"');
    }
  });

  testWidgets('FEAT242 XC19 TC156 a saved name in other capital letters', (
    tester,
  ) async {
    tall(tester);
    final list = fourBonds()
      ..stored = {
        'b1': SavedBond(
          id: 'b1',
          version: '"v1"',
          site: saved.site,
          input: saved.input,
          own: OwnValues.none.put(
            Fact.company,
            saved.site.company!.toUpperCase(),
          ),
        ),
      };
    await openLedger(tester, list);
    await tapOn(tester, firstRow);
    expect(find.textContaining('You typed this.'), findsNothing);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    expect(inBox('Company Name', saved.site.company!.toUpperCase()), findsOne);
    expect(count, findsNothing);
    expect(useIt, findsNothing);
  });

  testWidgets('FEAT242 XC19 TC80 a better own rating, also beside Unrated', (
    tester,
  ) async {
    const help = 'To keep you safe, the app uses';
    await show(tester, rated);
    await choose(tester, 'Rating', 'A');
    expect(
      colorOf(tester, 'Your rating A is better than the website: BB+'),
      AppColor.warning,
    );
    expect(find.text('$help BB+ for its warnings.'), findsOne);
    await choose(tester, 'Rating', 'D');
    expect(find.textContaining('is better than'), findsNothing);
    await show(tester, {'unrated': true});
    await choose(tester, 'Rating', 'A');
    if (find.byType(BottomSheet).evaluate().isNotEmpty) {
      await tapOn(tester, find.widgetWithText(ListTile, 'CARE'));
    }
    expect(
      find.text('Your rating A is better than the website: Unrated'),
      findsOne,
    );
    expect(find.text('$help Unrated for its warnings.'), findsOne);
  });

  test('FEAT242 XC19 TC81 which own rating is better', () {
    for (final (website, unrated, mine, want) in [
      ('AA', false, 'AAA', true),
      ('AA', false, 'AA', false),
      ('AA', false, 'A', false),
      (null, true, 'BBB-', true),
      (null, true, 'BB', false),
      (null, null, 'AAA', false),
    ]) {
      final facts = BondFacts(
        isin: found,
        rating: website,
        agency: website == null ? null : care,
        unrated: unrated,
      );
      final own = OwnValues.none.put(Fact.rating, (grade: mine, agency: care));
      expect(
        ownRatingIsBetter(facts, own),
        want,
        reason: '$website $unrated $mine',
      );
    }
  });

  FakeWatchlist changedBond() => fourBonds()
    ..stored = {
      'b1': SavedBond(
        id: 'b1',
        version: '"v1"',
        site: saved.site,
        input: saved.input,
        own: OwnValues.none
            .put(Fact.coupon, 9.6)
            .put(Fact.listingStatus, 'unlisted'),
      ),
    };

  testWidgets('FEAT242 XC19 TC82 the line in Details and Edit target', (
    tester,
  ) async {
    tall(tester);
    await openLedger(tester, changedBond());
    await tapOn(tester, firstRow);
    for (final told in ['9.10%', 'Listed']) {
      expect(
        colorOf(tester, 'You typed this. Website: $told'),
        AppColor.warning,
      );
    }
    expect(find.textContaining('You typed this. Website:'), findsNWidgets(2));
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    expect(find.text('You changed 2 details'), findsOne);
    expect(inBox('Coupon (%)', '9.60'), findsOne);
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets('FEAT242 XC19 TC83 320 dp and letters at 200 percent', (
      tester,
    ) async {
      tall(tester, width: 320);
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await show(tester, rated);
      await choose(tester, 'Rating', 'AAA');
      await typeOwn(tester, 'Coupon (%)', '0');
      expect(tester.takeException(), isNull);
      expect(find.text('You changed 3 details'), findsOne);
      await tester.pumpWidget(const SizedBox());
      await openLedger(tester, changedBond());
      await tapOn(tester, firstRow);
      expect(tester.takeException(), isNull);
    });

    testWidgets('FEAT250 XC1 TC36 More stands at the right end', (
      tester,
    ) async {
      Future<void> put(double width, double letters, String text) =>
          tester.pumpWidget(
            MaterialApp(
              localizationsDelegates: AppLocalizations.localizationsDelegates,
              home: Scaffold(
                body: Center(
                  child: MediaQuery(
                    data: MediaQueryData(
                      textScaler: TextScaler.linear(letters),
                    ),
                    child: SizedBox(
                      width: width,
                      child: MoreRow(text, moreSpoken: 'More', onMore: () {}),
                    ),
                  ),
                ),
              ),
            ),
          );
      const long =
          'Volume in 30 days: 8,200 bonds · ₹ 82,00,000 · 310 trades, and more';
      for (final width in [288.0, 380.0]) {
        for (final letters in [1.0, 2.0]) {
          for (final text in ['Short', long]) {
            await put(width, letters, text);
            expect(tester.takeException(), isNull);
            final row = tester.getRect(find.byType(MoreRow));
            final more = tester.getRect(find.byType(TextButton));
            expect(more.right, row.right, reason: '$width $letters $text');
          }
        }
      }
    });
  });
}
