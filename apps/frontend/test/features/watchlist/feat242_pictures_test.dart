@Tags(['pictures'])
library;

import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:app/core/network/web_client.dart' as http;
import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/fact_source.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';
import 'package:app/features/watchlist/presentation/widgets/payout_box.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, noPlan, ok, openAddForm;
import 'feat022_card_line_test.dart' show ended, nameless;
import 'feat022_ledger_test.dart'
    show finance, fourBonds, infra, lowered, openLedger, power;
import 'feat022_order_test.dart' show sortButton;
import 'feat034_details_test.dart' show dots, hold, keys, saved;
import 'feat047_changes_test.dart' as changed show now;
import 'feat240_rating_test.dart'
    show Json, careLowered, history, rated, shownRating;
import 'feat240_security_test.dart' show charge, cover;
import 'feat242_own_values_test.dart' show choose, pencil, tapOn, typeOwn;
import 'feat243_wait_test.dart' show askToSave, bbPlus, counting, save, wait;
import 'feat245_share_test.dart' as sharing show bond, share;
import 'feat248_liquidity_test.dart' show liquid;
import 'watchlist_fake.dart';

/// The phones beside each other in one picture: width in dp, size of letters.
const phones = [(412.0, 1.0), (360.0, 1.0), (412.0, 1.15), (360.0, 2.0)];
const phoneHeight = 915.0;

DateTime noon() => DateTime.utc(2026, 12, 27, 6, 30);

/// All fonts of the app with the icons, as the phone has them.
Future<void> loadAllFonts() async {
  final list = await rootBundle.loadString('FontManifest.json');
  for (final font in (jsonDecode(list) as List).cast<Map<String, Object?>>()) {
    final loader = FontLoader(font['family']! as String);
    for (final file in (font['fonts']! as List).cast<Map<String, Object?>>()) {
      loader.addFont(rootBundle.load(file['asset']! as String));
    }
    await loader.load();
  }
}

/// Makes the phone as high as its page, or as the window on top of it, so that
/// all of it is seen.
Future<void> showWhole(WidgetTester tester) async {
  final window = find.byWidgetPredicate(
    (one) => one is Dialog || one is BottomSheet,
  );
  final areas = window.evaluate().isEmpty
      ? find.byType(Scrollable)
      : find.descendant(of: window, matching: find.byType(Scrollable));
  for (var turn = 0; turn < 6; turn++) {
    var more = 0.0;
    for (final area in tester.stateList<ScrollableState>(areas)) {
      if (area.position.axis == Axis.vertical) {
        more = math.max(more, area.position.maxScrollExtent);
      }
    }
    if (more == 0) return;
    final now = tester.view.physicalSize;
    tester.view.physicalSize = Size(now.width, now.height + more.ceil());
    await tester.pumpAndSettle();
  }
}

/// Taps something of the ledger that can stand below the first screen: with
/// large letters the list has not built it yet.
Future<void> tapInLedger(WidgetTester tester, Finder what) async {
  final phone = tester.view.physicalSize;
  await showWhole(tester);
  await tapOn(tester, what);
  tester.view.physicalSize = phone;
  await tester.pumpAndSettle();
}

Future<ui.Image> beside(List<ui.Image> all) async {
  const gap = 24.0;
  final recorder = ui.PictureRecorder();
  final canvas = Canvas(recorder);
  final width = all.fold(gap, (sum, one) => sum + one.width + gap);
  final height = all.map((one) => one.height).reduce(math.max) + 2 * gap;
  canvas.drawColor(const Color(0xFF606060), BlendMode.src);
  var left = gap;
  for (final one in all) {
    canvas.drawImage(one, Offset(left, gap), Paint());
    left += one.width + gap;
  }
  return recorder.endRecording().toImage(width.ceil(), height.ceil());
}

