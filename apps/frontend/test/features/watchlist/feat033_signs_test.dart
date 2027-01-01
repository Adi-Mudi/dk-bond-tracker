// The cards and the Details of the Watchlist, as the Portfolio page shows them:
// the payout cycle in orange, one copy sign for name and ISIN, a grey card
// with its last day for a bond that is over (FEAT-033 AC-8).
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/theme/page_look.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_cards.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/features/watchlist/presentation/widgets/saved_groups.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../core/widgets/feat033_copy_tag_test.dart' show watchCopies;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat009_risk_test.dart' show colorOf;
import 'feat022_card_line_test.dart' show tall;
import 'feat022_ledger_test.dart' show finance, infra, openLedger, power;
import 'feat022_order_test.dart' show factColors;
import 'feat034_details_test.dart' show saved;
import 'feat240_cases_test.dart' show contrast;
import 'feat242_own_values_test.dart' show tapOn;
import 'watchlist_fake.dart';

final _november = DateTime.utc(2026, 11, 30);

/// Ended on 30 Nov 2026.
final over = WatchedBond(
  id: 'over',
  isin: 'INE000W07013',
  companyKey: 'old',
  company: 'Example Old Limited',
  tier: BondTier.matured,
  daysLeft: -30,
  payoutCycle: 'annual',
  maturityDate: _november,
  secured: true,
);

/// Ends today, so it still runs.
final lastDay = WatchedBond(
  id: 'today',
  isin: 'INE000V01238',
  companyKey: 'last',
  company: 'Example Last Limited',
  tier: BondTier.maturing,
  daysLeft: 0,
  payoutCycle: 'annual',
  maturityDate: DateTime.utc(2026, 12, 30),
  secured: true,
);

SavedBond stored(
  WatchedBond row, {
  String rating = 'AA',
  OwnValues own = OwnValues.none,
}) => SavedBond(
  id: row.id,
  own: own,
  site: BondFacts(
    isin: row.isin,
    company: row.company,
    rating: rating,
    agency: const Agency('crisil'),
    unrated: false,
    couponPercent: 9.5,
    faceValueMinor: 100000,
    payoutCycle: row.payoutCycle,
    maturityDate: row.maturityDate,
    secured: true,
  ),
);

FakeWatchlist listOf(List<WatchedBond> rows) => FakeWatchlist()
  ..pages = [LedgerPage(rows: rows, watching: rows.length)]
  ..stored = {
    for (final one in rows) one.id: one.id == 'b1' ? saved : stored(one),
  };

Finder cardOf(String company) =>
    find.ancestor(of: find.text(company), matching: find.byType(CompanyCard));

/// What fills the card.
Color? fillOf(WidgetTester tester, String company) => tester
    .widgetList<Container>(
      find.descendant(of: cardOf(company), matching: find.byType(Container)),
    )
    .map((one) => one.decoration)
    .whereType<BoxDecoration>()
    .first
    .color;

Finder inDetails(String text) => find
    .descendant(of: find.byType(SavedGroups), matching: find.text(text))
    .first;

