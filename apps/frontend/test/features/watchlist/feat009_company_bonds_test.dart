@Tags(['feat009'])
library;

import 'dart:io';

import 'package:app/features/watchlist/domain/entities/bond_companies.dart';
import 'package:app/features/watchlist/domain/entities/company_bonds.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart' hide main;

final bonds = CompanyBonds.parse(
  '002A\t08534,9.05,20981017;08542,8.95,20971109;08567,,20971211;'
  '08690,8.7,;08708,7.47,20960916;07809,7.79,20931110;08716,7.9,20200101\n'
  '814O\t07667,12,20970313\n',
);

Finder isin(String of) => find.text(of);

void main() {
  late FakeEngine engine;

  setUp(() {
    engine = FakeEngine(
      (request) async => ok(answer(request.url.queryParameters['isin']!)),
    );
  });

  test('FEAT-009 TC86 soonest first, matured left out, typing narrows', () {
    List<String> of(String typed) => [
      for (final bond in bonds.startingWith(typed, DateTime(2026, 12, 24)))
        bond.isin,
    ];
    expect(of('INE002A'), [
      'INE002A07809',
      'INE002A08708',
      'INE002A08542',
      'INE002A08567',
      'INE002A08534',
      'INE002A08690',
    ]);
    expect(of('INE002A085'), ['INE002A08542', 'INE002A08567', 'INE002A08534']);
    expect(of('INE002A09'), isEmpty);
    expect(of('INE999Z'), isEmpty);
    final dayOf = CompanyBonds.parse('002A\t08716,7.9,20261224');
    expect(
      dayOf.startingWith('INE002A', DateTime(2026, 12, 24, 23)),
      hasLength(1),
    );
    expect(dayOf.startingWith('INE002A', DateTime(2026, 12, 25)), isEmpty);
  });

  test('FEAT-009 TC87 every bond of the list is a valid ISIN', () {
    String read(String name) => File('assets/data/$name').readAsStringSync();
    final companies = BondCompanies.parse(read('bond_companies.tsv'));
    final list = CompanyBonds.parse(read('company_bonds.tsv'));
    var count = 0;
    for (final code in companies.names.keys) {
      for (final bond in list.startingWith('INE$code', DateTime(2000))) {
        count++;
        if (!isValidIsin(bond.isin)) fail(bond.isin);
      }
    }
    expect(count, greaterThan(20000));
  });

  testWidgets('FEAT009 XC22 TC88 five bonds, then all, one tap fetches', (
    tester,
  ) async {
    await openAddForm(tester, engine, bonds: bonds);
    await tester.enterText(isinField, 'INE002');
    await tester.pump();
    expect(isin('INE002A07809'), findsNothing);
    await tester.enterText(isinField, 'INE002A');
    await tester.pump();
    expect(find.text('RELIANCE INDUSTRIES LIMITED · 6 bonds'), findsOne);
    expect(isin('INE002A07809'), findsOne);
    expect(find.text('7.79% · 10 Nov 2093'), findsOne);
    expect(find.text('11 Dec 2097'), findsOne);
    expect(isin('INE002A08690'), findsNothing);
    expect(isin('INE002A08716'), findsNothing);
    expect(find.text('Not in the list? Type the full ISIN.'), findsOne);
    await tester.ensureVisible(find.text('Show all 6'));
    await tester.tap(find.text('Show all 6'));
    await tester.pumpAndSettle();
    await tester.tap(find.byTooltip('Close'));
    await tester.pumpAndSettle();
    expect(isin('INE002A08690'), findsNothing);
    await tester.tap(find.text('Show all 6'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(isin('INE002A08690'));
    await tester.pumpAndSettle();
    await tester.tap(isin('INE002A08690'));
    await tester.pumpAndSettle();
    expect(engine.seen.single.url.queryParameters['isin'], 'INE002A08690');
    expect(find.text(foundLabel), findsOne);
    expect(find.text('Not in the list? Type the full ISIN.'), findsNothing);
  });

  testWidgets('FEAT009 XC22 TC89 one tap fills the ISIN and sends one lookup', (
    tester,
  ) async {
    await openAddForm(tester, engine, bonds: bonds);
    await tester.enterText(isinField, 'ine814o');
    await tester.pump();
    expect(find.text('NEOGROWTH CREDIT PRIVATE LIMITED · 1 bond'), findsOne);
    expect(find.textContaining('Show all'), findsNothing);
    await tester.tap(isin('INE814O07667'));
    await tester.pumpAndSettle();
    final field = tester.widget<EditableText>(find.byType(EditableText));
    expect(field.controller.text, 'INE814O07667');
    expect(engine.lookups, 1);
  });

  testWidgets('FEAT009 XC22 TC90 a bond outside the list is typed in full', (
    tester,
  ) async {
    await openAddForm(tester, engine, bonds: bonds);
    await tester.enterText(isinField, 'INE814O0757');
    await tester.pump();
    expect(find.text('NEOGROWTH CREDIT PRIVATE LIMITED'), findsOne);
    expect(isin('INE814O07667'), findsNothing);
    await fetchIsin(tester, 'INE814O07576');
    await tester.pumpAndSettle();
    expect(engine.seen.single.url.queryParameters['isin'], 'INE814O07576');
  });

  testWidgets('FEAT009 XC22 TC91 the list at 200 % on 320 dp', (tester) async {
    tester.view
      ..physicalSize = const Size(320, 640)
      ..devicePixelRatio = 1;
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.view.reset);
    addTearDown(tester.platformDispatcher.clearAllTestValues);
    await openAddForm(tester, engine, bonds: bonds);
    await tester.enterText(isinField, 'INE002A');
    await tester.pump();
    await tester.ensureVisible(find.text('Show all 6'));
    await tester.pumpAndSettle();
    await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    await tester.tap(find.text('Show all 6'));
    await tester.pumpAndSettle();
    await expectLater(tester, meetsGuideline(textContrastGuideline));
    expect(tester.takeException(), isNull);
  });

  testWidgets('FEAT009 XC22 TC92 a tap during a wait sends no lookup', (
    tester,
  ) async {
    engine.reply = (_) async => problem(429, 'rateLimited', wait: 5);
    await openAddForm(tester, engine, bonds: bonds);
    await fetchIsin(tester, found);
    await tester.enterText(isinField, 'INE814O');
    await tester.pump();
    await tester.tap(isin('INE814O07667'));
    await tester.pump();
    final field = tester.widget<EditableText>(find.byType(EditableText));
    expect(field.controller.text, 'INE814O07667');
    expect(engine.lookups, 1);
    await tester.pump(const Duration(seconds: 6));
  });

  testWidgets('FEAT009 XC22 TC94 the list of the app is read', (tester) async {
    await openAddForm(tester, engine, bonds: null);
    await tester.enterText(isinField, 'INE002A');
    await tester.pump();
    expect(find.textContaining('RELIANCE INDUSTRIES LIMITED'), findsOne);
  });
}