/// Compares one state on all [phones] with its approved picture.
Future<void> expectPicture(
  WidgetTester tester,
  String name,
  Future<void> Function() open, {
  bool whole = true,
  bool still = true,
}) async {
  EditableText.debugDeterministicCursor = true;
  // Shadows as on the phone, not as black rings.
  debugDisableShadows = false;
  tester.view.devicePixelRatio = 1;
  tester.platformDispatcher.accessibilityFeaturesTestValue =
      FakeAccessibilityFeatures(disableAnimations: still);
  addTearDown(() {
    EditableText.debugDeterministicCursor = false;
    tester.view.reset();
    tester.platformDispatcher.clearAllTestValues();
  });
  final shown = <ui.Image>[];
  for (final (width, letters) in phones) {
    await tester.pumpWidget(const SizedBox());
    tester.view.physicalSize = Size(width, phoneHeight);
    tester.platformDispatcher.textScaleFactorTestValue = letters;
    await open();
    if (whole) await showWhole(tester);
    expect(tester.takeException(), isNull, reason: '$name $width $letters');
    final page = tester.element(find.byType(MaterialApp));
    shown.add((await tester.runAsync(() => captureImage(page)))!);
  }
  final sheet = (await tester.runAsync(() => beside(shown)))!;
  debugDisableShadows = true;
  await expectLater(sheet, matchesGoldenFile('../../goldens/$name.png'));
  // Ends every clock of the last page.
  await tester.pumpWidget(const SizedBox());
}

const perpetual = WatchedBond(
  id: 'b5',
  isin: 'INE000V04444',
  companyKey: 'bank',
  company: 'Example Bank Limited',
  tier: BondTier.watching,
  expectedYield: 8.85,
  broker: 'Grip',
  payoutCycle: 'annual',
  noEndDate: true,
  secured: false,
  plan: PayoutPlan(noEndDate: true),
  grade: LiquidityGrade.thin,
);

/// A row of the ledger with the months and the liquidity that the engine adds.
WatchedBond row(
  WatchedBond bond,
  int months,
  DateTime end,
  LiquidityGrade grade, {
  bool soon = false,
  bool news = false,
}) => WatchedBond(
  id: bond.id,
  isin: bond.isin,
  companyKey: bond.companyKey,
  company: bond.company,
  tier: bond.tier,
  ratingLowered: bond.ratingLowered,
  daysLeft: bond.daysLeft,
  expectedYield: bond.expectedYield,
  broker: bond.broker,
  payoutCycle: bond.payoutCycle,
  maturityDate: end,
  secured: bond.secured,
  plan: PayoutPlan(monthsLeft: months, endsSoon: soon, end: end),
  grade: grade,
  hasNews: news,
);

/// With [news] a Sync changed two bonds, as on drawing 2.7.
FakeWatchlist manyBonds({bool news = false}) => FakeWatchlist()
  ..last = (at: DateTime.utc(2026, 12, 27, 4), failure: null)
  ..open = [lowered]
  ..pages = [
    LedgerPage(
      rows: [
        row(infra, 39, DateTime.utc(2030, 3, 31), LiquidityGrade.noTrades),
        row(
          power,
          2,
          DateTime.utc(2027, 2, 27),
          LiquidityGrade.thin,
          soon: true,
          news: news,
        ),
        for (final (id, broker, rate) in [
          ('b4', 'Grip', 9.75),
          ('b3', 'Zerodha-Kite', 9.65),
        ])
          row(
            finance(id, broker, rate),
            27,
            DateTime.utc(2029, 3, 31),
            LiquidityGrade.liquid,
            news: news && id == 'b4',
          ),
        perpetual,
        nameless,
        ended,
      ],
      watching: 7,
      lowered: 1,
      fresh: news ? 2 : 0,
      groups: const {
        BondTier.danger: 1,
        BondTier.maturing: 1,
        BondTier.watching: 4,
        BondTier.matured: 1,
      },
    ),
  ];

final plan = PayoutPlan(
  monthsLeft: 27,
  paymentsLeft: 28,
  nextInterest: DateTime.utc(2026, 12, 31),
  end: DateTime.utc(2029, 3, 31),
);

