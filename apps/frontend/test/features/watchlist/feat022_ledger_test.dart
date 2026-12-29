import 'dart:async';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_cards.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_empty.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, found, ok, openAddForm;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat009_risk_test.dart' show colorOf;
import 'feat242_own_values_test.dart' show tapOn;
import 'watchlist_fake.dart';

const infra = WatchedBond(
  id: 'b1',
  isin: 'INE000Y05678',
  companyKey: 'infra',
  company: 'Example Infra Limited',
  tier: BondTier.danger,
  ratingLowered: true,
  expectedYield: 9.4,
  broker: 'GoldenPi',
  payoutCycle: 'atMaturity',
  secured: false,
);
final power = WatchedBond(
  id: 'b2',
  isin: 'INE000Z04321',
  companyKey: 'power',
  company: 'Example Power Limited',
  tier: BondTier.maturing,
  daysLeft: 62,
  payoutCycle: 'annual',
  maturityDate: DateTime.utc(2027, 2, 27),
  secured: true,
);

WatchedBond finance(String id, String broker, double rate) => WatchedBond(
  id: id,
  isin: 'INE000X01234',
  companyKey: 'finance',
  company: 'Example Finance Limited',
  tier: BondTier.watching,
  expectedYield: rate,
  broker: broker,
  payoutCycle: 'monthly',
  maturityDate: DateTime.utc(2029, 3, 31),
  secured: true,
);

final lowered = RatingAlert(
  id: 'a1',
  bondId: 'b1',
  company: 'Example Infra Limited',
  signal: RatingSignal(
    agency: const Agency('care'),
    kind: SignalKind.lowered,
    from: 'AA',
    to: 'AA-',
    on: DateTime.utc(2026, 10, 9),
  ),
);

FakeWatchlist fourBonds() => FakeWatchlist()
  ..pages = [
    LedgerPage(
      rows: [
        infra,
        power,
        finance('b3', 'Zerodha-Kite', 9.65),
        finance('b4', 'Grip', 9.75),
      ],
      watching: 4,
      lowered: 1,
      groups: const {
        BondTier.danger: 1,
        BondTier.maturing: 1,
        BondTier.watching: 2,
      },
    ),
  ]
  ..open = [lowered];

/// The first page of Watchlist, without a tap on +.
Future<void> openLedger(
  WidgetTester tester,
  FakeWatchlist list, {
  DateTime Function()? now,
}) async {
  await openAddForm(
    tester,
    FakeEngine((_) async => ok(answer(found))),
    watchlist: list,
    now: now,
  );
  await tapOn(tester, find.text('Watchlist').last);
}

List<WatchedBond> many(int count) => [
  for (var at = 0; at < count; at++)
    WatchedBond(
      id: 'm$at',
      isin: 'INE${'$at'.padLeft(9, '0')}',
      companyKey: 'c$at',
      company: 'Company $at',
      tier: BondTier.watching,
    ),
];

Finder get list => find.descendant(
  of: find.byType(ListView),
  matching: find.byType(Scrollable),
);

/// The list guesses its length until the last card is built.
Future<void> toEnd(WidgetTester tester) async {
  final place = tester.state<ScrollableState>(list).position;
  while (place.pixels != place.maxScrollExtent) {
    place.jumpTo(place.maxScrollExtent);
    await tester.pumpAndSettle();
  }
}

