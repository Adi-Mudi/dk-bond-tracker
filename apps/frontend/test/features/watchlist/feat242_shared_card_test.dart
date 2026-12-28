import 'dart:io';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/presentation/widgets/add_bond_form.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_sources.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_cards.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_empty.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/features/watchlist/presentation/widgets/problem_strip.dart';
import 'package:app/features/watchlist/presentation/widgets/saved_groups.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart'
    show FakeEngine, answer, found, ok, openAddForm;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat022_card_line_test.dart' show line, lineOf, tall;
import 'feat022_ledger_test.dart' show fourBonds, infra, openLedger, power;
import 'feat240_cases_test.dart' show contrast;
import 'feat242_own_values_test.dart' show tapOn;
import 'feat250_sources_test.dart' show site;
import 'watchlist_fake.dart';

final cards = find.byType(AppCard);

FakeWatchlist twoBonds({int lowered = 0}) => FakeWatchlist()
  ..pages = [
    LedgerPage(rows: [infra, power], watching: 2, lowered: lowered),
  ]
  ..stored = {'b1': SavedBond(id: 'b1', site: site)};

/// Ends the app first, so that nothing of the page before stays.
Future<void> openList(WidgetTester tester, FakeWatchlist bonds) async {
  await tester.pumpWidget(const SizedBox());
  await openLedger(tester, bonds);
}

Future<void> openDetails(WidgetTester tester) async {
  await openList(tester, twoBonds());
  await tapOn(tester, firstRow);
}

Future<void> openForm(WidgetTester tester) async {
  await tester.pumpWidget(const SizedBox());
  await openAddForm(
    tester,
    FakeEngine((_) async => ok(answer(found))),
    watchlist: FakeWatchlist(),
  );
}

Finder cardOf(Finder inside) =>
    find.ancestor(of: inside, matching: cards).first;

CardTone toneOf(WidgetTester tester, Finder card) =>
    tester.widget<AppCard>(card).tone;

/// Boxes with a line that stand on the page and not in the shared card.
/// Notes keep their own look (FE-D-39).
List<String> looseBoxes(WidgetTester tester) => [
  for (final box
      in find
          .descendant(
            of: find.byType(Scrollable),
            matching: find.byType(DecoratedBox),
          )
          .evaluate())
    if ((box.widget as DecoratedBox).decoration case BoxDecoration(border: _?)
        when box.size!.width >= 100 && !_isInside(box))
      '${box.size} ${box.widget}',
];

bool _isInside(Element box) =>
    box.findAncestorWidgetOfExactType<AppCard>() != null ||
    box.findAncestorWidgetOfExactType<MessageBox>() != null;

