import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_view.dart';
import 'package:app/features/watchlist/presentation/widgets/remove_window.dart';
import 'package:app/features/watchlist/presentation/widgets/saved_groups.dart';
import 'package:app/features/watchlist/presentation/widgets/value_per_unit_row.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, ok, openAddForm;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat009_risk_test.dart' show colorOf, inBox;
import 'feat018_target_fields_test.dart' show amount, quantity, type, typed;
import 'feat020_broker_test.dart' show broker;
import 'feat022_card_line_test.dart' show tall;
import 'feat022_ledger_test.dart' show fourBonds, infra, openLedger;
import 'feat022_ledger_test.dart' as ledger show list;
import 'feat242_own_values_test.dart' show tapOn, typeOwn;
import 'watchlist_fake.dart';

const care = Agency('care');
final facts = BondFacts(
  isin: 'INE000Y05678',
  company: 'Example Infra Limited',
  rating: 'AA-',
  agency: care,
  unrated: false,
  couponPercent: 9.1,
  faceValueMinor: 100000000,
  payoutCycle: 'atMaturity',
  issuerType: 'corporate_bond',
  listingStatus: 'listed',
  maturityDate: DateTime.utc(2030, 3, 31),
  secured: false,
  ratingSignals: [
    RatingSignal(
      agency: care,
      kind: SignalKind.lowered,
      from: 'AA',
      to: 'AA-',
      on: DateTime.utc(2026, 10, 9),
    ),
  ],
);
final saved = SavedBond(
  id: 'b1',
  site: facts,
  version: '"v1"',
  input: const OwnerInput(
    expectedYield: 9.4,
    targetMinor: 100000000,
    quantity: 1,
    broker: 'GoldenPi',
    note: 'Seen at GoldenPi',
  ),
);

final detailsPage = find.byType(SavedGroups);
final dots = find.byTooltip('More actions');
final hold = find.byType(HoldButton);

/// A finger that stays while the app draws at its usual pace.
Future<void> stay(WidgetTester tester, int milliseconds) async {
  const frame = 20;
  for (var gone = 0; gone < milliseconds; gone += frame) {
    await tester.pump(const Duration(milliseconds: frame));
  }
}

/// Types the ISIN one character after the other, as a person does.
Future<void> keys(WidgetTester tester, String text) async {
  await tester.enterText(isinToType, '');
  for (var end = 1; end <= text.length; end++) {
    await tester.enterText(isinToType, text.substring(0, end));
  }
}

final ledgerList = ledger.list;
final isinToType = find.descendant(
  of: find.byType(Dialog),
  matching: find.byType(TextField),
);

