import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/liquidity_box.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, clear, fetchIsin, found, ok, openAddForm, unknown;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat009_risk_test.dart' show colorOf;
import 'feat018_target_fields_test.dart' show quantity, type;
import 'feat022_ledger_test.dart' show fourBonds, openLedger;
import 'feat034_details_test.dart' as details show saved;
import 'feat242_own_values_test.dart' show tapOn;
import 'feat243_wait_test.dart' show save;
import 'watchlist_fake.dart';

final christmas = DateTime.utc(2026, 12, 24);
final liquid = Liquidity(
  grade: LiquidityGrade.liquid,
  daysKnown: 30,
  daysTraded: 25,
  lastTraded: christmas,
  lastPriceMinor: 99850,
  bonds: 8200,
  valueMinor: 820000000,
  trades: 310,
  bondsPerDay: 328,
  latest: [
    for (var day = 24; day > 19; day--)
      TradedDay(
        on: DateTime.utc(2026, 12, day),
        bonds: 300 + day,
        valueMinor: 30000000,
        priceMinor: day == 20 ? null : 99850,
      ),
  ],
  asOf: christmas,
);
final thin = Liquidity(
  grade: LiquidityGrade.thin,
  daysKnown: 30,
  daysTraded: 3,
  lastTraded: christmas,
  bonds: 12,
  valueMinor: 1200000,
  trades: 3,
  bondsPerDay: 4,
  asOf: christmas,
);
final none = Liquidity(
  grade: LiquidityGrade.noTrades,
  daysKnown: 30,
  asOf: christmas,
);
const small = 'Small quantity for this bond';
const large = 'Large quantity for this bond';
const plan = 'You plan to buy';
const traded = 'This bond was traded on 3 of the last 30 days.';
const only = 'Average: only 4 bonds a day. Selling early can take many days.';
final unchecked = find.descendant(
  of: find.byType(LiquidityBox),
  matching: find.text('Not checked yet'),
);
final more = find.descendant(
  of: find.byType(LiquidityBox),
  matching: find.text('More'),
);

