import 'dart:async';

import 'package:app/features/watchlist/data/repositories/phone_share.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/fact_source.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/presentation/widgets/share_content.dart';
import 'package:app/features/watchlist/presentation/widgets/share_picture.dart';
import 'package:app/l10n/app_localizations.dart';
import 'package:app/l10n/app_localizations_en.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat022_ledger_test.dart' show fourBonds, openLedger;
import 'feat242_own_values_test.dart' show tapOn;
import 'watchlist_fake.dart';

const care = Agency('care');
final today = DateTime.utc(2026, 12, 27);
final site = siteWith(FactSources(fetchedOn: today));

BondFacts siteWith(FactSources sources) => BondFacts(
  isin: 'INE000Y05678',
  company: 'Example Infra Limited',
  rating: 'AA-',
  agency: care,
  unrated: false,
  couponPercent: 9.1,
  faceValueMinor: 100000000,
  payoutCycle: 'annual',
  issuerType: 'corporate_bond',
  listingStatus: 'listed',
  maturityDate: DateTime.utc(2030, 3, 31),
  creditDay: 31,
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
  earlyEnd: EarlyEnd(DateTime.utc(2028, 6, 20)),
  paidLast: PaidLast.subordinated,
  liquidity: const Liquidity(
    grade: LiquidityGrade.liquid,
    daysKnown: 30,
    daysTraded: 25,
    bonds: 8200,
    valueMinor: 820000000,
  ),
  sources: sources,
);

SavedBond bond({
  BondFacts? facts,
  OwnValues own = OwnValues.none,
  List<BrokerYield> brokers = const [(broker: 'GoldenPi', expectedYield: 9.4)],
}) => SavedBond(
  id: 'b1',
  site: facts ?? site,
  own: own,
  plan: const PayoutPlan(monthsLeft: 39),
  brokers: brokers,
  input: const OwnerInput(
    expectedYield: 9.4,
    targetMinor: 123456700,
    quantity: 777,
    broker: 'GoldenPi',
    note: 'My secret note',
  ),
);

final share = find.byTooltip('Share the bond INE000Y05678');
final sheet = find.byType(BottomSheet);
final send = find.widgetWithText(FilledButton, 'Share picture and text');