void main() {
  void tall(WidgetTester tester) {
    tester.view.physicalSize = const Size(412 * 3, 2400 * 3);
    addTearDown(tester.view.reset);
  }

  testWidgets(
    'FEAT022 AC6 TC31 FEAT023 AC1 TC1 FEAT024 AC1 TC1 the cards of the board',
    (tester) async {
      tall(tester);
      await openLedger(tester, fourBonds());
      for (final text in [
        'WATCHING',
        '4',
        'bonds',
        'ALERTS',
        'rating lowered',
        'Danger: CARE lowered it',
        'Critical',
        'AA to AA- in Oct 2026',
        'Danger',
        'Maturing',
        'Watching',
        'Rating lowered',
        'Ends in 62 days',
        '2 brokers',
        '9.40%',
        'GoldenPi',
        'At maturity · Unsecured',
        'No broker',
        'Annual · 27 Feb 2027 · Secured',
        'Browse NSDL Depository List',
      ]) {
        expect(find.text(text), findsOne, reason: text);
      }
      expect(find.byType(CompanyCard), findsNWidgets(3));
      expect(find.text('Example Finance Limited'), findsOne);
      expect(find.text('INE000X01234'), findsOne, reason: 'one for each ISIN');
      expect(find.text('Move to Portfolio'), findsNothing);
      expect(find.text('Details'), findsNothing);
      expect(colorOf(tester, 'rating lowered'), AppColor.error);
      expect(colorOf(tester, 'Maturing'), AppColor.warning);
      expect(colorOf(tester, 'Watching'), AppColor.success);
    },
  );

  testWidgets('FEAT045 AC1 TC1 the order of the engine stays', (tester) async {
    tall(tester);
    await openLedger(tester, fourBonds());
    double top(String name) => tester.getTopLeft(find.text(name).last).dy;
    expect(
      top('Example Infra Limited'),
      lessThan(top('Example Power Limited')),
    );
    expect(
      top('Example Power Limited'),
      lessThan(top('Example Finance Limited')),
    );
  });

  testWidgets('FEAT038 AC1 TC1 FEAT039 AC1 TC1 an empty list', (tester) async {
    await openLedger(tester, FakeWatchlist());
    expect(find.text('nothing yet'), findsOne);
    expect(find.text('all clear'), findsOne);
    expect(find.text('Browse NSDL Depository List'), findsNothing);
    await tapOn(tester, find.text('+ Add first bond'));
    expect(find.text('Quick ISIN Lookup'), findsOne);
  });

  testWidgets('FEAT041 AC1 TC1 grey cards while it loads', (tester) async {
    final gate = Completer<void>();
    final bonds = fourBonds()..hold = () => gate.future;
    await openLedger(tester, bonds);
    expect(find.byType(LoadingCards), findsOne);
    expect(find.text('WATCHING'), findsNothing);
    gate.complete();
    await tester.pumpAndSettle();
    expect(find.byType(LoadingCards), findsNothing);
    expect(find.text('WATCHING'), findsOne);
  });

  testWidgets('FEAT042 AC2 TC2 the list could not be read', (tester) async {
    final bonds = fourBonds()..broken = true;
    await openLedger(tester, bonds);
    expect(find.text('Could not load your watchlist'), findsOne);
    expect(find.text('Dismiss'), findsNothing);
    bonds.broken = false;
    await tapOn(tester, find.text('Try again'));
    expect(find.text('Could not load your watchlist'), findsNothing);
    expect(find.text('WATCHING'), findsOne);
  });

  testWidgets('FEAT006 AC4 TC31 FEAT007 AC1 TC31 See details and Dismiss', (
    tester,
  ) async {
    final bonds = fourBonds();
    await openLedger(tester, bonds);
    expect(find.byTooltip('Alerts, 1 new'), findsOne);
    await tapOn(tester, find.text('Dismiss'));
    expect(find.text('Danger: CARE lowered it'), findsNothing);
    expect(bonds.dismissed, isEmpty);
    await tester.pump(const Duration(seconds: 5));
    expect(bonds.dismissed, ['a1']);
    expect(find.byTooltip('Alerts'), findsOne);
    await tester.drag(find.byType(ListView), const Offset(0, 2000));
    await tester.pumpAndSettle();
    expect(
      find.text('rating lowered'),
      findsOne,
      reason: 'the bond stays in danger',
    );
  });

  testWidgets('FEAT043 AC1 TC1 FEAT044 AC1 TC1 0, 1, 100 and 101 cards', (
    tester,
  ) async {
    for (final (count, more) in [(0, false), (1, false), (100, false)]) {
      final rows = many(count);
      await openLedger(
        tester,
        FakeWatchlist()..pages = [LedgerPage(rows: rows, watching: count)],
      );
      if (count > 0) await toEnd(tester);
      expect(find.text('Load More'), more ? findsOne : findsNothing);
      expect(find.text('↑ TOP'), count == 100 ? findsOne : findsNothing);
      await tester.pumpWidget(const SizedBox());
    }
    final all = many(101);
    await openLedger(
      tester,
      FakeWatchlist()
        ..pages = [
          LedgerPage(rows: all.sublist(0, 100), watching: 101, next: '1'),
          LedgerPage(rows: all.sublist(100), watching: 101),
        ],
    );
    await toEnd(tester);
    await tapOn(tester, find.text('Load More'));
    await tester.scrollUntilVisible(
      find.text('Company 100'),
      300,
      scrollable: list,
    );
    expect(find.text('Load More'), findsNothing);
    await tester.scrollUntilVisible(find.text('↑ TOP'), 300, scrollable: list);
    await tapOn(tester, find.text('↑ TOP'));
    expect(find.text('Company 0'), findsOne);
  });

  testWidgets('FEAT047 AC1 TC31 Sync turns, then reads the list again', (
    tester,
  ) async {
    final bonds = fourBonds()..synced = SyncDone(tester.binding.clock.now());
    await openLedger(tester, bonds);
    final before = bonds.reads;
    bonds.open = [];
    await tester.tap(find.byTooltip(RegExp('Sync')));
    await tester.pumpAndSettle();
    expect(bonds.syncs, 1);
    expect(bonds.reads, before + 1);
    expect(find.text('Danger: CARE lowered it'), findsNothing);
  });

  testWidgets('FEAT047 AC2 TC32 a second Sync within a minute', (tester) async {
    final bonds = fourBonds()..synced = const SyncTooEarly(42);
    await openLedger(tester, bonds);
    await tester.tap(find.byTooltip(RegExp('Sync')));
    await tester.pump();
    await tester.pump();
    expect(
      find.text('Synced just now. Tap Sync again in 42 seconds.'),
      findsOne,
    );
    await tester.tap(find.byTooltip(RegExp('Sync')));
    await tester.pump(const Duration(seconds: 1));
    expect(bonds.syncs, 1);
    expect(
      find.text('Synced just now. Tap Sync again in 41 seconds.'),
      findsOne,
    );
    for (var second = 0; second < 41; second++) {
      await tester.pump(const Duration(seconds: 1));
    }
    expect(find.textContaining('Synced just now'), findsNothing);
  });

  testWidgets('FEAT042 AC3 TC3 FEAT047 AC3 TC33 Sync failed, the bonds stay', (
    tester,
  ) async {
    for (final (offline, text) in [
      (true, 'No internet. You see the bonds saved on this phone.'),
      (false, 'Bond websites down. You see the bonds saved on this phone.'),
    ]) {
      final bonds = fourBonds()..synced = SyncFailed(offline: offline);
      await openLedger(tester, bonds);
      await tester.tap(find.byTooltip(RegExp('Sync')));
      await tester.pumpAndSettle();
      expect(find.text('Could not sync your watchlist'), findsOne);
      expect(find.text(text), findsOne);
      expect(find.text('WATCHING'), findsOne);
      await tapOn(tester, find.text('Try again'));
      expect(bonds.syncs, 2);
      await tapOn(tester, find.text('Dismiss').first);
      expect(find.text('Could not sync your watchlist'), findsNothing);
      await tester.pumpWidget(const SizedBox());
    }
  });

  testWidgets('FEAT022 XC1 TC33 TalkBack words, touch and contrast', (
    tester,
  ) async {
    final handle = tester.ensureSemantics();
    tall(tester);
    await openLedger(tester, fourBonds());
    expect(
      find.bySemanticsLabel(RegExp('AA to AA minus in October 2026')),
      findsOne,
    );
    expect(
      find.bySemanticsLabel('Details of INE000Y05678, GoldenPi'),
      findsOne,
    );
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    handle.dispose();
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets('FEAT022 XC2 TC34 320 dp and letters at 200 percent', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(320, 4000);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await openLedger(tester, fourBonds());
      expect(tester.takeException(), isNull);
      await openLedger(tester, FakeWatchlist());
      expect(tester.takeException(), isNull);
    });
  });
}