void main() {
  testWidgets('FEAT242 XC17 TC58 the numbers have the line of the cards', (
    tester,
  ) async {
    tall(tester);
    await openList(tester, twoBonds());
    final (watching, alerts) = (
      cardOf(find.text('WATCHING')),
      cardOf(find.text('ALERTS')),
    );
    expect(lineOf(tester, watching), line(AppColor.cardLine));
    expect(lineOf(tester, alerts), line(AppColor.cardLine));
    await openList(tester, twoBonds(lowered: 1));
    expect(lineOf(tester, watching), line(AppColor.cardLine));
    expect(lineOf(tester, alerts), line(AppColor.error));
    expect(toneOf(tester, alerts), CardTone.danger, reason: 'no thick edge');
  });

  testWidgets('FEAT242 XC17 TC59 the red boxes have line and thick edge', (
    tester,
  ) async {
    tall(tester);
    await openList(tester, fourBonds());
    final alert = cardOf(find.text('See details'));
    expect(
      find.ancestor(of: alert, matching: find.byType(AlertCard)),
      findsOne,
    );
    expect(lineOf(tester, alert), line(AppColor.error));
    expect(toneOf(tester, alert), CardTone.dangerWithEdge);

    await openList(tester, fourBonds()..broken = true);
    final problem = find.descendant(
      of: find.byType(ProblemStrip),
      matching: cards,
    );
    expect(lineOf(tester, problem), line(AppColor.error));
    expect(toneOf(tester, problem), CardTone.dangerWithEdge);
    final inner = find.descendant(of: problem, matching: find.byType(RedTitle));
    expect(
      tester.getTopLeft(inner) - tester.getTopLeft(problem),
      const Offset(17, 12),
      reason: 'the words stand where they stood before',
    );
  });

  testWidgets('FEAT242 XC17 TC60 every card of Details', (tester) async {
    tall(tester);
    await openDetails(tester);
    expect(cards, findsNWidgets(5));
    for (final (at, inside) in [
      'A. IDENTITY',
      'B. FINANCIAL ECONOMICS',
      'C. STRUCTURE & TERMS',
      'D. TARGET PARAMETERS',
      'Coming soon',
    ].indexed) {
      expect(
        find.descendant(of: cards.at(at), matching: find.text(inside)),
        findsOne,
        reason: inside,
      );
      expect(lineOf(tester, cards.at(at)), line(AppColor.cardLine));
      if (at > 0) {
        final above = tester.getRect(cards.at(at - 1));
        expect(tester.getRect(cards.at(at)).top - above.bottom, 24);
      }
    }
    expect(
      find.descendant(of: cards.at(2), matching: find.byType(FactSourcesLine)),
      findsOne,
      reason: 'the websites stand at the end of group C, as on the board',
    );
  });

  testWidgets('FEAT242 XC17 TC61 the cards of the Add form', (tester) async {
    tall(tester);
    await openForm(tester);
    final form = find.descendant(of: find.byType(AddBondForm), matching: cards);
    expect(form, findsNWidgets(5));
    expect(lineOf(tester, form.first), line(AppColor.cardLine));
  });

  test('FEAT242 XC17 TC62 no page draws an outer card itself', () {
    final own = RegExp(
      r'AppColor\.cardLine|\bCard\(|\bCard\.(filled|outlined)\(',
    );
    final wrong = <String>[];
    for (final file in Directory('lib/features').listSync(recursive: true)) {
      if (file is! File || !file.path.endsWith('.dart')) continue;
      final text = file.readAsStringSync();
      if (own.hasMatch(text)) wrong.add(file.path);
      for (final drawn in RegExp(
        r'BoxDecoration\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)',
      ).allMatches(text)) {
        final box = drawn[0]!;
        final corners =
            box.contains('AppRadius.card') ||
            RegExp(r'circular\((1[2-9]|[2-9]\d)').hasMatch(box) ||
            box.contains('AppRadius.sheet') && box.contains('AppColor.surface');
        if (box.contains('border:') && corners) wrong.add(file.path);
      }
    }
    expect(wrong, isEmpty, reason: 'use AppCard of core/widgets (FE-D-39)');
  });

  testWidgets('FEAT242 XC17 TC63 each box of a page stands in the card', (
    tester,
  ) async {
    tall(tester);
    await openList(tester, fourBonds());
    expect(find.byType(CompanyCard), findsNWidgets(3));
    expect(looseBoxes(tester), isEmpty);
    await openDetails(tester);
    expect(find.byType(SavedGroups), findsOne);
    expect(looseBoxes(tester), isEmpty);
    await openForm(tester);
    expect(find.text('Quick ISIN Lookup'), findsOne);
    expect(looseBoxes(tester), isEmpty);
    await tester.pumpWidget(
      const MaterialApp(
        home: SingleChildScrollView(
          child: DecoratedBox(
            decoration: BoxDecoration(
              border: Border.fromBorderSide(BorderSide()),
            ),
            child: SizedBox(width: 300, height: 50),
          ),
        ),
      ),
    );
    expect(looseBoxes(tester), hasLength(1), reason: 'the check can see one');
  });

  test('FEAT242 XC17 TC64 the red line can be seen on the red boxes', () {
    expect(
      contrast(AppColor.error, AppColor.errorSoft),
      greaterThanOrEqualTo(3),
    );
  });

  group('real fonts', () {
    setUpAll(loadFonts);
    testWidgets('FEAT242 XC17 TC65 320 dp and letters at 200 percent', (
      tester,
    ) async {
      tall(tester, width: 320);
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await openList(tester, fourBonds());
      expect(tester.takeException(), isNull);
      await openList(tester, fourBonds()..broken = true);
      expect(tester.takeException(), isNull);
      await openDetails(tester);
      expect(cards, findsNWidgets(5));
      expect(find.byType(LoadingCards), findsNothing);
      expect(tester.takeException(), isNull);
      await openForm(tester);
      expect(tester.takeException(), isNull);
    });
  });
}