/// A bond with much to tell: lowered, may end early, paid last.
final Json rich = {
  'company': 'Example Finance Limited',
  ...shownRating('AA-', 'care'),
  ...cover(110, text: charge),
  'payoutCycle': 'monthly',
  'issuerType': 'ncd',
  'listingStatus': 'listed',
  'maturityDate': '2029-03-31',
  'creditDay': 31,
  'agencyRatings': [
    rated('care', 'AA-', '2026-10-09'),
    rated('crisil', 'AA', '2026-03-02'),
    rated('icra', 'AA', '2025-08-11'),
  ],
  'agenciesDiffer': true,
  'ratingSignals': [careLowered],
  'ratingHistory': changes,
  'earlyEnd': {'from': '2028-06-20'},
  'paidLast': 'subordinated',
  'payoutPlan': {
    ...noPlan,
    'maturityDate': '2029-03-31',
    'monthsLeft': 27,
    'paymentsLeft': 28,
    'nextInterestDate': '2026-12-31',
    'nextInterestEstimated': false,
  },
};

/// The saved bond with the months that the engine counts for it.
final counted = SavedBond(
  id: saved.id,
  site: saved.site,
  input: saved.input,
  version: saved.version,
  plan: once,
);

/// A Sync changed the Coupon, the cover and a fact that the owner typed.
final synced = SavedBond(
  id: saved.id,
  site: changed.now,
  own: OwnValues.none.put(Fact.creditDay, 15),
  before: BondFacts(
    isin: saved.isin,
    couponPercent: 9,
    creditDay: 19,
    secured: true,
    assetCover: const AssetCover(percent: 105),
  ),
  hasNews: true,
  input: saved.input,
  version: saved.version,
  plan: once,
);

/// Everything that drawing 2.7 shows on Details stands in this bond.
final full = SavedBond(
  id: saved.id,
  site: BondFacts(
    isin: saved.isin,
    company: saved.site.company,
    rating: 'AA-',
    agency: const Agency('care'),
    issuerType: saved.site.issuerType,
    couponPercent: saved.site.couponPercent,
    faceValueMinor: saved.site.faceValueMinor,
    payoutCycle: saved.site.payoutCycle,
    secured: false,
    maturityDate: saved.site.maturityDate,
    creditDay: saved.site.creditDay,
    listingStatus: saved.site.listingStatus,
    unrated: false,
    agencyRatings: [
      AgencyRating(
        agency: const Agency('care'),
        rating: 'AA-',
        on: DateTime.utc(2026, 10, 9),
      ),
      AgencyRating(
        agency: const Agency('icra'),
        rating: 'AA',
        on: DateTime.utc(2026, 3, 2),
      ),
      AgencyRating(
        agency: const Agency('crisil'),
        rating: 'AA+',
        on: DateTime.utc(2025, 6, 2),
      ),
    ],
    agenciesDiffer: true,
    ratingSignals: saved.site.ratingSignals,
    ratingHistory: [
      AgencyHistory(
        agency: const Agency('care'),
        changes: [
          RatingChange(
            kind: ChangeKind.lowered,
            rating: 'AA-',
            on: DateTime.utc(2026, 10, 9),
          ),
          RatingChange(
            kind: ChangeKind.firstRating,
            rating: 'AA',
            on: DateTime.utc(2019, 10, 5),
          ),
        ],
      ),
    ],
    negativeWatches: const [Agency('care')],
    earlyEnd: EarlyEnd(DateTime.utc(2028, 6, 20)),
    paidLast: PaidLast.subordinated,
    liquidity: saved.site.liquidity,
    sources: FactSources(
      fetchedOn: DateTime.utc(2026, 12, 27),
      facts: {
        Fact.company: FactSource('nsdl', DateTime.utc(2026, 12, 27)),
        Fact.rating: FactSource('nse', DateTime.utc(2026, 12, 27)),
        Fact.coupon: FactSource('indiabonds', DateTime.utc(2026, 12, 27)),
        Fact.secured: FactSource('goldenpi', DateTime.utc(2026, 12, 12)),
      },
    ),
  ),
  input: saved.input,
  version: saved.version,
  plan: once,
);
final once = PayoutPlan(
  monthsLeft: 39,
  paymentsLeft: 1,
  nextInterest: DateTime.utc(2030, 3, 31),
  end: DateTime.utc(2030, 3, 31),
);