void main() {
  setUpAll(loadFonts);

  testWidgets('FEAT033 AC8 TC71 the payout cycle is orange on row and box', (
    tester,
  ) async {
    tall(tester);
    await openLedger(tester, listOf([finance('b4', 'Grip', 9.75)]));
    expect(factColors(tester), {
      'Monthly': AppColor.cycle,
      '31 Mar 2029': AppColor.slate,
      'Secured': AppColor.slate,
    });
    await tapOn(tester, firstRow);
    expect(
      tester.widget<Text>(inDetails('Monthly')).style?.color,
      AppColor.cycle,
    );
    expect(contrast(AppColor.cycle, AppColor.canvas), greaterThan(4.5));
  });

  testWidgets('FEAT033 AC8 TC72 one sign copies name and ISIN', (tester) async {
    final copies = watchCopies(tester);
    tall(tester);
    await openLedger(tester, listOf([finance('b4', 'Grip', 9.75)]));
    final sign = find.byTooltip('Copy company name and ISIN');
    await tester.tap(sign);
    await tester.pump();
    expect(copies, ['Example Finance Limited INE000X01234']);
    expect(find.text('Company name and ISIN copied'), findsOne);
    await tester.pump(const Duration(seconds: 4));
    await tester.pumpAndSettle();
    expect(find.byType(SavedGroups), findsNothing);
    await tapOn(tester, firstRow);
    expect(find.byType(SavedGroups), findsOne);
    await tester.tap(sign);
    await tester.pump(const Duration(seconds: 4));
    await tester.pumpAndSettle();
    expect(copies, hasLength(2));
    expect(copies.toSet(), hasLength(1));
  });

  testWidgets('FEAT033 AC8 TC71 an own cycle keeps its mark and its line', (
    tester,
  ) async {
    tall(tester);
    final row = finance('b4', 'Grip', 9.75);
    final list = listOf([row]);
    list.stored = {
      'b4': stored(row, own: OwnValues.none.put(Fact.payoutCycle, 'annual')),
    };
    await openLedger(tester, list);
    await tapOn(tester, firstRow);
    final box = find
        .ancestor(of: inDetails('Annual'), matching: find.byType(FactBox))
        .first;
    Color lineOf(Finder box) {
      final drawn = find
          .descendant(of: box, matching: find.byType(DecoratedBox))
          .first;
      final look = tester.widget<DecoratedBox>(drawn).decoration;
      return ((look as BoxDecoration).border! as Border).top.color;
    }

    final plain = find
        .ancestor(of: inDetails('CRISIL'), matching: find.byType(FactBox))
        .first;
    expect(tester.widget<FactBox>(box).mark, BoxMark.notice);
    expect(lineOf(box), BoxMark.notice.color);
    expect(lineOf(plain), isNot(BoxMark.notice.color));
    expect(find.text('You typed this. Website: Monthly'), findsOne);
    // No new sign: the mark of a change has none.
    expect(
      find.descendant(of: box, matching: find.byType(RiskIcon)),
      findsNothing,
    );
  });

  testWidgets('FEAT033 AC8 TC72 beside New the name keeps its one line', (
    tester,
  ) async {
    tall(tester, width: 360);
    final copied = watchCopies(tester);
    const fresh = WatchedBond(
      id: 'b1',
      isin: 'INE000Y05678',
      companyKey: 'infra',
      company: 'Example Infra Limited',
      tier: BondTier.danger,
      payoutCycle: 'atMaturity',
      hasNews: true,
    );
    await openLedger(tester, listOf([fresh]));
    final name = tester.getRect(find.text('Example Infra Limited'));
    expect(name.height, lessThan(30));
    // As far above the ISIN as before the sign came.
    final isin = tester.getRect(find.text('INE000Y05678'));
    expect(isin.top - name.bottom, 17.5);
    final sign = find.ancestor(
      of: find.byIcon(Icons.copy_outlined).first,
      matching: find.byType(IconButton),
    );
    final touch = tester.getRect(sign);
    expect(touch.size, const Size(48, 48));
    // The drawn sign touches neither the box of the name nor the tag.
    final drawn = tester.getRect(
      find.descendant(of: sign, matching: find.byType(Icon)),
    );
    final tag = tester.getRect(
      find.ancestor(of: find.text('New'), matching: find.byType(TierTag)),
    );
    expect(drawn.left, greaterThan(name.right + AppSpace.s));
    expect(drawn.right, lessThan(tag.left));
    for (final at in [
      touch.centerLeft + const Offset(1, 0),
      touch.centerRight - const Offset(1, 0),
    ]) {
      copied.clear();
      await tester.tapAt(at);
      await tester.pump();
      expect(copied, ['Example Infra Limited INE000Y05678']);
    }
  });

  testWidgets('FEAT033 AC8 TC73 a lowered rating and its agency are red', (
    tester,
  ) async {
    tall(tester);
    await openLedger(tester, listOf([infra]));
    await tapOn(tester, firstRow);
    expect(colorOf(tester, 'AA-'), AppColor.error);
    expect(colorOf(tester, 'CARE'), AppColor.error);
  });

  testWidgets('FEAT033 AC8 TC74 a rating that was never lowered is not red', (
    tester,
  ) async {
    tall(tester);
    await openLedger(tester, listOf([finance('b4', 'Grip', 9.75)]));
    await tapOn(tester, firstRow);
    expect(
      tester.widget<Text>(inDetails('AA')).style?.color,
      isNot(AppColor.error),
    );
    expect(
      tester.widget<Text>(inDetails('CRISIL')).style?.color,
      isNot(AppColor.error),
    );
  });

  testWidgets('FEAT033 AC8 TC75 an ended bond is grey and tells its day', (
    tester,
  ) async {
    tall(tester);
    final list = listOf([lastDay, power, over]);
    await openLedger(tester, list, now: () => DateTime.utc(2026, 12, 30, 6));
    expect(find.text('Ended 30 Nov 2026'), findsOne);
    expect(find.textContaining('Already ended'), findsNothing);
    expect(fillOf(tester, 'Example Old Limited'), endedCard);
    expect(fillOf(tester, 'Example Last Limited'), isNot(endedCard));
    expect(fillOf(tester, 'Example Power Limited'), isNot(endedCard));
    await tapOn(tester, find.text('Example Old Limited'));
    expect(
      find.text(
        'This bond already ended on 30 Nov 2026. You cannot buy it any more.',
      ),
      findsOne,
    );
    expect(
      tester
          .widget<FilledButton>(
            find.widgetWithText(FilledButton, 'Move to Portfolio'),
          )
          .onPressed,
      isNotNull,
    );
  });

  for (final width in [360.0, 412.0]) {
    testWidgets('FEAT033 AC8 TC79 the signs fit at 200 percent, $width dp', (
      tester,
    ) async {
      tall(tester, width: width);
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.platformDispatcher.clearAllTestValues);
      await openLedger(tester, listOf([infra, over]));
      expect(tester.takeException(), isNull);
      await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
      await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
      await expectLater(tester, meetsGuideline(textContrastGuideline));
      await tapOn(tester, find.text('Example Old Limited'));
      expect(tester.takeException(), isNull);
      await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    });
  }
}
