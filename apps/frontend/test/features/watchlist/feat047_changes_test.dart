// FE-D-51: Sync shows what changed.
import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/presentation/widgets/details_parts.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_bond_row.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_cards.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_order.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat022_card_line_test.dart' show tall;
import 'feat022_ledger_test.dart' show infra, openLedger, power;
import 'feat242_own_values_test.dart' show tapOn;
import 'watchlist_fake.dart';

final news = find.text('New');
final notes = find.byType(ChangedNote);
final now = BondFacts(
  isin: 'INE000Y05678',
  company: 'Example Infra Limited',
  rating: 'AA+',
  agency: const Agency('care'),
  couponPercent: 9.1,
  faceValueMinor: 100000,
  payoutCycle: 'annual',
  issuerType: 'ncd',
  listingStatus: 'listed',
  maturityDate: DateTime.utc(2030, 3, 31),
  creditDay: 20,
  secured: true,
  assetCover: const AssetCover(percent: 110),
);
final before = BondFacts(
  isin: now.isin,
  company: 'Example Infra Finance Limited',
  rating: 'AA',
  couponPercent: 9,
  faceValueMinor: 10000000,
  payoutCycle: 'monthly',
  issuerType: 'corporate_bond',
  listingStatus: 'unlisted',
  maturityDate: DateTime.utc(2029, 3, 31),
  creditDay: 19,
  assetCover: const AssetCover(percent: 105),
);

SavedBond changedBond({
  BondFacts? old,
  OwnValues own = OwnValues.none,
  bool hasNews = true,
}) => SavedBond(
  id: 'b1',
  site: now,
  own: own,
  before: old ?? before,
  hasNews: hasNews,
);

WatchedBond fresh(WatchedBond bond) => WatchedBond(
  id: bond.id,
  isin: bond.isin,
  companyKey: bond.companyKey,
  company: bond.company,
  tier: bond.tier,
  daysLeft: bond.daysLeft,
  payoutCycle: bond.payoutCycle,
  maturityDate: bond.maturityDate,
  secured: bond.secured,
  hasNews: true,
);

/// The engine takes "New" away when it hears that the Details were opened.
class SyncedWatchlist extends FakeWatchlist {
  SyncedWatchlist({this.fails = false}) {
    pages = [
      LedgerPage(rows: [fresh(infra), power], watching: 2, fresh: 1),
    ];
    stored = {'b1': changedBond(), 'b2': SavedBond(id: 'b2', site: now)};
  }

  final bool fails;

  @override
  Future<void> changesSeen(String id) async {
    if (fails) throw const WatchlistFault();
    await super.changesSeen(id);
    pages = [
      LedgerPage(rows: [infra, power], watching: 2),
    ];
  }
}

String told(WidgetTester tester, Finder note) => tester
    .widget<Text>(find.descendant(of: note, matching: find.byType(Text)))
    .textSpan!
    .toPlainText();

