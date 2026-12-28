import 'dart:convert';

import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/fact_source.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_sources.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart' show FakeEngine, answer, found, siteFacts;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat022_ledger_test.dart' show fourBonds, openLedger;
import 'feat022_watchlist_store_test.dart' show bond, reply, unchanged;
import 'feat242_own_values_test.dart' show tapOn;
import 'watchlist_fake.dart';

final day = DateTime.utc(2026, 12, 27);
final site = BondFacts(
  isin: 'INE000Y05678',
  company: 'Example Infra Limited',
  rating: 'AA-',
  agency: const Agency('care'),
  couponPercent: 9.1,
  maturityDate: DateTime.utc(2030, 3, 30),
  secured: false,
  liquidity: const Liquidity(daysKnown: 30),
  sources: FactSources(
    fetchedOn: day,
    facts: {
      Fact.company: FactSource('nsdl', day),
      Fact.rating: FactSource('nse', day),
      Fact.coupon: FactSource('nsdl', day),
      Fact.maturityDate: FactSource('nsdl', day),
      Fact.secured: FactSource('goldenpi', DateTime.utc(2026, 12, 12)),
    },
    ratings: [
      (const Agency('care'), FactSource('nse', day)),
      (const Agency('icra'), FactSource('indiabonds', day)),
    ],
  ),
);

void main() {
  Future<void> open(WidgetTester tester, {Finder? by}) async {
    final list = fourBonds()
      ..stored = {
        'b1': SavedBond(
          id: 'b1',
          site: site,
          own: OwnValues.none.put(Fact.maturityDate, (
            day: DateTime.utc(2030, 3, 31),
          )),
        ),
      };
    await openLedger(tester, list);
    await tapOn(tester, by ?? firstRow);
  }

  final more = find.descendant(
    of: find.byType(FactSourcesLine),
    matching: find.text('More'),
  );

  testWidgets('FEAT250 AC1 TC31 each fact with its website and day', (
    tester,
  ) async {
    await open(tester);
    expect(find.text('Where the facts come from'), findsOne);
    expect(find.text('4 websites · last fetched 27 Dec 2026'), findsOne);
    await tapOn(tester, more);
    Finder said(String text) =>
        find.descendant(of: find.byType(Dialog), matching: find.text(text));
    expect(said('Last fetched: 27 Dec 2026'), findsOne);
    expect(said('NSDL'), findsNWidgets(2), reason: 'company and coupon');
    expect(said('Rating · CARE'), findsOne);
    expect(said('Rating · ICRA'), findsOne);
    expect(said('India Bonds'), findsOne);
    expect(said('You typed this'), findsOne);
    expect(said('NSDL: 30 Mar 2030'), findsOne);
    expect(said('older, from 12 Dec 2026'), findsOne);
    expect(said('Liquidity'), findsOne);
  });

  testWidgets('FEAT250 XC2 TC35 no website is known: no line', (tester) async {
    final list = fourBonds()
      ..stored = {
        'b1': SavedBond(
          id: 'b1',
          site: BondFacts(
            isin: found,
            sources: FactSources(fetchedOn: day),
          ),
        ),
      };
    await openLedger(tester, list);
    await tapOn(tester, firstRow);
    expect(find.text('Where the facts come from'), findsNothing);
  });

  testWidgets('FEAT250 AC2 TC32 what comes later stands in one card', (
    tester,
  ) async {
    await open(tester);
    for (final text in [
      'Coming soon',
      'Interest you will get',
      'Compare brokers',
      'Coupon can change',
    ]) {
      expect(find.text(text), findsOne, reason: text);
    }
  });

  test('FEAT250 AC1 TC33 the answer of the engine is understood', () async {
    final facts = {
      ...answer(found),
      'factSources': {
        for (final fact in siteFacts) fact: null,
        'company': 'indiaRatings',
      },
      'factDays': {
        for (final fact in siteFacts) fact: null,
        'company': '2026-12-24',
      },
      'earlyEnd': {'from': '2028-06-20'},
      'paidLast': 'perpetual',
    };
    final engine = FakeEngine(
      (_) async => reply({
        'bond': bond(),
        'facts': jsonDecode(jsonEncode(facts)),
        'before': unchanged,
        'brokers': [
          {'broker': 'Grip', 'expectedYieldPercent': 9.75},
          {'broker': null, 'expectedYieldPercent': null},
        ],
      }),
    );
    final saved = await WatchlistStore(
      engine.api(),
      pause: (_) async {},
    ).bond('b1');
    final source = saved.site.sources.facts[Fact.company]!;
    expect(websiteName(source.website), 'India Ratings');
    expect(saved.site.sources.websites, 1);
    expect(saved.site.sources.fetchedOn, DateTime.utc(2026, 12, 24));
    expect(saved.site.sources.isOlder(source), isFalse);
    expect(saved.site.earlyEnd!.from!.year, 2028);
    expect(saved.site.paidLast, PaidLast.perpetual);
    expect(saved.brokers.first.broker, 'Grip');
    expect(saved.brokers, hasLength(2));
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets('FEAT250 XC1 TC34 320 dp and letters at 200 percent', (
      tester,
    ) async {
      tester.view.physicalSize = const Size(320, 700);
      tester.view.devicePixelRatio = 1;
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.view.reset);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await open(tester, by: find.text('See details'));
      await tapOn(tester, more);
      expect(tester.takeException(), isNull);
    });
  });
}