final List<Json> changes = [
  history('care', [
    ('AA-', '2026-10-09', 'lowered'),
    ('AA', '2023-02-01', 'raised'),
    ('AA', '2019-10-05', 'firstRating'),
  ]),
  history('crisil', [
    ('AA', '2026-03-02', 'ratedAgain'),
    (null, '2025-11-02', 'withdrawn'),
    ('AA', null, 'firstKnown'),
  ]),
];

void main() {
  setUpAll(loadAllFonts);

  Future<void> form(
    WidgetTester tester, {
    Json? facts,
    FakeWatchlist? list,
  }) async {
    await openAddForm(
      tester,
      FakeEngine((_) async => ok({...answer(found), ...?facts})),
      watchlist: (list ?? FakeWatchlist())
        ..counts = ((_) => plan)
        ..days = [liquid],
      now: noon,
    );
    if (facts == null) return;
    await fetchIsin(tester, found);
    await tester.pumpAndSettle();
  }

  Future<void> details(WidgetTester tester, [SavedBond? bond]) async {
    final bonds = manyBonds()
      ..stored = {'b1': bond ?? counted}
      ..counts = ((_) => once)
      ..days = [liquid];
    await openLedger(tester, bonds, now: noon);
    await tapInLedger(tester, firstRow);
  }

  Future<void> menu(WidgetTester tester, String choice) async {
    await details(tester);
    await tapOn(tester, dots);
    await tapOn(tester, find.text(choice));
  }

  final states = <(String, String, Future<void> Function(WidgetTester))>[
    ('ledger', 'ledger_full', (t) => openLedger(t, manyBonds(), now: noon)),
    (
      'ledger',
      'ledger_empty',
      (t) => openLedger(t, FakeWatchlist(), now: noon),
    ),
    (
      'ledger',
      'ledger_loading',
      (t) => openLedger(
        t,
        fourBonds()..hold = () => Completer<void>().future,
        now: noon,
      ),
    ),
    (
      'ledger',
      'ledger_sort_open',
      (t) async {
        await openLedger(t, manyBonds(), now: noon);
        await tapOn(t, sortButton);
        expect(find.text('A to Z').hitTestable(), findsOne);
      },
    ),
    (
      'ledger',
      'ledger_nse_silent',
      (t) async {
        final list = manyBonds()
          ..nse = (
            reading: false,
            silent: true,
            latest: DateTime.utc(2026, 12, 29),
          );
        await openLedger(t, list);
      },
    ),
    (
      'ledger',
      'ledger_after_sync',
      (t) => openLedger(t, manyBonds(news: true), now: noon),
    ),
    ('form', 'form_empty', form),
    ('form', 'form_found', (t) => form(t, facts: rich)),
    (
      'form',
      'form_own_values',
      (t) async {
        await form(t, facts: rich);
        await choose(t, 'Rating', 'AAA');
        await typeOwn(t, 'Coupon (%)', '9.60');
      },
    ),
    (
      'form',
      'form_yield_missing',
      (t) async {
        await form(
          t,
          facts: rich,
          list: FakeWatchlist()
            ..outcomes = [
              const DetailsMissing({NeededBox.expectedYield}),
            ],
        );
        await tapOn(t, save);
      },
    ),
    (
      'form',
      'form_company_watched',
      (t) async {
        await form(
          t,
          facts: rich,
          list: FakeWatchlist()
            ..outcomes = [
              const CompanyWatched(
                isin: 'INE062A08413',
                company: 'State Bank of India',
              ),
            ],
        );
        await tapOn(t, save);
      },
    ),
    (
      'form',
      'form_agencies',
      (t) async {
        await form(t, facts: rich);
        await tapOn(t, pencil('Rating Agency'));
      },
    ),
    (
      'form',
      'form_rating_history',
      (t) async {
        await form(
          t,
          facts: {...shownRating('AA-', 'care'), 'ratingHistory': changes},
        );
        await tapOn(t, find.widgetWithText(TextButton, 'More').first);
      },
    ),
    ('saved', 'details', (t) => details(t, full)),
    ('saved', 'details_after_sync', (t) => details(t, synced)),
    ('saved', 'edit_target', (t) => menu(t, 'Edit target')),
    (
      'saved',
      'remove',
      (t) async {
        await menu(t, 'Remove from Watchlist');
        await keys(t, 'INE000Y05678');
        await t.pumpAndSettle();
        expect(hold, findsOne);
      },
    ),
    (
      'saved',
      'share_sheet',
      (t) async {
        await openLedger(
          t,
          manyBonds()..stored = {'b1': sharing.bond()},
          now: noon,
        );
        await tapInLedger(t, sharing.share);
      },
    ),
  ];
  for (final (page, name, open) in states) {
    Future<void> compare(WidgetTester tester) =>
        // A taller phone would close the open list.
        expectPicture(
          tester,
          name,
          () => open(tester),
          whole: name != 'ledger_sort_open',
        );
    if (page == 'ledger') {
      testWidgets('FEAT242 XC21 TC86 the picture $name', compare);
    } else if (page == 'form') {
      testWidgets('FEAT242 XC21 TC87 the picture $name', compare);
    } else {
      testWidgets('FEAT242 XC21 TC88 the picture $name', compare);
    }
  }

  testWidgets('FEAT242 XC21 TC87 the picture risk_window', (tester) async {
    await expectPicture(
      tester,
      'risk_window',
      () async {
        await askToSave(tester, risky: bbPlus, rating: 'BB+', still: false);
        await wait(tester, 4);
        expect(counting(26), findsOne);
        // Without animations the app shows the number without its ring.
        expect(find.byType(CircularProgressIndicator), findsWidgets);
      },
      whole: false,
      still: false,
    );
  });

  testWidgets('FEAT242 XC21 TC87 the picture fetch_timer', (tester) async {
    await expectPicture(
      tester,
      'fetch_timer',
      () async {
        final gate = Completer<http.Response>();
        final engine = FakeEngine((_) => gate.future);
        await openAddForm(tester, engine, still: false);
        await fetchIsin(tester, found);
        await tester.pump();
        await tester.pump(const Duration(seconds: 12)); // as on the drawing
        await tester.pump(kThemeChangeDuration); // the letters are dark
        expect(find.text('12'), findsOne);
        // Without animations the app shows the number without its ring.
        expect(find.byType(CircularProgressIndicator), findsWidgets);
      },
      whole: false,
      still: false,
    );
    // No answer ever comes: the clocks of the four questions run out.
    await tester.pump(const Duration(seconds: 31));
  });

  testWidgets('FEAT242 XC21 TC88 the picture months_box', (tester) async {
    final next = DateTime.utc(2026, 12, 31);
    await expectPicture(tester, 'months_box', () async {
      await tester.pumpWidget(
        MaterialApp(
          debugShowCheckedModeBanner: false,
          theme: appTheme,
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          home: Scaffold(
            body: SingleChildScrollView(
              padding: const EdgeInsets.all(AppSpace.m),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                spacing: AppSpace.m,
                children: [
                  for (final (one, cycle) in [
                    (plan, 'monthly'),
                    (
                      PayoutPlan(
                        monthsLeft: 0,
                        daysLeft: 4,
                        endsSoon: true,
                        paymentsLeft: 1,
                        nextInterest: next,
                        nextInterestEstimated: true,
                      ),
                      'monthly',
                    ),
                    (
                      PayoutPlan(
                        monthsLeft: 39,
                        paymentsLeft: 1,
                        nextInterest: next,
                        end: DateTime.utc(2030, 3, 14),
                      ),
                      'atMaturity',
                    ),
                    (PayoutPlan(noEndDate: true, nextInterest: next), 'annual'),
                    (
                      PayoutPlan(ended: true, end: DateTime.utc(2024, 3, 14)),
                      'annual',
                    ),
                    (const PayoutPlan(), null),
                  ])
                    PayoutBox(one, payoutCycle: cycle),
                ],
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
    });
  });
}
