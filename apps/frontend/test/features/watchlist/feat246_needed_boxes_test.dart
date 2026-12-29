import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/fact_source.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, noPlan, ok, openAddForm;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat009_risk_test.dart' show box, inBox;
import 'feat018_target_fields_test.dart' show type;
import 'feat021_save_test.dart' show yieldField;
import 'feat022_card_line_test.dart' show tall;
import 'feat022_ledger_test.dart' show openLedger;
import 'feat034_details_test.dart' show detailsPage;
import 'feat242_own_values_test.dart' show choose, tapOn, typeOwn;
import 'feat243_wait_test.dart' show save;
import 'watchlist_fake.dart';

const care = Agency('care');
final full = BondFacts(
  isin: found,
  company: 'Example Finance Limited',
  rating: 'AA+',
  agency: care,
  couponPercent: 9.5,
  faceValueMinor: 100000,
  payoutCycle: 'monthly',
  issuerType: 'ncd',
  listingStatus: 'listed',
  maturityDate: DateTime.utc(2029, 3, 31),
  creditDay: 31,
  secured: true,
);
final notes = find.byType(NeededNote);

void main() {
  test('FEAT246 AC1 TC31 the twelve boxes', () {
    expect(emptyBoxes(const BondFacts(isin: found), null), {
      ...NeededBox.values,
    });
    expect(emptyBoxes(full, 9.65), isEmpty);
    expect(emptyBoxes(full, null), {NeededBox.expectedYield});
  });

  test('FEAT246 AC2 TC32 answers that count as full', () {
    final unrated = OwnValues.none.put(Fact.rating, (
      grade: null,
      agency: null,
    ));
    expect(emptyBoxes(unrated.over(full), 9.65), isEmpty);
    const site = BondFacts(isin: found, noEndDate: true);
    expect(
      emptyBoxes(site, null),
      isNot(contains(NeededBox.maturityDate)),
      reason: 'No end date is an answer',
    );
    const once = BondFacts(isin: found, payoutCycle: 'atMaturity');
    expect(emptyBoxes(once, null), isNot(contains(NeededBox.creditDay)));
    const cycle = BondFacts(isin: found, payoutCycle: 'monthly');
    expect(emptyBoxes(cycle, null), contains(NeededBox.creditDay));
    const agency = BondFacts(isin: found, rating: 'AA');
    expect(emptyBoxes(agency, null), contains(NeededBox.agency));
    final told = BondFacts(
      isin: found,
      sources: FactSources(
        facts: {Fact.coupon: FactSource('nsdl', DateTime.utc(2026, 12, 27))},
      ),
    );
    expect(
      emptyBoxes(told, null).intersection({NeededBox.rating, NeededBox.agency}),
      isEmpty,
      reason: 'a website found the bond: Not known is full',
    );
  });

  Future<FakeWatchlist> open(
    WidgetTester tester, {
    required Set<NeededBox> missing,
    bool known = true,
  }) async {
    final list = FakeWatchlist()
      ..outcomes = [DetailsMissing(missing), const Saved('b1')];
    await openAddForm(
      tester,
      FakeEngine((_) async => ok(answer(found, known: known))),
      watchlist: list,
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    return list;
  }

  testWidgets('FEAT246 AC1 AC3 TC33 the empty boxes turn red and are named', (
    tester,
  ) async {
    final list = await open(
      tester,
      missing: {
        NeededBox.expectedYield,
        NeededBox.payoutCycle,
        NeededBox.secured,
      },
    );
    expect(find.text('All needed'), findsNWidgets(3));
    expect(find.text('Optional'), findsOne);
    expect(notes, findsNothing, reason: 'red only after Save');
    await tapOn(tester, save);
    expect(find.text('3 details still needed'), findsOne);
    expect(
      find.text('Expected Yield, Payout Cycle, Security'),
      findsOne,
      reason: 'in the order of the form',
    );
    expect(notes, findsNWidgets(3));
    expect(
      tester.getRect(notes.first).left,
      greaterThanOrEqualTo(tester.getRect(yieldField).left),
      reason: 'under Expected Yield',
    );
    await type(tester, yieldField, '9.65');
    await tester.pumpAndSettle();
    expect(find.text('2 details still needed'), findsOne);
    await choose(tester, 'Payout Cycle', 'Monthly');
    expect(find.text('1 detail still needed'), findsOne);
    await choose(tester, 'Security', 'Secured');
    expect(find.textContaining('still needed'), findsNothing);
    expect(notes, findsNothing);
    await tapOn(tester, save);
    expect(list.saves, hasLength(2));
    expect(find.text('Saved to Watchlist'), findsOne);
  });

  testWidgets('FEAT246 AC1 TC50 an unknown listing is a box to fill', (
    tester,
  ) async {
    final body = {...answer(found), 'listingStatus': 'unknown'};
    await openAddForm(
      tester,
      FakeEngine((_) async => ok(body)),
      watchlist: FakeWatchlist()
        ..outcomes = [
          const DetailsMissing({NeededBox.listingStatus}),
        ],
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    await tapOn(tester, save);
    expect(find.text('1 detail still needed'), findsOne);
    expect(notes, findsOne);
  });

  testWidgets('FEAT246 AC1 TC48 Save goes to the empty Expected Yield', (
    tester,
  ) async {
    await open(tester, missing: {NeededBox.expectedYield, NeededBox.secured});
    await tapOn(tester, save);
    final field = tester.widget<TextField>(
      find.byWidgetPredicate(
        (part) => part is TextField && part.decoration?.hintText == 'e.g. 9.65',
      ),
    );
    expect(field.focusNode!.hasFocus, isTrue);
    expect(yieldField.hitTestable(), findsOne);
  });

  testWidgets('FEAT246 AC1 TC49 another empty box does not move the page', (
    tester,
  ) async {
    await open(tester, missing: {NeededBox.secured});
    await tapOn(tester, save);
    expect(find.text('1 detail still needed').hitTestable(), findsOne);
  });

  testWidgets('FEAT246 XC1 TC34 no website knows the bond: twelve boxes', (
    tester,
  ) async {
    await open(tester, missing: {...NeededBox.values}, known: false);
    for (final (hint, count) in [
      ('Type the company name', 1),
      ('Choose', 7),
      ('e.g. 9.50', 1),
      ('e.g. 1,000', 1),
      ('e.g. 31', 1),
    ]) {
      expect(find.text(hint), findsNWidgets(count), reason: hint);
    }
    await tapOn(tester, save);
    expect(find.text('12 details still needed'), findsOne);
    expect(
      find.text(
        'Fill them in from the page of your broker, or tap Fetch again later.',
      ),
      findsOne,
    );
    expect(notes, findsNWidgets(12));
    await typeOwn(tester, 'Company Name', 'Example Finance Limited');
    expect(find.text('11 details still needed'), findsOne);
  });

  testWidgets('FEAT246 AC2 TC35 Unrated fills Rating and Agency', (
    tester,
  ) async {
    await open(tester, missing: {NeededBox.rating, NeededBox.agency});
    await tapOn(tester, save);
    expect(find.text('2 details still needed'), findsOne);
    await choose(tester, 'Rating', 'Unrated');
    expect(notes, findsNothing);
    expect(find.textContaining('still needed'), findsNothing);
  });

  testWidgets('FEAT246 AC5 TC36 an older bond stays, Fill in opens its form', (
    tester,
  ) async {
    const old = WatchedBond(
      id: 'b1',
      isin: found,
      companyKey: 'x',
      tier: BondTier.watching,
      missing: {NeededBox.company, NeededBox.expectedYield},
    );
    final list = FakeWatchlist()
      ..pages = [
        const LedgerPage(rows: [old], watching: 1),
      ]
      ..stored = {
        'b1': const SavedBond(
          id: 'b1',
          site: BondFacts(isin: found, payoutCycle: 'halfYearly'),
        ),
      }
      ..outcomes = [
        const DetailsMissing({NeededBox.company}),
      ];
    await openLedger(tester, list);
    expect(find.text('Company name missing'), findsOne);
    expect(find.text('2 details missing'), findsOne);
    expect(find.text('Company Name, Expected Yield'), findsOne);
    await tapOn(tester, find.text('Fill in'));
    expect(find.text('Save changes'), findsOne);
    await tapOn(tester, find.text('Save changes'));
    expect(find.text('1 detail still needed'), findsOne);
    expect(list.changes, hasLength(1));
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(detailsPage, findsOne);
  });

  testWidgets('FEAT246 XC2 TC37 TalkBack, touch and contrast', (tester) async {
    // A field that is half scrolled away would be measured too small.
    tall(tester);
    final handle = tester.ensureSemantics();
    await open(tester, missing: {...NeededBox.values}, known: false);
    await tapOn(tester, save);
    expect(find.bySemanticsLabel(RegExp('^12 details still needed')), findsOne);
    expect(
      find.bySemanticsLabel(RegExp('Company Name[\\s\\S]*Needed')),
      findsOne,
    );
    expect(
      tester.getRect(find.text('Cancel')).bottom,
      lessThan(4000),
      reason: 'the whole form is in view, so every field is measured',
    );
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    handle.dispose();
  });

  testWidgets('FEAT246 AC1 TC38 red border on the empty box', (tester) async {
    await open(tester, missing: {NeededBox.secured});
    await tapOn(tester, save);
    final frame = tester
        .widgetList<DecoratedBox>(
          find.descendant(
            of: find.widgetWithText(FactBox, 'Security'),
            matching: find.byType(DecoratedBox),
          ),
        )
        .map((one) => one.decoration)
        .whereType<BoxDecoration>()
        .firstWhere((one) => one.border != null);
    expect((frame.border! as Border).top.color, AppColor.error);
    expect((frame.border! as Border).top.width, 2);
  });

  testWidgets(
    'FEAT246 AC7 TC45 the day of an estimated date is no credit day',
    (tester) async {
      final list = FakeWatchlist()
        ..outcomes = [
          const DetailsMissing({NeededBox.creditDay}),
          const Saved('b1'),
        ];
      final facts = {
        ...answer(found),
        'payoutCycle': 'monthly',
        'creditDay': null,
        'nextInterestDate': '2026-12-30',
        'nextInterestEstimated': true,
        'payoutPlan': {
          ...noPlan,
          'monthsLeft': 21,
          'nextInterestDate': '2026-12-30',
          'nextInterestEstimated': true,
        },
      };
      await openAddForm(
        tester,
        FakeEngine((_) async => ok(facts)),
        watchlist: list,
      );
      await fetchIsin(tester, found);
      await tester.pumpAndSettle();
      expect(find.text('Next interest: 30 Dec 2026 (estimated)'), findsOne);
      expect(inBox('Interest Credit Day', '30'), findsNothing);
      await tapOn(tester, save);
      expect(find.text('1 detail still needed'), findsOne);
      expect(notes, findsOne);
      await typeOwn(tester, 'Interest Credit Day', '30');
      expect(notes, findsNothing);
      expect(inBox('Interest Credit Day', '30'), findsOne);
      expect(
        tester.widget<FactBox>(box('Interest Credit Day')).own,
        isTrue,
        reason: 'the typed day counts, also when it is the estimated one',
      );
      await tapOn(tester, save);
      expect(list.saves.last.own.creditDay, 30);
      expect(find.text('Saved to Watchlist'), findsOne);
    },
  );

  testWidgets('FEAT246 AC1 TC41 Coupon keeps its height beside Needed', (
    tester,
  ) async {
    await open(tester, missing: {NeededBox.expectedYield});
    double height() => tester
        .getSize(
          find
              .descendant(
                of: find.widgetWithText(FactBox, 'Coupon (%)'),
                matching: find.byType(DecoratedBox),
              )
              .first,
        )
        .height;
    final before = height();
    await tapOn(tester, save);
    expect(notes, findsOne);
    expect(height(), before);
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets('FEAT246 XC3 TC39 320 dp and letters at 200 percent', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(320, 6000);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await open(tester, missing: {...NeededBox.values}, known: false);
      await tapOn(tester, save);
      expect(tester.takeException(), isNull);
    });
    testWidgets('FEAT246 XC3 TC40 320 dp and letters at 125 percent', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(320, 6000);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 1.25;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await open(tester, missing: {...NeededBox.values}, known: false);
      expect(tester.takeException(), isNull);
    });
  });
}
