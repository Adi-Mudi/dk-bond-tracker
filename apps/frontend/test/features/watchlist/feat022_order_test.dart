import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_bond_row.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_cards.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_order.dart';
import 'package:app/features/watchlist/presentation/widgets/move_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/saved_groups.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat022_card_line_test.dart' show ended, tall;
import 'feat022_ledger_test.dart'
    show finance, fourBonds, infra, lowered, openLedger, power;
import 'feat034_details_test.dart' show saved;
import 'feat242_own_values_test.dart' show tapOn;
import 'watchlist_fake.dart';

final plan = find.byType(SavedGroups);
final sortButton = find.textContaining('▾');

Finder chip(String text) =>
    find.descendant(of: find.byType(GroupChips), matching: find.text(text));

FakeWatchlist storedBonds() => fourBonds()
  ..stored = {
    'b1': saved,
    'b3': SavedBond(id: 'b3', site: saved.site),
    'b4': SavedBond(id: 'b4', site: saved.site),
  };

/// The colours of the words in the line of facts of the first row.
Map<String, Color?> factColors(WidgetTester tester) {
  final line = tester
      .widgetList<Text>(
        find.descendant(of: firstRow, matching: find.byType(Text)),
      )
      .last;
  return {
    for (final part in (line.textSpan! as TextSpan).children!)
      (part as TextSpan).text!: ?part.style?.color,
  };
}