void main() {
  Future<FakeWatchlist> open(WidgetTester tester, List<Liquidity> days) async {
    final list = FakeWatchlist()..days = days;
    await openAddForm(
      tester,
      FakeEngine(
        (request) async => ok(answer(request.url.queryParameters['isin']!)),
      ),
      watchlist: list,
    );
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    return list;
  }

  testWidgets('FEAT248 AC11 TC51 the box of each grade', (tester) async {
    for (final (known, texts, color) in [
      (
        liquid,
        [
          'Liquid',
          '25 of 30 days',
          'Last trade: 24 Dec 2026. Easy to sell early.',
          'Volume in 30 days: 8,200 bonds · ₹\u00a082,00,000 · 310 trades',
        ],
        AppColor.success,
      ),
      (
        Liquidity(
          grade: LiquidityGrade.active,
          daysKnown: 30,
          daysTraded: 5,
          lastTraded: christmas,
          bonds: 1,
          valueMinor: 100000,
          trades: 1,
        ),
        [
          'Active',
          '5 of 30 days',
          'Last trade: 24 Dec 2026. You can usually sell it early.',
          'Volume in 30 days: 1 bond · ₹\u00a01,000 · 1 trade',
        ],
        AppColor.success,
      ),
      (
        thin,
        [
          'Thin',
          '3 of 30 days',
          'Last trade: 24 Dec 2026. Hard to sell early.',
        ],
        AppColor.warning,
      ),
      (
        none,
        [
          'No trades',
          '0 of 30 days',
          'No trade on NSE. You may have to keep it until the end.',
        ],
        AppColor.error,
      ),
    ]) {
      await open(tester, [known]);
      for (final text in texts) {
        expect(find.text(text), findsOne, reason: text);
      }
      expect(colorOf(tester, texts[1]), color);
      expect(
        find.textContaining('Volume in 30 days'),
        known.bonds == 0 ? findsNothing : findsOne,
      );
      await tester.pumpWidget(const SizedBox());
    }
  });

  testWidgets('FEAT248 AC12 TC52 not checked, and a reading that stopped', (
    tester,
  ) async {
    await open(tester, [const Liquidity()]);
    expect(unchecked, findsOne);
    expect(find.text('Tap Fetch or Sync to check it.'), findsOne);
    expect(more, findsNothing);
    await tester.pumpWidget(const SizedBox());
    await open(tester, [const Liquidity(daysKnown: 12)]);
    expect(find.text('12 of 30 days read'), findsOne);
    expect(find.text('Tap Fetch or Sync to go on.'), findsOne);
    expect(unchecked, findsNothing);
  });

  testWidgets('FEAT248 AC13 TC53 the box fills itself while NSE is read', (
    tester,
  ) async {
    final list = await open(tester, [
      const Liquidity(daysKnown: 12, reading: true),
      const Liquidity(daysKnown: 13, reading: true),
      liquid,
    ]);
    expect(find.text('Reading NSE: 12 of 30 days'), findsOne);
    expect(
      find.text('You can save the bond now. This box fills itself.'),
      findsOne,
    );
    expect(unchecked, findsNothing);
    expect(list.asked, [found]);
    await tester.pump(const Duration(seconds: 9));
    expect(list.asked, hasLength(1), reason: 'every 10 seconds');
    await tester.pump(const Duration(seconds: 1));
    await tester.pump();
    expect(find.text('Reading NSE: 13 of 30 days'), findsOne);
    await tester.pump(const Duration(seconds: 10));
    await tester.pumpAndSettle();
    expect(find.text('Liquid'), findsOne);
    await tester.pump(const Duration(minutes: 5));
    expect(list.asked, hasLength(3), reason: 'nothing more without a tap');
  });

  testWidgets('FEAT248 XC4 TC54 another ISIN, and Save in the middle', (
    tester,
  ) async {
    final list = await open(tester, [
      const Liquidity(daysKnown: 12, reading: true),
    ]);
    await tester.ensureVisible(clear);
    await tester.tap(clear);
    await tester.pump();
    await fetchIsin(tester, unknown);
    await tester.pump(const Duration(seconds: 1));
    expect(list.asked.last, unknown);
    expect(tester.widget<FilledButton>(save).onPressed, isNotNull);
    await tester.ensureVisible(save);
    await tester.pump();
    await tester.tap(save);
    await tester.pump();
    await tester.pump(const Duration(seconds: 1));
    expect(list.saves, hasLength(1), reason: 'Save does not wait');
    final asked = list.asked.length;
    await tester.pump(const Duration(seconds: 30));
    expect(list.asked, hasLength(asked), reason: 'the box is gone');
  });

  testWidgets('FEAT248 AC14 TC55 the window with all numbers', (tester) async {
    await open(tester, [liquid]);
    await tapOn(tester, more);
    for (final text in [
      'Liquidity: can you sell it early?',
      '25 of the last 30 trading days',
      'about 328 bonds',
      'Latest days with trades',
      '324',
      '₹\u00a0998.50',
      '—',
      'What it means',
      'From NSE, 24 Dec 2026. Trades on BSE are not counted.',
    ]) {
      expect(find.text(text), findsAtLeast(1), reason: text);
    }
    expect(find.text('Your plan'), findsNothing, reason: 'no quantity typed');
    await tapOn(tester, find.text('Close'));
    expect(find.text('What it means'), findsNothing);
  });

  testWidgets('FEAT248 AC15 TC56 Your plan: under, equal and over the day', (
    tester,
  ) async {
    for (final (count, title, row) in [
      ('3', small, '$plan 3 bonds. $traded Average: 4 bonds a day.'),
      ('4', small, '$plan 4 bonds. $traded Average: 4 bonds a day.'),
      ('5', large, '$plan 5 bonds. $traded $only'),
    ]) {
      await open(tester, [thin]);
      await type(tester, quantity, count);
      await tapOn(tester, more);
      expect(find.text('Your plan'), findsOne);
      expect(find.text(title), findsOne);
      expect(find.text(row), findsOne);
      await tester.pumpWidget(const SizedBox());
    }
  });

  testWidgets('FEAT248 XC5 TC57 no trades: until the end of the bond', (
    tester,
  ) async {
    await open(tester, [none]);
    await type(tester, quantity, '10');
    await tapOn(tester, more);
    expect(find.text('None in this time'), findsOne);
    expect(find.textContaining('keep it until 30 Sep 2028'), findsOne);
    expect(find.text('Your plan'), findsNothing);
    expect(find.text('Latest days with trades'), findsNothing);
  });

  testWidgets('FEAT248 AC16 TC58 the card and Details, Sync reads again', (
    tester,
  ) async {
    final saved = details.saved;
    final list = fourBonds()
      ..pages = [
        const LedgerPage(
          rows: [
            WatchedBond(
              id: 'b1',
              isin: found,
              companyKey: 'x',
              tier: BondTier.watching,
              payoutCycle: 'monthly',
              grade: LiquidityGrade.noTrades,
            ),
          ],
          watching: 1,
        ),
      ]
      ..stored = {
        'b1': SavedBond(id: 'b1', site: saved.site, input: saved.input),
      }
      ..days = [const Liquidity(), thin];
    await openLedger(tester, list);
    expect(find.text('Monthly · No trades'), findsOne);
    await tapOn(tester, firstRow);
    expect(unchecked, findsOne);
    await tester.tap(find.byTooltip(RegExp('Sync')));
    await tester.pumpAndSettle();
    expect(find.text('Thin'), findsOne);
  });

  testWidgets('FEAT248 AC17 TC64 Details shows the trades without More', (
    tester,
  ) async {
    SavedBond bond(int? count, {DateTime? end}) => SavedBond(
      id: 'b1',
      site: BondFacts(isin: found, maturityDate: end),
      input: OwnerInput(quantity: count),
    );
    Future<void> show(SavedBond bond, Liquidity days) async {
      await openLedger(
        tester,
        fourBonds()
          ..stored = {'b1': bond}
          ..days = [days],
      );
      await tapOn(tester, firstRow);
      expect(more, findsNothing);
    }

    await show(bond(200), liquid);
    for (final text in [
      'about 328 bonds',
      'Latest days with trades',
      'What it means',
      'From NSE, 24 Dec 2026. Trades on BSE are not counted.',
      small,
    ]) {
      expect(find.text(text), findsOne, reason: text);
    }
    expect(find.text('Your plan'), findsNothing);
    double top(String text) => tester.getTopLeft(find.text(text)).dy;
    expect(top(small), greaterThan(top('Planned Quantity')));
    expect(top(small), lessThan(top('Broker Platform')));
    await tester.pumpWidget(const SizedBox());
    for (final (bond, days, title) in [
      (bond(4), thin, small),
      (bond(5), thin, large),
      (bond(null), thin, null),
      (bond(5), none, null),
      (bond(5, end: DateTime.utc(2014, 3, 31)), thin, null),
    ]) {
      await show(bond, days);
      for (final one in [small, large]) {
        expect(find.text(one), one == title ? findsOne : findsNothing);
      }
      await tester.pumpWidget(const SizedBox());
    }
  });

  testWidgets('FEAT248 AC13 TC62 Details while NSE is read', (tester) async {
    final list = fourBonds()
      ..stored = {'b1': details.saved}
      ..days = [const Liquidity(daysKnown: 12, reading: true)];
    await openLedger(tester, list);
    await tapOn(tester, firstRow);
    expect(find.text('Reading NSE: 12 of 30 days'), findsOne);
    expect(find.text('This box fills itself.'), findsOne);
    expect(
      find.textContaining('You can save'),
      findsNothing,
      reason: 'the bond is saved already',
    );
  });

  testWidgets('FEAT248 XC6 TC59 the engine does not answer', (tester) async {
    final list = FakeWatchlist();
    await openAddForm(
      tester,
      FakeEngine((_) async => ok(answer(found))),
      watchlist: list,
    );
    list.broken = true;
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
    expect(unchecked, findsOne);
    expect(tester.takeException(), isNull);
  });

  testWidgets('FEAT248 XC8 TC61 TalkBack, touch and contrast', (tester) async {
    tester.view.physicalSize = const Size(412 * 3, 3000 * 3);
    addTearDown(tester.view.reset);
    final handle = tester.ensureSemantics();
    await open(tester, [thin]);
    await type(tester, quantity, '400');
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await tapOn(tester, find.bySemanticsLabel('More about liquidity'));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    handle.dispose();
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    for (final (letters, width) in [
      (1.0, 320.0),
      (2.0, 320.0),
      (1.25, 360.0),
    ]) {
      testWidgets('FEAT248 XC7 TC60 $width dp, letters $letters', (
        tester,
      ) async {
        tester.view.physicalSize = Size(width, 4000);
        tester.view.devicePixelRatio = 1;
        tester.platformDispatcher.textScaleFactorTestValue = letters;
        addTearDown(tester.view.reset);
        addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
        await open(tester, [liquid]);
        await type(tester, quantity, '400');
        await tapOn(tester, more);
        expect(tester.takeException(), isNull);
      });
    }
  });
}