void main() {
  final AppLocalizations words = AppLocalizationsEn();
  String text(SavedBond bond) => ShareContent(words, bond, today).text(words);

  test('FEAT245 AC1 TC1 the full text', () {
    expect(
      text(bond()),
      '''
Example Infra Limited
ISIN: INE000Y05678
⚠ Danger: CARE lowered it. AA to AA- in Oct 2026
⚠ Unsecured. No assets protect your money.
ⓘ Can end early. The company may pay back from 20 Jun 2028. Then your interest stops.
ⓘ Paid last if the company fails. This bond is subordinated: other lenders get their money first.

Rating: AA- (CARE)
Coupon: 9.10%
Face Value: ₹\u00a010,00,000
Payout Cycle: Annual
Issuer Type: Corporate bond
Listing Status: Listed
Maturity Date: 31 Mar 2030 (39 months left)
Interest Credit Day: 31
Security: Unsecured

Available at:
GoldenPi: expected yield 9.40%

Facts of 27 Dec 2026. They can change. Check them before you buy. This is not investment advice.

DK Bond Alert app: https://github.com/Adi-Mudi/dk-bond-tracker/releases/latest''',
    );
  });

  test('FEAT245 AC2 TC2 never the amounts, the quantity, the note or the '
      'liquidity', () {
    final said = text(bond());
    for (final secret in [
      '12,34,567',
      '777',
      'secret',
      'Target',
      'Quantity',
      'iquid',
      'NSE',
      '8,200',
      '82,00,000',
    ]) {
      expect(said, isNot(contains(secret)));
    }
  });

  test('FEAT245 AC3 TC3 own values are marked, a better rating stays here', () {
    final own = OwnValues.none.put(Fact.coupon, 9.6).put(Fact.rating, (
      grade: 'AAA',
      agency: care,
    ));
    final said = text(bond(own: own));
    expect(said, contains('Coupon: 9.60% (typed by the sender)'));
    expect(said, contains('Rating: AA- (CARE)\n'));
    expect(said, isNot(contains('AAA')));
    final worse = OwnValues.none.put(Fact.rating, (grade: 'BB', agency: care));
    expect(
      text(bond(own: worse)),
      allOf(
        contains('Rating: BB (CARE) (typed by the sender)'),
        contains('High risk: you may not get your money back.'),
      ),
    );
  });

  test('FEAT245 AC4 TC4 no broker, one and two', () {
    final without = text(bond(brokers: [(broker: null, expectedYield: 9.4)]));
    expect(without, contains('Expected Yield: 9.40%'));
    expect(without, isNot(contains('Available at')));
    final two = text(
      bond(
        brokers: [
          (broker: 'Grip', expectedYield: 9.75),
          (broker: 'Zerodha-Kite', expectedYield: null),
          (broker: null, expectedYield: 9),
        ],
      ),
    );
    expect(
      two,
      contains(
        'Available at:\nGrip: expected yield 9.75%\n'
        'Zerodha-Kite: expected yield —\n\n',
      ),
    );
  });

  test('FEAT245 XC1 TC5 a bond of which little is known, and an ended one', () {
    final little = text(
      const SavedBond(
        id: 'b1',
        site: BondFacts(isin: 'INE000Y05678'),
      ),
    );
    expect(little, startsWith('Company name missing\nISIN: INE000Y05678\n'));
    expect(little, contains('Facts of 27 Dec 2026'));
    expect(little, isNot(contains('null')));
    final ended = text(
      SavedBond(
        id: 'b1',
        site: BondFacts(isin: found2, maturityDate: DateTime.utc(2024, 3, 14)),
        plan: PayoutPlan(ended: true, end: DateTime.utc(2024, 3, 14)),
      ),
    );
    expect(ended, contains('This bond already ended on 14 Mar 2024.'));
    expect(ended, contains('Maturity Date: 14 Mar 2024\n'));
  });

  // The solid letters of the test font: thin real ones are measured too light.
  testWidgets('FEAT245 XC6 TC13 TalkBack, touch and contrast', (tester) async {
    tester.view.physicalSize = const Size(412 * 3, 1600 * 3);
    addTearDown(tester.view.reset);
    final handle = tester.ensureSemantics();
    await openLedger(tester, fourBonds()..stored = {'b1': bond()});
    await tapOn(tester, share);
    expect(
      find.bySemanticsLabel(RegExp('Rating[\\s\\S]*AA- · CARE')),
      findsOne,
    );
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    handle.dispose();
  });

  group('window', () {
    late FakeWatchlist list;
    late List<(Uint8List, String)> sent;
    late Future<Object?> Function() phone;
    setUpAll(loadFonts);
    setUp(() {
      list = fourBonds()..stored = {'b1': bond()};
      sent = [];
      phone = () async => null;
      TestWidgetsFlutterBinding.ensureInitialized();
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(const MethodChannel('dkbt/phone'), (
            call,
          ) async {
            if (call.method != 'share') return true;
            final given = call.arguments as Map;
            sent.add((given['picture'] as Uint8List, given['text'] as String));
            return phone();
          });
    });

    /// The picture is drawn outside the clock of the test.
    Future<void> tapSend(WidgetTester tester) async {
      await tester.runAsync(() async {
        await tester.tap(send);
        await Future<void>.delayed(const Duration(milliseconds: 400));
      });
      await tester.pumpAndSettle();
    }

    testWidgets('FEAT245 AC5 TC6 seen first, then the picture and the text', (
      tester,
    ) async {
      await openLedger(tester, list);
      await tapOn(tester, share);
      expect(find.text('Share this bond'), findsOne);
      expect(
        find.text(
          'This is what the other person gets. Your amounts and your note are '
          'never in it.',
        ),
        findsOne,
      );
      expect(sent, isEmpty);
      await tapSend(tester);
      final (picture, said) = sent.single;
      expect(picture.sublist(1, 4), 'PNG'.codeUnits);
      expect(
        ByteData.sublistView(picture, 16, 20).getUint32(0),
        SharePicture.width * 3,
      );
      expect(said, text(bond()));
      expect(sheet, findsNothing);
    });

    testWidgets('FEAT245 AC5 TC7 Cancel sends nothing, also from Details', (
      tester,
    ) async {
      await openLedger(tester, list);
      await tapOn(tester, firstRow);
      await tapOn(tester, share);
      expect(sheet, findsOne);
      await tapOn(tester, find.text('Cancel'));
      expect(sheet, findsNothing);
      expect(sent, isEmpty);
    });

    testWidgets('FEAT245 XC2 TC8 a double tap shares once', (tester) async {
      final gate = Completer<Object?>();
      phone = () => gate.future;
      await openLedger(tester, list);
      await tester.ensureVisible(share);
      await tester.pumpAndSettle();
      await tester.tap(share);
      await tester.tap(share, warnIfMissed: false);
      await tester.pumpAndSettle();
      expect(sheet, findsOne);
      await tapSend(tester);
      expect(tester.widget<FilledButton>(send).onPressed, isNull);
      await tester.tap(send, warnIfMissed: false);
      gate.complete(null);
      await tester.pumpAndSettle();
      expect(sent, hasLength(1));
      expect(sheet, findsNothing);
    });

    testWidgets('FEAT245 XC3 TC9 the phone cannot share', (tester) async {
      phone = () => throw PlatformException(code: 'share');
      await openLedger(tester, list);
      await tapOn(tester, share);
      await tapSend(tester);
      expect(find.text('Sharing did not work. Try again.'), findsOne);
      phone = () async => null;
      await tapSend(tester);
      expect(sheet, findsNothing);
    });

    testWidgets('FEAT245 AC2 TC10 Hide amounts changes nothing', (
      tester,
    ) async {
      await openLedger(tester, list);
      expect(find.byTooltip('Show amounts'), findsOne);
      await tapOn(tester, share);
      expect(
        find.descendant(of: sheet, matching: find.text('₹\u00a010,00,000')),
        findsOne,
        reason: 'the face value is no secret',
      );
      expect(
        find.descendant(of: sheet, matching: find.text('••••')),
        findsNothing,
      );
    });

    testWidgets('FEAT245 XC4 TC11 the bond could not be read', (tester) async {
      await openLedger(tester, list);
      list.broken = true;
      await tapOn(tester, share);
      expect(find.text('Could not load this bond'), findsOne);
      expect(tester.widget<FilledButton>(send).onPressed, isNull);
      list.broken = false;
      await tapOn(tester, find.text('Try again'));
      expect(tester.widget<FilledButton>(send).onPressed, isNotNull);
    });

    testWidgets('FEAT245 XC5 TC12 long names, 320 dp, letters at 200 percent', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(320, 700);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      final name = 'Very Long Company Name ' * 5;
      list.stored = {
        'b1': bond(
          facts: BondFacts(isin: site.isin, company: name, secured: true),
          brokers: [(broker: 'B' * 60, expectedYield: 9.4)],
        ),
      };
      await openLedger(tester, list);
      await tapOn(tester, find.text('See details'));
      await tapOn(tester, share);
      expect(tester.takeException(), isNull);
      expect(tester.getSize(find.byType(SharePicture)).width, 380);
      await tapSend(tester);
      expect(sent, hasLength(1));
      expect(tester.takeException(), isNull);
    });
  });

  testWidgets('FEAT245 AC1 TC16 a rating that is not known is told, in the '
      'text and in the picture', (tester) async {
    final unknown = bond(
      facts: const BondFacts(isin: 'INE000Y05678', company: 'Example'),
    );
    expect(
      text(unknown),
      allOf(
        contains(
          '⚠ Rating not known. No website told the rating. '
          'Treat it as high risk.',
        ),
        contains('\nRating: Not known\n'),
      ),
    );
    await openLedger(tester, fourBonds()..stored = {'b1': unknown});
    await tapOn(tester, share);
    for (final said in [
      'Rating not known',
      'No website told the rating. Treat it as high risk.',
      'Not known',
    ]) {
      expect(
        find.descendant(
          of: find.byType(SharePicture),
          matching: find.text(said),
        ),
        findsOne,
      );
    }
    final rated = OwnValues.none.put(Fact.rating, (grade: 'AA', agency: care));
    expect(
      text(bond(facts: unknown.site, own: rated)),
      isNot(contains('not known')),
    );
  });

  testWidgets('FEAT245 AC3 TC17 a typed company name is marked', (
    tester,
  ) async {
    final typed = bond(own: OwnValues.none.put(Fact.company, 'My Name Ltd'));
    expect(text(typed), startsWith('My Name Ltd (typed by the sender)\n'));
    await openLedger(tester, fourBonds()..stored = {'b1': typed});
    await tapOn(tester, share);
    expect(
      find.descendant(
        of: find.byType(SharePicture),
        matching: find.text('typed by the sender'),
      ),
      findsOne,
    );
  });

  test('FEAT245 AC1 TC18 every risk sign stands in the share', () {
    const isin = 'INE000Y05678';
    const rated = 'AA';
    for (final sign in RiskSign.values) {
      final (facts, said) = switch (sign) {
        RiskSign.ended => (
          BondFacts(
            isin: isin,
            rating: rated,
            maturityDate: DateTime.utc(2026, 12, 26),
          ),
          '⚠ Already ended. This bond already ended on 26 Dec 2026.',
        ),
        RiskSign.lowered => (
          BondFacts(
            isin: isin,
            rating: rated,
            ratingSignals: site.ratingSignals,
          ),
          '⚠ Danger: CARE lowered it',
        ),
        RiskSign.unrated => (
          const BondFacts(isin: isin, unrated: true),
          '⚠ Unrated. No agency has rated this bond.',
        ),
        RiskSign.lowRating => (
          const BondFacts(isin: isin, rating: 'BB+', agency: care),
          '⚠ Rating BB+. High risk: you may not get your money back.',
        ),
        RiskSign.unknownRating => (
          const BondFacts(isin: isin),
          '⚠ Rating not known. No website told the rating.',
        ),
        RiskSign.unsecured => (
          const BondFacts(isin: isin, rating: rated, secured: false),
          '⚠ Unsecured. No assets protect your money.',
        ),
        RiskSign.lowCover => (
          const BondFacts(
            isin: isin,
            rating: rated,
            secured: true,
            assetCover: AssetCover(percent: 60),
          ),
          '⚠ Low asset cover',
        ),
        RiskSign.atMaturity => (
          const BondFacts(isin: isin, rating: rated, payoutCycle: 'atMaturity'),
          'ⓘ At maturity',
        ),
        RiskSign.earlyEnd => (
          const BondFacts(isin: isin, rating: rated, earlyEnd: EarlyEnd()),
          'ⓘ Can end early',
        ),
        RiskSign.noEndDate => (
          const BondFacts(isin: isin, rating: rated, noEndDate: true),
          '⚠ No end date. This bond never ends.',
        ),
        RiskSign.paidLast => (
          const BondFacts(
            isin: isin,
            rating: rated,
            paidLast: PaidLast.subordinated,
          ),
          'ⓘ Paid last if the company fails',
        ),
        RiskSign.paidLastPerpetual => (
          const BondFacts(
            isin: isin,
            rating: rated,
            paidLast: PaidLast.perpetual,
          ),
          '⚠ Paid last if the company fails',
        ),
      };
      final told = text(bond(facts: facts));
      expect(told, contains('\n$said'), reason: sign.name);
      expect(
        RegExp('^[⚠ⓘ]', multiLine: true).allMatches(told),
        hasLength(1),
        reason: 'only ${sign.name}',
      );
    }
  });

  test('FEAT245 AC1 TC22 a coupon of 0 or a very low one is explained', () {
    BondFacts pays(double coupon, {DateTime? end, bool deep = false}) =>
        BondFacts(
          isin: 'INE000Y05678',
          couponPercent: coupon,
          payoutCycle: 'atMaturity',
          maturityDate: end,
          deepDiscount: deep,
        );
    const zero =
        'Coupon: No coupon ⚠ Zero coupon bond: no interest on the way.';
    final end = DateTime.utc(2030, 3, 15);
    expect(
      text(bond(facts: pays(0, end: end))),
      contains('$zero All your money comes on 15 Mar 2030.'),
    );
    expect(
      text(bond(facts: pays(0))),
      contains('$zero All your money comes when the bond ends.'),
    );
    const deep =
        'Deep discount bond: it pays little interest and is sold far '
        'below its face value.';
    expect(
      text(bond(facts: pays(2, end: end, deep: true))),
      contains('Coupon: 2.00% ⚠ $deep'),
    );
    expect(text(bond(facts: pays(2, end: end))), isNot(contains('discount')));
  });

  test('FEAT246 AC7 TC47 no credit day is sent when none is known', () {
    final facts = BondFacts(
      isin: 'INE000Y05678',
      payoutCycle: 'monthly',
      maturityDate: DateTime.utc(2030, 3, 15),
    );
    expect(text(bond(facts: facts)), isNot(contains('Interest Credit Day')));
    expect(
      text(bond(facts: facts, own: OwnValues.none.put(Fact.creditDay, 15))),
      contains('Interest Credit Day: 15 (typed by the sender)'),
    );
  });

  test('FEAT245 AC3 TC19 every own value is marked', () {
    final typed = <Fact, (Object, String)>{
      Fact.company: ('My Name Ltd', 'My Name Ltd'),
      Fact.rating: ((grade: 'BB', agency: care), 'Rating: BB (CARE)'),
      Fact.coupon: (9.6, 'Coupon: 9.60%'),
      Fact.faceValue: (100000, 'Face Value: ₹\u00a01,000'),
      Fact.payoutCycle: ('monthly', 'Payout Cycle: Monthly'),
      Fact.issuerType: ('ncd', 'Issuer Type: NCD'),
      Fact.listingStatus: ('unlisted', 'Listing Status: Unlisted'),
      Fact.maturityDate: (
        (day: DateTime.utc(2031, 3, 14)),
        'Maturity Date: 14 Mar 2031 (39 months left)',
      ),
      Fact.creditDay: (14, 'Interest Credit Day: 14'),
      Fact.secured: (true, 'Security: Secured'),
    };
    expect(typed.keys, unorderedEquals(Fact.values));
    for (final MapEntry(key: fact, value: (value, said)) in typed.entries) {
      final told = text(bond(own: OwnValues.none.put(fact, value))).split('\n');
      expect(told, contains('$said (typed by the sender)'), reason: fact.name);
      expect(
        told.where((line) => line.contains('typed by the sender')),
        hasLength(1),
        reason: 'only ${fact.name}',
      );
    }
  });

  test('FEAT245 AC1 TC20 the rating that counts, and a worse one of another '
      'agency', () {
    const infomerics = Agency('other', 'Infomerics');
    String told(String other, {String shown = 'AAA(CE)'}) => text(
      bond(
        facts: BondFacts(
          isin: 'INE000Y05678',
          rating: shown,
          agency: care,
          agenciesDiffer: true,
          agencyRatings: [
            AgencyRating(agency: care, rating: shown),
            AgencyRating(agency: infomerics, rating: other),
          ],
        ),
      ),
    );
    const sign =
        '⚠ Rating BB+ · Infomerics. High risk: you may not get your money '
        'back.';
    expect(
      told('BB+'),
      allOf(contains(sign), contains('Rating: AAA(CE) (CARE)')),
    );
    expect(told('BBB-'), isNot(contains('Infomerics')));
    expect(told('BB+', shown: 'D'), isNot(contains('Infomerics')));
    expect(told('C', shown: 'BB'), contains('⚠ Rating C · Infomerics'));
    expect(told('AA'), isNot(contains('Agencies differ')));
  });

  test('FEAT245 AC1 TC21 a high-risk rating of another agency is told when the '
      'shown rating is not known or typed as Unrated', () {
    const infomerics = Agency('other', 'Infomerics');
    String told(
      List<String> others, {
      String? shown,
      OwnValues own = OwnValues.none,
    }) => text(
      bond(
        facts: BondFacts(
          isin: 'INE000Y05678',
          rating: shown,
          agencyRatings: [
            for (final one in others)
              AgencyRating(agency: infomerics, rating: one),
          ],
        ),
        own: own,
      ),
    );
    const typed = OwnValues({Fact.rating: (grade: null, agency: null)});
    expect(told(['BB+']), contains('⚠ Rating BB+ · Infomerics'));
    expect(told(['BB+', 'D', 'C']), contains('⚠ Rating D · Infomerics'));
    expect(told(['BBB-']), isNot(contains('Infomerics')));
    expect(told([]), contains('Rating not known'));
    final unrated = told(['AA', 'BB'], shown: 'AA', own: typed);
    expect(unrated, contains('⚠ Rating BB · Infomerics'));
    expect(unrated, contains('⚠ Unrated'));
  });

  testWidgets('FEAT245 AC1 TC15 no website is named, in the text and in the '
      'picture', (tester) async {
    const websites = {
      'bondcentral': 'Bond Central',
      'bse': 'BSE',
      'cdsl': 'CDSL',
      'ezbond': 'EZBond',
      'goldenpi': 'GoldenPi',
      'grip': 'Grip',
      'indiabondinfo': 'NSDL India Bond Info',
      'indiabonds': 'India Bonds',
      'nsdl': 'NSDL',
      'nse': 'NSE',
      'rbi': 'RBI',
      'sebi': 'SEBI',
    };
    for (final MapEntry(key: code, value: name) in websites.entries) {
      final source = FactSource(code, today);
      final told = bond(
        facts: siteWith(
          FactSources(
            facts: {for (final fact in Fact.values) fact: source},
            ratings: [(care, source)],
            fetchedOn: today,
          ),
        ),
        brokers: const [(broker: 'Zerodha-Kite', expectedYield: 9.4)],
      );
      await tester.pumpWidget(const SizedBox());
      await openLedger(tester, fourBonds()..stored = {'b1': told});
      await tapOn(tester, share);
      final drawn = tester
          .widgetList<RichText>(
            find.descendant(
              of: find.byType(SharePicture),
              matching: find.byType(RichText),
            ),
          )
          .map((one) => one.text.toPlainText())
          .join('\n');
      expect(drawn, contains('9.10%'));
      final named = RegExp('\\b($code|$name)\\b', caseSensitive: false);
      expect(drawn, isNot(contains(named)), reason: 'picture, $name');
      expect(text(told), isNot(contains(named)), reason: 'text, $name');
    }
  });

  test('FEAT245 XC3 TC14 a phone without the call', () async {
    TestWidgetsFlutterBinding.ensureInitialized();
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(const MethodChannel('dkbt/phone'), null);
    expect(await shareByPhone(Uint8List(0), ''), isFalse);
  });
}

const found2 = 'INE002Z08143';