void main() {
  testWidgets('FEAT022 AC8 TC40 a tap on a row or on the card opens Details', (
    tester,
  ) async {
    tall(tester);
    final bonds = storedBonds();
    await openLedger(tester, bonds);
    expect(find.byIcon(Icons.chevron_right), findsNWidgets(4));
    for (final (what, id) in [
      (find.byType(BondRow).at(0), 'b1'),
      (find.byType(BondRow).at(3), 'b4'),
      (find.text('Example Finance Limited'), 'b3'),
    ]) {
      await tapOn(tester, what);
      expect(plan, findsOne, reason: id);
      expect(bonds.shown.last, id);
      await tester.binding.handlePopRoute();
      await tester.pumpAndSettle();
      expect(plan, findsNothing);
    }
  });

  testWidgets('FEAT022 AC8 TC41 copy and share do not open Details', (
    tester,
  ) async {
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      SystemChannels.platform,
      (_) async => null,
    );
    addTearDown(
      () => tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
        SystemChannels.platform,
        null,
      ),
    );
    tall(tester);
    await openLedger(tester, storedBonds());
    await tester.tap(find.byTooltip('Copy ISIN INE000Y05678'));
    await tester.pump(const Duration(seconds: 4));
    await tester.pumpAndSettle();
    expect(plan, findsNothing);
    await tapOn(tester, find.byTooltip('Share the bond INE000Y05678'));
    expect(find.byType(BottomSheet), findsOne);
    expect(plan, findsNothing);
  });

  testWidgets('FEAT022 AC8 TC42 Move to Portfolio only at the end of Details', (
    tester,
  ) async {
    tall(tester);
    await openLedger(tester, storedBonds());
    final move = find.text('Move to Portfolio');
    expect(move, findsNothing);
    await tapOn(tester, firstRow);
    expect(move, findsOne);
    expect(
      tester.getTopLeft(move).dy,
      greaterThan(tester.getBottomLeft(find.text('Coupon can change')).dy),
    );
    await tapOn(tester, move);
    expect(find.byType(MoveBond), findsOne, reason: 'it opens the form');
  });

  testWidgets('FEAT022 AC8 TC43 the colours of the words on a row', (
    tester,
  ) async {
    tall(tester);
    for (final (grade, name, color) in [
      (LiquidityGrade.liquid, 'Liquid', AppColor.success),
      (LiquidityGrade.active, 'Active', AppColor.success),
      (LiquidityGrade.thin, 'Thin', AppColor.warning),
      (LiquidityGrade.noTrades, 'No trades', AppColor.error),
    ]) {
      final bond = WatchedBond(
        id: 'b1',
        isin: 'INE000Y05678',
        companyKey: 'infra',
        tier: BondTier.watching,
        payoutCycle: 'monthly',
        noEndDate: true,
        secured: false,
        grade: grade,
      );
      await openLedger(
        tester,
        FakeWatchlist()
          ..pages = [
            LedgerPage(rows: [bond], watching: 1),
          ],
      );
      expect(factColors(tester), {
        'Monthly': AppColor.cycle,
        'No end date': AppColor.error,
        'Unsecured': AppColor.error,
        name: color,
      });
      await tester.pumpWidget(const SizedBox());
    }
  });

  testWidgets('FEAT022 AC9 TC44 a chip for each group, one tap filters', (
    tester,
  ) async {
    tall(tester);
    final bonds = fourBonds();
    await openLedger(tester, bonds);
    expect(bonds.lists.first, (group: null, sort: null));
    expect(
      [
        for (final text in tester.widgetList<Text>(
          find.descendant(
            of: find.byType(GroupChips),
            matching: find.byType(Text),
          ),
        ))
          text.data,
      ],
      ['All 4', 'Danger 1', 'Maturing 1', 'Watching 2'],
    );
    await tapOn(tester, chip('Watching 2'));
    expect(bonds.lists.last.group, BondTier.watching);
    expect(find.byType(CompanyCard), findsOne);
    expect(chip('All 4'), findsOne, reason: 'the numbers stay');
    expect(find.text('Danger: CARE lowered it'), findsOne);
    await tapOn(tester, chip('All 4'));
    expect(find.byType(CompanyCard), findsNWidgets(3));
  });

  testWidgets('FEAT022 AC9 TC45 the last bond of the group goes away', (
    tester,
  ) async {
    tall(tester);
    final bonds = fourBonds();
    await openLedger(tester, bonds);
    await tapOn(tester, chip('Danger 1'));
    expect(find.byType(CompanyCard), findsOne);
    bonds.pages = [
      LedgerPage(
        rows: [power],
        watching: 1,
        groups: const {BondTier.danger: 0, BondTier.maturing: 1},
      ),
    ];
    await tester.tap(find.byTooltip(RegExp('Sync')));
    await tester.pumpAndSettle();
    expect(find.text('Example Power Limited'), findsOne);
    expect(chip('All 1'), findsOne);
    expect(chip('Danger 0'), findsNothing);
    expect(bonds.lists.last.group, isNull);
  });

  testWidgets('FEAT022 AC9 TC46 without a bond no chip and no sort', (
    tester,
  ) async {
    await openLedger(tester, FakeWatchlist());
    expect(find.byType(GroupChips), findsNothing);
    expect(find.byType(SortMenu), findsNothing);
  });

  testWidgets('FEAT045 AC2 TC31 the list opens under the button and sorts', (
    tester,
  ) async {
    tall(tester);
    final bonds = fourBonds();
    await openLedger(tester, bonds);
    expect(find.text('Sorted by'), findsOne);
    expect(find.text('Months left ▾'), findsOne);
    final under = tester.getBottomLeft(sortButton).dy;
    await tapOn(tester, sortButton);
    expect(find.text('Months left ▴'), findsOne);
    expect(find.byType(BottomSheet), findsNothing);
    var last = under;
    for (final help in [
      'Fewest first, then higher yield',
      'Highest first, then fewer months',
      'A to Z',
    ]) {
      final top = tester.getTopLeft(find.text(help)).dy;
      expect(top, greaterThan(last), reason: help);
      last = top;
    }
    await tapOn(tester, find.text('Company name'));
    expect(find.text('Company name ▾'), findsOne);
    expect(bonds.lists.last.sort, LedgerSort.company);
    expect(bonds.sorts, [LedgerSort.company]);
  });

  testWidgets('FEAT045 AC2 TC35 Back closes the open list, no more', (
    tester,
  ) async {
    tall(tester);
    final bonds = fourBonds();
    await openLedger(tester, bonds);
    await tapOn(tester, sortButton);
    expect(find.text('A to Z'), findsOne);
    await tester.binding.handlePopRoute();
    await tester.pumpAndSettle();
    expect(find.text('A to Z'), findsNothing);
    expect(find.text('Months left ▾').hitTestable(), findsOne);
    expect(find.byType(CompanyCard).hitTestable(), findsWidgets);
    expect(bonds.sorts, isEmpty);
  });

  testWidgets('FEAT045 AC3 TC32 a new start shows the order of the engine', (
    tester,
  ) async {
    await openLedger(
      tester,
      FakeWatchlist()
        ..pages = [
          LedgerPage(
            rows: [infra],
            watching: 1,
            sort: LedgerSort.expectedYield,
          ),
        ],
    );
    expect(find.text('Expected Yield ▾'), findsOne);
  });

  testWidgets('FEAT045 AC2 TC34 order and group together', (tester) async {
    tall(tester);
    final bonds = fourBonds();
    await openLedger(tester, bonds);
    await tapOn(tester, chip('Watching 2'));
    await tapOn(tester, sortButton);
    await tapOn(tester, find.text('Expected Yield').last);
    expect(bonds.lists.last, (
      group: BondTier.watching,
      sort: LedgerSort.expectedYield,
    ));
    await tapOn(tester, chip('Danger 1'));
    expect(bonds.lists.last, (
      group: BondTier.danger,
      sort: LedgerSort.expectedYield,
    ));
  });

  testWidgets('FEAT022 XC1 TC47 TalkBack words of chips, sort and row', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    tall(tester);
    await openLedger(tester, storedBonds());
    for (final name in [
      'All, 4 bonds',
      'Danger, 1 bond',
      'Watching, 2 bonds',
      'Sorted by Months left',
      'Details of INE000X01234, Grip',
    ]) {
      expect(
        tester.getSemantics(find.bySemanticsLabel(name)),
        isSemantics(isButton: true, hasTapAction: true),
        reason: name,
      );
    }
    expect(find.byTooltip('Copy ISIN INE000Y05678'), findsOne);
    expect(find.byTooltip('Share the bond INE000Y05678'), findsOne);
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await tapOn(tester, sortButton);
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    handle.dispose();
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets('FEAT022 XC2 TC48 chips, sort and rows at 320 dp and 200 '
        'percent', (tester) async {
      tall(tester, width: 320);
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      final all = [
        infra,
        power,
        finance('b3', 'Zerodha-Kite', 9.65),
        ended,
        const WatchedBond(
          id: 'p1',
          isin: 'INE000U01230',
          companyKey: 'perpetual',
          company: 'Example Perpetual Limited',
          tier: BondTier.watching,
          expectedYield: 10.25,
          broker: 'A broker with a long name',
          payoutCycle: 'halfYearly',
          noEndDate: true,
          secured: false,
          grade: LiquidityGrade.noTrades,
          plan: PayoutPlan(noEndDate: true),
        ),
      ];
      await openLedger(
        tester,
        FakeWatchlist()
          ..open = [lowered]
          ..pages = [
            LedgerPage(
              rows: all,
              watching: 5,
              lowered: 1,
              groups: {for (final tier in BondTier.values) tier: 1},
            ),
          ],
      );
      expect(tester.takeException(), isNull);
      for (final one in find.byType(GroupChips).evaluate()) {
        expect(one.size!.width, lessThanOrEqualTo(320 - 32));
      }
      await tapOn(tester, sortButton);
      expect(tester.takeException(), isNull);
      for (final help in ['Fewest first, then higher yield', 'A to Z']) {
        final rect = tester.getRect(find.text(help));
        expect(rect.left, greaterThanOrEqualTo(0));
        expect(rect.right, lessThanOrEqualTo(320));
      }
    });
  });
}