void main() {
  setUpAll(loadFonts);

  Future<void> details(WidgetTester tester, SavedBond bond) async {
    tall(tester);
    await tester.pumpWidget(const SizedBox());
    await openLedger(tester, SyncedWatchlist()..stored = {'b1': bond});
    await tapOn(tester, firstRow);
  }

  testWidgets('FEAT047 AC6 TC39 the blue line and New on the card', (
    tester,
  ) async {
    tall(tester);
    await openLedger(tester, SyncedWatchlist());
    final line = find.text('1 bond has new details');
    expect(tester.widget<Text>(line).style!.color, AppColor.isin);
    expect(
      tester.getTopLeft(line).dy,
      lessThan(tester.getTopLeft(find.byType(GroupChips)).dy),
    );
    expect(news, findsOne);
    final card = find.widgetWithText(CompanyCard, 'Example Infra Limited');
    expect(find.descendant(of: card, matching: news), findsOne);

    await tester.pumpWidget(const SizedBox());
    await openLedger(
      tester,
      FakeWatchlist()
        ..pages = [
          LedgerPage(rows: [fresh(infra), fresh(power)], watching: 2, fresh: 2),
        ],
    );
    expect(find.text('2 bonds have new details'), findsOne);
    expect(news, findsNWidgets(2));

    await tester.pumpWidget(const SizedBox());
    await openLedger(
      tester,
      FakeWatchlist()
        ..pages = [
          LedgerPage(rows: [infra, power], watching: 2),
        ],
    );
    expect(find.textContaining('new detail'), findsNothing);
    expect(news, findsNothing);
  });

  testWidgets('FEAT047 AC7 TC40 New goes away when Details are opened', (
    tester,
  ) async {
    tall(tester);
    final list = SyncedWatchlist();
    await openLedger(tester, list);
    await tapOn(tester, firstRow);
    expect(list.seen, ['b1']);
    expect(notes, findsWidgets, reason: 'the old values stay on the page');
    await tapOn(tester, find.byTooltip('Back'));
    expect(news, findsNothing);
    expect(find.textContaining('new detail'), findsNothing);
    await tapOn(tester, find.byType(BondRow).last);
    expect(list.seen, ['b1'], reason: 'a bond without news tells nothing');
  });

  testWidgets('FEAT047 AC7 TC41 it stays new when the engine did not hear it', (
    tester,
  ) async {
    tall(tester);
    await openLedger(tester, SyncedWatchlist(fails: true));
    await tapOn(tester, firstRow);
    expect(notes, findsWidgets);
    await tapOn(tester, find.byTooltip('Back'));
    expect(news, findsOne);
  });

  testWidgets('FEAT047 AC6 TC42 before and now under each changed box', (
    tester,
  ) async {
    await details(tester, changedBond());
    expect(
      [
        for (var at = 0; at < notes.evaluate().length; at++)
          told(tester, notes.at(at)),
      ],
      unorderedEquals([
        'Example Infra Finance Limited → Example Infra Limited',
        'AA → AA+',
        '9.00% → 9.10%',
        '₹\u00A01,00,000 → ₹\u00A01,000',
        'Monthly → Annual',
        'Corporate bond → NCD',
        'Unlisted → Listed',
        '31 Mar 2029 → 31 Mar 2030',
        '19 → 20',
        'Cover 105% → 110%',
      ]),
    );
    final note = tester.widget<Text>(
      find.descendant(of: notes.first, matching: find.byType(Text)),
    );
    expect(note.style!.color, AppColor.isin);
    final last = (note.textSpan! as TextSpan).children!.single as TextSpan;
    expect(last.style!.fontWeight, FontWeight.w600);
  });

  testWidgets('FEAT047 AC6 TC47 each line stands under its own box', (
    tester,
  ) async {
    await details(tester, changedBond());
    for (final (line, label) in [
      ('9.00% → 9.10%', 'Coupon (%)'),
      ('Monthly → Annual', 'Payout Cycle'),
      ('Unlisted → Listed', 'Listing Status'),
      ('31 Mar 2029 → 31 Mar 2030', 'Maturity Date'),
      ('19 → 20', 'Interest Credit Day'),
    ]) {
      final (under, box) = (
        tester.getTopLeft(
          find.ancestor(
            of: find.textContaining(line, findRichText: true),
            matching: find.byType(ChangedNote),
          ),
        ),
        tester.getTopLeft(find.text(label)),
      );
      expect(under.dx, box.dx, reason: line);
      expect(under.dy, inInclusiveRange(box.dy + 40, box.dy + 90));
    }
  });

  testWidgets('FEAT047 AC6 TC50 before and now stand on the light blue', (
    tester,
  ) async {
    await details(tester, changedBond());
    for (final note in tester.widgetList<Container>(
      find.descendant(
        of: find.byType(ChangedNote),
        matching: find.byType(Container),
      ),
    )) {
      expect((note.decoration! as BoxDecoration).color, AppColor.isinSoft);
    }
  });

  testWidgets('FEAT047 AC8 TC43 only a changed fact has a line', (
    tester,
  ) async {
    final isin = now.isin;
    for (final (old, lines) in [
      (BondFacts(isin: isin), <String>[]),
      (BondFacts(isin: isin, couponPercent: 9.1), <String>[]),
      (BondFacts(isin: isin, noEndDate: true), ['No end date → 31 Mar 2030']),
      (BondFacts(isin: isin, secured: false), ['Unsecured → Secured']),
      (
        BondFacts(isin: isin, assetCover: const AssetCover(percent: 110.001)),
        <String>[],
      ),
    ]) {
      await details(tester, changedBond(old: old));
      expect([
        for (var at = 0; at < notes.evaluate().length; at++)
          told(tester, notes.at(at)),
      ], lines);
    }
  });

  testWidgets('FEAT047 AC8 TC44 the typed value stays, orange tells both', (
    tester,
  ) async {
    await details(
      tester,
      changedBond(
        old: BondFacts(isin: now.isin, couponPercent: 9),
        own: OwnValues.none.put(Fact.coupon, 9.6),
      ),
    );
    final line = find.text('You typed this. Website: 9.00% → 9.10%');
    expect(tester.widget<Text>(line).style!.color, AppColor.warning);
    expect(find.text('9.60'), findsOne);
    expect(notes, findsNothing);
  });

  testWidgets('FEAT047 XC5 TC45 small phone, letters at 200 percent', (
    tester,
  ) async {
    tall(tester, width: 360);
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    await openLedger(tester, SyncedWatchlist());
    expect(news, findsOne);
    await tapOn(tester, firstRow);
    expect(notes, findsWidgets);
    final rating = find.textContaining('AA → AA+', findRichText: true);
    expect(
      tester.getTopLeft(rating).dy,
      lessThan(tester.getTopLeft(find.text('Rating Agency')).dy),
    );
    expect(tester.takeException(), isNull);
  });
}