void main() {
  late FakeWatchlist list;
  setUp(() => list = fourBonds()..stored = {'b1': saved});

  Future<void> openDetails(WidgetTester tester) async {
    await openLedger(tester, list);
    await tapOn(tester, firstRow);
  }

  Future<void> openRemove(WidgetTester tester) async {
    await openDetails(tester);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Remove from Watchlist'));
  }

  testWidgets('FEAT026 AC2 TC31 everything about one saved bond', (
    tester,
  ) async {
    await openDetails(tester);
    for (final text in [
      'INE000Y05678',
      'Danger: CARE lowered it',
      'A. IDENTITY',
      'B. FINANCIAL ECONOMICS',
      'C. STRUCTURE & TERMS',
      'D. TARGET PARAMETERS',
      'All interest comes on 31 Mar 2030. No early warning.',
      'Default History',
      'Not checked yet',
      'No assets protect your money.',
    ]) {
      expect(find.text(text), findsAtLeast(1), reason: text);
    }
    await tapOn(tester, find.byTooltip('Show amounts'));
    for (final (label, value) in [
      ('Company Name', 'Example Infra Limited'),
      ('Rating', 'AA-'),
      ('Rating Agency', 'CARE'),
      ('Coupon (%)', '9.10'),
      ('Expected Yield (%)', '9.40'),
      ('Face Value (₹)', '₹\u00a010,00,000'),
      ('Payout Cycle', 'At maturity'),
      ('Issuer Type', 'Corporate bond'),
      ('Listing Status', 'Listed'),
      ('Maturity Date', '31 Mar 2030'),
      ('Interest Credit Day', 'At maturity'),
      ('Security', 'Unsecured'),
      ('Target Invested (₹)', '10,00,000'),
      ('Planned Quantity', '1'),
      ('Broker Platform', 'GoldenPi'),
      ('Source Note', 'Seen at GoldenPi'),
    ]) {
      expect(inBox(label, value), findsOne, reason: label);
    }
    expect(
      find.descendant(
        of: find.byType(ValuePerUnitRow),
        matching: find.text('₹\u00a010,00,000'),
      ),
      findsOne,
    );
    expect(find.byIcon(Icons.edit_outlined), findsNothing);
    expect(find.text('All needed'), findsNothing);
    expect(find.text('Optional'), findsNothing);
    expect(find.byType(FloatingActionButton), findsNothing);
    expect(find.text('ADD FORM'), findsNothing);
    await tapOn(tester, find.byTooltip('Back'));
    expect(find.byType(Ledger), findsOne);
  });

  testWidgets('FEAT246 AC7 TC46 Details shows a dash for an unknown day', (
    tester,
  ) async {
    list.stored = {
      'b1': SavedBond(
        id: 'b1',
        site: BondFacts(
          isin: facts.isin,
          payoutCycle: 'monthly',
          maturityDate: DateTime.utc(2030, 3, 15),
        ),
      ),
    };
    await openDetails(tester);
    expect(inBox('Interest Credit Day', '—'), findsOne);
    expect(find.text('Company name missing'), findsOne);
    expect(inBox('Company Name', '—'), findsOne);
    expect(inBox('Expected Yield (%)', '—'), findsOne);
    expect(find.text('15'), findsNothing);
  });

  testWidgets('FEAT026 AC2 TC36 Details shows the asset cover', (tester) async {
    for (final (cover, text, color) in const [
      (AssetCover(percent: 110), '110% covered', AppColor.success),
      (AssetCover(percent: 80), '80% covered', AppColor.warning),
      (AssetCover(percent: 60), '60% covered', AppColor.error),
      (null, 'Cover not known', AppColor.warning),
    ]) {
      list.stored = {
        'b1': SavedBond(
          id: 'b1',
          site: BondFacts(isin: facts.isin, secured: true, assetCover: cover),
        ),
      };
      await openDetails(tester);
      expect(find.text('Secured'), findsOne);
      expect(find.text(text), findsOne);
      expect(colorOf(tester, text), color);
      expect(
        find.text('Low asset cover'),
        text.startsWith('60') ? findsOne : findsNothing,
      );
      await tester.pumpWidget(const SizedBox());
    }
    list.stored = {
      'b1': SavedBond(
        id: 'b1',
        site: BondFacts(isin: facts.isin, secured: false),
        own: OwnValues.none.put(Fact.secured, true),
      ),
    };
    await openDetails(tester);
    expect(find.textContaining('overed'), findsNothing);
    expect(find.text('Cover not known'), findsNothing);
  });

  testWidgets('FEAT026 AC2 TC38 every box stands where the Add form has it', (
    tester,
  ) async {
    const labels = [
      'Company Name',
      'Rating',
      'Rating Agency',
      'Coupon (%)',
      'Expected Yield (%)',
      'Face Value (₹)',
      'Payout Cycle',
      'Issuer Type',
      'Listing Status',
      'Maturity Date',
      'Interest Credit Day',
      'Default History',
      'Security',
      'Liquidity',
      'Target Invested (₹)',
      'Planned Quantity',
      'Value per unit',
      'Broker Platform',
      'Source Note',
    ];
    tall(tester);
    List<(String, double)> places() {
      final all =
          [
            for (final label in labels)
              (label, tester.getTopLeft(find.text(label))),
          ]..sort((a, b) {
            final down = a.$2.dy.compareTo(b.$2.dy);
            return down != 0 ? down : a.$2.dx.compareTo(b.$2.dx);
          });
      return [for (final (label, at) in all) (label, at.dx)];
    }

    await openAddForm(
      tester,
      FakeEngine((_) async => ok(answer(found))),
      watchlist: FakeWatchlist(),
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    final form = places();
    expect([for (final (label, _) in form) label], labels);
    await tester.pumpWidget(const SizedBox());
    await openDetails(tester);
    expect(places(), form);
  });

  testWidgets('FEAT026 AC2 TC39 what a buyer must know stands above group A', (
    tester,
  ) async {
    list.stored = {
      'b1': SavedBond(
        id: 'b1',
        site: BondFacts(
          isin: facts.isin,
          paidLast: PaidLast.subordinated,
          earlyEnd: EarlyEnd(DateTime.utc(2028, 6, 20)),
        ),
      ),
    };
    await openDetails(tester);
    double top(String text) => tester.getTopLeft(find.text(text)).dy;
    expect(top('Can end early'), greaterThan(top('INE000Y05678')));
    expect(
      top('Paid last if the company fails'),
      greaterThan(top('Can end early')),
    );
    expect(
      top('A. IDENTITY'),
      greaterThan(top('Paid last if the company fails')),
    );
  });

  testWidgets('FEAT026 AC2 TC40 history and cover are open, without More', (
    tester,
  ) async {
    list.stored = {
      'b1': SavedBond(
        id: 'b1',
        site: BondFacts(
          isin: facts.isin,
          rating: 'AA-',
          agency: care,
          secured: true,
          assetCover: const AssetCover(percent: 110, text: 'First charge'),
          ratingHistory: [
            AgencyHistory(
              agency: care,
              changes: [
                RatingChange(
                  kind: ChangeKind.lowered,
                  rating: 'AA-',
                  on: DateTime.utc(2026, 10, 9),
                ),
              ],
            ),
          ],
        ),
      ),
    };
    await openDetails(tester);
    double top(Finder text) => tester.getTopLeft(text).dy;
    final history = top(find.text('Rating history'));
    expect(history, greaterThan(top(find.text('Rating'))));
    expect(history, lessThan(top(find.text('B. FINANCIAL ECONOMICS'))));
    expect(find.text('▼ Lowered'), findsOne);
    final how = top(find.text('How is it secured?'));
    expect(how, greaterThan(top(find.text('Security'))));
    expect(how, lessThan(top(find.text('Liquidity'))));
    expect(find.textContaining('First charge'), findsOne);
    expect(find.byType(Dialog), findsNothing);
    expect(
      find.descendant(of: detailsPage, matching: find.byType(TextButton)),
      findsNothing,
      reason: 'no More but the one of the websites',
    );
  });

  testWidgets('FEAT026 AC2 TC37 Back keeps the place in the ledger', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(412 * 3, 700 * 3);
    addTearDown(tester.view.reset);
    await openLedger(tester, list);
    ScrollPosition place() =>
        tester.state<ScrollableState>(ledgerList).position;
    place().jumpTo(300);
    await tester.pumpAndSettle();
    await tester.tap(firstRow.hitTestable());
    await tester.pumpAndSettle();
    await tapOn(tester, find.byTooltip('Back'));
    expect(place().pixels, 300);
    await tester.tap(find.byTooltip('Add bond'));
    await tester.pumpAndSettle();
    await tapOn(tester, find.text('LEDGER 4'));
    expect(place().pixels, 0, reason: 'only Back from Details keeps it');
  });

  testWidgets('FEAT026 AC2 TC32 Hide amounts in Details', (tester) async {
    await openDetails(tester);
    expect(find.text('••••'), findsNWidgets(2));
    expect(find.text('₹\u00a010,00,000'), findsOne, reason: 'the face value');
  });

  testWidgets('FEAT026 AC2 TC33 See details opens the bond of the alert', (
    tester,
  ) async {
    await openLedger(tester, list);
    await tapOn(tester, find.text('See details'));
    expect(detailsPage, findsOne);
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.byType(Ledger), findsOne);
  });

  testWidgets('FEAT026 AC2 TC34 Details could not be read', (tester) async {
    await openLedger(tester, list);
    list.broken = true;
    await tapOn(tester, firstRow);
    expect(find.text('Could not load this bond'), findsOne);
    list.broken = false;
    await tapOn(tester, find.text('Try again'));
    expect(detailsPage, findsOne);
  });

  testWidgets('FEAT034 AC1 TC1 FEAT035 AC1 TC1 the menu, without a share', (
    tester,
  ) async {
    await openDetails(tester);
    await tapOn(tester, dots);
    Finder inMenu(String text) => find.descendant(
      of: find.byType(BottomSheet),
      matching: find.text(text),
    );
    expect(inMenu('INE000Y05678'), findsOne);
    expect(inMenu('View history'), findsOne);
    expect(inMenu('COMING SOON'), findsOne);
    expect(find.text('Edit target'), findsOne);
    expect(colorOf(tester, 'Remove from Watchlist'), AppColor.error);
    expect(
      find.descendant(
        of: find.byType(BottomSheet),
        matching: find.textContaining('hare'),
      ),
      findsNothing,
    );
    await tapOn(tester, find.text('View history'));
    expect(find.text('View history'), findsOne);
  });

  testWidgets(
    'FEAT036 AC4 TC31 FEAT037 AC1 TC1 the ISIN and 2 seconds remove',
    (tester) async {
      await openRemove(tester);
      expect(
        find.text(
          'This entry and its history are deleted. This cannot be undone. '
          'Bonds in your Portfolio are never deleted here.',
        ),
        findsOne,
      );
      expect(hold, findsNothing);
      await keys(tester, 'ine000y0');
      await tester.pump();
      expect(find.text('8 of 12'), findsOne);
      await keys(tester, 'INE000Y05679');
      await tester.pump();
      expect(find.text('This is not the ISIN of this bond.'), findsOne);
      expect(hold, findsNothing);
      await keys(tester, 'INE000Y05678');
      await tester.pumpAndSettle();
      await tester.ensureVisible(hold);
      await tester.pumpAndSettle();
      final short = await tester.startGesture(tester.getCenter(hold));
      await tester.pump();
      await stay(tester, 1960);
      await short.up();
      await tester.pumpAndSettle();
      expect(list.removed, isEmpty);
      final away = await tester.startGesture(tester.getCenter(hold));
      await tester.pump();
      await tester.pump(const Duration(seconds: 1));
      await away.moveBy(const Offset(0, 200));
      await tester.pump(const Duration(seconds: 2));
      await away.up();
      expect(list.removed, isEmpty);
      list.pages = [const LedgerPage(rows: [], watching: 0)];
      final long = await tester.startGesture(tester.getCenter(hold));
      await tester.pump();
      await stay(tester, 2060);
      await tester.pumpAndSettle();
      await long.up();
      expect(list.removed, ['b1']);
      expect(find.text('No bonds in your watchlist yet'), findsOne);
    },
  );

  testWidgets('FEAT036 XC3 TC32 the app is left during the hold', (
    tester,
  ) async {
    await openRemove(tester);
    await keys(tester, 'INE000Y05678');
    await tester.pumpAndSettle();
    await tester.ensureVisible(hold);
    await tester.pumpAndSettle();
    final finger = await tester.startGesture(tester.getCenter(hold));
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
    await tester.pump(const Duration(seconds: 2));
    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pump(const Duration(seconds: 2));
    await finger.up();
    expect(list.removed, isEmpty);
  });

  testWidgets('FEAT036 AC4 TC37 a late frame never removes for a finger that '
      'is up', (tester) async {
    await openRemove(tester);
    await keys(tester, 'INE000Y05678');
    await tester.pumpAndSettle();
    await tester.ensureVisible(hold);
    await tester.pumpAndSettle();
    final finger = await tester.startGesture(tester.getCenter(hold));
    await tester.pump();
    await stay(tester, 1200);
    await tester.pump(const Duration(milliseconds: 900));
    await tester.pump(const Duration(milliseconds: 900));
    await finger.up();
    await tester.pumpAndSettle();
    expect(list.removed, isEmpty);
    final again = await tester.startGesture(tester.getCenter(hold));
    await tester.pump();
    await stay(tester, 1980);
    await tester.pump(const Duration(seconds: 1));
    await again.up();
    await tester.pumpAndSettle();
    expect(list.removed, isEmpty);
    final long = await tester.startGesture(tester.getCenter(hold));
    await tester.pump();
    await stay(tester, 2060);
    await long.up();
    await tester.pumpAndSettle();
    expect(list.removed, ['b1']);
  });

  testWidgets('FEAT036 AC5 TC33 Remove failed, then Cancel', (tester) async {
    list.removals = [false];
    await openRemove(tester);
    await keys(tester, 'INE000Y05678');
    await tester.pumpAndSettle();
    await tester.ensureVisible(hold);
    await tester.pumpAndSettle();
    final finger = await tester.startGesture(tester.getCenter(hold));
    await tester.pump();
    await stay(tester, 2060);
    await finger.up();
    await tester.pumpAndSettle();
    expect(find.text('Could not remove the bond. Please try again.'), findsOne);
    await tapOn(tester, find.text('Cancel'));
    expect(detailsPage, findsOne);
  });

  testWidgets('FEAT035 AC2 TC2 Edit target changes a saved bond', (
    tester,
  ) async {
    await openDetails(tester);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    expect(typed(tester, quantity), '1');
    expect(typed(tester, amount), '10,00,000');
    expect(typed(tester, broker), 'GoldenPi');
    expect(find.text('I already bought this bond'), findsNothing);
    expect(find.byTooltip('Clear ISIN'), findsNothing);
    await type(tester, quantity, '2');
    await typeOwn(tester, 'Coupon (%)', '9.60');
    list.outcomes = [const ChangedMeanwhile(), const Saved('b1')];
    await tapOn(tester, find.text('Save changes'));
    expect(find.text('This bond was changed or removed meanwhile'), findsOne);
    await tapOn(tester, find.text('Save changes'));
    expect(list.changes.last.input.quantity, 2);
    expect(list.changes.last.own, OwnValues.none.put(Fact.coupon, 9.6));
    expect(detailsPage, findsOne);
  });

  testWidgets('FEAT011 AC9 TC34 Save changes shows the refusals of the '
      'company', (tester) async {
    await openDetails(tester);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    final button = find.text('Save changes');
    const bought =
        'You already own a bond of this company. '
        'Your core rule: one company, one bond.';
    for (final (outcome, title, help) in [
      (
        const CompanyWatched(
          isin: 'INE000X01234',
          company: 'Example Finance Limited',
        ),
        'You already watch another bond of this company',
        'Example Finance Limited. '
            'Remove it first, or add a bond of another company.',
      ),
      (const CompanyBought(), bought, null),
    ]) {
      list.outcomes = [outcome];
      await tapOn(tester, button);
      expect(find.text(title), findsOne);
      if (help != null) expect(find.text(help), findsOne);
      expect(
        tester.getRect(find.text(title)).bottom,
        lessThan(tester.getRect(button).top),
      );
      expect(detailsPage, findsNothing, reason: 'still the form');
    }
    await type(tester, quantity, '2');
    expect(find.text(bought), findsNothing);
  });

  testWidgets('FEAT035 AC2 TC3 a bond that ended or is risky can be changed', (
    tester,
  ) async {
    list.stored = {
      'b1': SavedBond(
        id: 'b1',
        site: BondFacts(
          isin: infra.isin,
          rating: 'D',
          agency: care,
          maturityDate: DateTime.utc(2010),
        ),
      ),
    };
    await openDetails(tester);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    await type(tester, quantity, '2');
    await tapOn(tester, find.text('Save changes'));
    expect(list.changes, hasLength(1));
    expect(find.text('Go back'), findsNothing);
  });

  testWidgets('FEAT046 AC2 TC3 Edit target has the tabs and keeps its values', (
    tester,
  ) async {
    Future<void> edit() async {
      await tapOn(tester, firstRow);
      expect(find.text('ADD FORM'), findsNothing);
      await tapOn(tester, dots);
      await tapOn(tester, find.text('Edit target'));
    }

    await openLedger(tester, list);
    await edit();
    await type(tester, quantity, '5');
    await typeOwn(tester, 'Coupon (%)', '9.60');
    await tapOn(tester, find.text('ADD FORM'));
    expect(find.text('Save changes'), findsOne);
    await tapOn(tester, find.text('LEDGER 4'));
    expect(find.byType(Ledger), findsOne);
    expect(list.changes, isEmpty);
    await tapOn(tester, find.text('ADD FORM'));
    expect(find.text('Save to Watchlist'), findsOne);
    expect(typed(tester, quantity), isEmpty);
    await tapOn(tester, find.text('LEDGER 4'));
    await edit();
    expect(typed(tester, quantity), '5');
    expect(inBox('Coupon (%)', '9.60'), findsOne);
    await tapOn(tester, find.text('Cancel'));
    expect(detailsPage, findsOne);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    expect(typed(tester, quantity), '5');
    await tapOn(tester, find.text('Save changes'));
    expect(list.changes.single.input.quantity, 5);
    expect(detailsPage, findsOne);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    expect(typed(tester, quantity), '1', reason: 'a saved draft is gone');
  });

  testWidgets('FEAT046 AC2 TC2 Back leaves Edit target, the add form stays', (
    tester,
  ) async {
    await openLedger(tester, list);
    await tester.tap(find.byType(FloatingActionButton));
    await tester.pumpAndSettle();
    await type(tester, quantity, '77');
    await tapOn(tester, find.text('LEDGER 4'));
    await tapOn(tester, firstRow);
    await tapOn(tester, dots);
    await tapOn(tester, find.text('Edit target'));
    await type(tester, quantity, '5');
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(detailsPage, findsOne);
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    await tapOn(tester, find.text('ADD FORM'));
    expect(typed(tester, quantity), '77');
  });

  testWidgets('FEAT036 XC4 TC34 TalkBack, touch and contrast', (tester) async {
    final handle = tester.ensureSemantics();
    await openRemove(tester);
    await keys(tester, 'INE000Y05678');
    await tester.pumpAndSettle();
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    tester.semantics.longPress(
      find.semantics.byLabel('Hold 2 seconds to remove'),
    );
    await tester.pump();
    await stay(tester, 2060);
    await tester.pumpAndSettle();
    expect(list.removed, ['b1']);
    handle.dispose();
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets(
      'FEAT026 XC1 TC35 FEAT036 XC5 TC35 320 dp, letters at 200 percent',
      (tester) async {
        tester.view.physicalSize = const Size(320, 700);
        tester.view.devicePixelRatio = 1;
        tester.platformDispatcher.textScaleFactorTestValue = 2;
        addTearDown(tester.view.reset);
        addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
        await openLedger(tester, list);
        await tapOn(tester, find.text('See details'));
        expect(tester.takeException(), isNull);
        await tapOn(tester, dots);
        expect(tester.takeException(), isNull);
        await tapOn(tester, find.text('Remove from Watchlist'));
        expect(tester.takeException(), isNull);
        await keys(tester, 'INE000Y05678');
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
      },
    );
  });
}
