// FEAT-242 XC-24: every company name has the blue of the ISIN (FE-D-52).
import 'dart:io';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_companies.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_company_bonds_test.dart' as list show bonds;
import 'feat009_fetch_test.dart'
    show FakeEngine, answer, fetchIsin, found, isinField, ok, openAddForm;
import 'feat009_large_letters_test.dart' show loadFonts;
import 'feat022_card_line_test.dart' show nameless, tall;
import 'feat022_ledger_test.dart' show fourBonds, infra, openLedger;
import 'feat034_details_test.dart' show dots, facts, saved;
import 'feat047_changes_test.dart' show changedBond;
import 'feat240_cases_test.dart' show contrast;
import 'feat242_own_values_test.dart' show openField, pencil, tapOn, typeOwn;
import 'feat243_wait_test.dart' show askToSave, save;
import 'feat245_share_test.dart' as sharing show bond, share;
import 'feat248_liquidity_test.dart' show liquid, more;
import 'watchlist_fake.dart';

/// The locked colours of company_name_colour.html.
const blue = Color(0xFF2A4A9C);
const blueSoft = Color(0xFFE7EDFB);

const infraName = 'Example Infra Limited';
const fetchedName = 'WELSPUN AUNTA-SIMARIA PROJECT PRIVATE LIMITED';
const reliance = 'RELIANCE INDUSTRIES LIMITED';
const long = 'Example Housing and Infrastructure Finance Limited';
const other = 'INE000X01234';
const rest = '. Remove it first, or add a bond of another company.';

/// A piece of a drawn text with the look that counts for it.
typedef Piece = ({
  String text,
  Color? color,
  FontWeight? weight,
  Color? behind,
});

List<Piece> piecesOf(Element paragraph) {
  final box = paragraph
      .findAncestorWidgetOfExactType<DecoratedBox>()
      ?.decoration;
  final under = box is BoxDecoration ? box.color : null;
  final pieces = <Piece>[];
  void walk(InlineSpan span, TextStyle above) {
    if (span is! TextSpan) return;
    final style = above.merge(span.style);
    if (span.text case final text? when text.isNotEmpty) {
      pieces.add((
        text: text,
        color: style.color,
        weight: style.fontWeight,
        behind: style.backgroundColor ?? under,
      ));
    }
    for (final part in span.children ?? const <InlineSpan>[]) {
      walk(part, style);
    }
  }

  walk((paragraph.widget as RichText).text, const TextStyle());
  return pieces;
}

bool isNamed(Piece piece) =>
    piece.color == blue &&
    piece.weight == FontWeight.w600 &&
    piece.behind == blueSoft;

List<List<Piece>> drawnWith(String name) => [
  for (final one in find.byType(RichText).evaluate())
    if (piecesOf(one) case final pieces
        when pieces.map((piece) => piece.text).join().contains(name))
      pieces,
];

/// The texts that name a company without its look. Orange stays where the
/// owner changed the name; [synced] is the line that shows a change.
List<String> plainNames(String name, {bool synced = false}) => [
  for (final pieces in drawnWith(name))
    if (!pieces.any((piece) => piece.text == name && isNamed(piece)) &&
        !pieces.every((piece) => piece.color == AppColor.warning) &&
        !(synced && pieces.every((piece) => piece.color == AppColor.isin)))
      pieces.map((piece) => piece.text).join(),
];

int named(String name) => drawnWith(name)
    .where((pieces) => pieces.any((one) => one.text == name && isNamed(one)))
    .length;

Finder get message => find.textContaining('Remove it first');

Future<void> openMessage(WidgetTester tester, String? company) async {
  await tester.pumpWidget(const SizedBox());
  await openAddForm(
    tester,
    FakeEngine((_) async => ok(answer(found))),
    watchlist: FakeWatchlist()
      ..outcomes = [CompanyWatched(isin: other, company: company)],
  );
  await fetchIsin(tester, found);
  await tester.pumpAndSettle();
  await tapOn(tester, save);
}

Future<void> openBond(WidgetTester tester, SavedBond bond) async {
  await openLedger(tester, fourBonds()..stored = {'b1': bond});
  await tapOn(tester, firstRow);
}

Future<void> openMenu(WidgetTester tester, String choice) async {
  await openBond(tester, saved);
  await tapOn(tester, dots);
  await tapOn(tester, find.text(choice));
}

Future<void> openShort(WidgetTester tester, String typed) async {
  await openAddForm(
    tester,
    FakeEngine((_) async => ok(answer(found))),
    bonds: list.bonds,
  );
  await tester.enterText(isinField, typed);
  await tester.pumpAndSettle();
}

void main() {
  setUpAll(loadFonts);

  test('FEAT242 XC24 TC103 the name can be read on every background', () {
    for (final behind in [
      blueSoft,
      AppColor.surface,
      AppColor.canvas,
      AppColor.raised,
      AppColor.errorSoft,
      AppColor.warningSoft,
    ]) {
      expect(contrast(blue, behind), greaterThanOrEqualTo(4.5));
    }
  });

  final hint = BondCompanies.parse(
    File('assets/data/bond_companies.tsv').readAsStringSync(),
  ).nameOf('INE0I5X07125')!;

  for (final (place, name, count, open)
      in <(String, String, int, Future<void> Function(WidgetTester))>[
        ('card and alert', infraName, 2, (t) => openLedger(t, fourBonds())),
        ('Details', infraName, 2, (t) => openBond(t, saved)),
        ('Edit target', infraName, 1, (t) => openMenu(t, 'Edit target')),
        ('Remove', infraName, 3, (t) => openMenu(t, 'Remove from Watchlist')),
        ('risk window', fetchedName, 2, askToSave),
        (
          'trades',
          fetchedName,
          2,
          (t) async {
            await openAddForm(
              t,
              FakeEngine((_) async => ok(answer(found))),
              watchlist: FakeWatchlist()..days = [liquid],
            );
            await fetchIsin(t, found);
            await t.pumpAndSettle();
            await tapOn(t, more);
          },
        ),
        (
          'share picture',
          infraName,
          3,
          (t) async {
            final bonds = fourBonds()..stored = {'b1': sharing.bond()};
            await openLedger(t, bonds);
            await tapOn(t, sharing.share);
          },
        ),
        ('ISIN hint', hint, 1, (t) => openShort(t, 'INE015X07125')),
        ('under the ISIN', reliance, 1, (t) => openShort(t, 'INE002A')),
        (
          'list of all bonds',
          reliance,
          2,
          (t) async {
            await openShort(t, 'INE002A');
            await tapOn(t, find.text('Show all 6'));
          },
        ),
        (
          'message',
          'Example Finance Limited',
          1,
          (t) => openMessage(t, 'Example Finance Limited'),
        ),
      ]) {
    testWidgets('FEAT242 XC24 TC104 the name has its colour: $place', (
      tester,
    ) async {
      tall(tester);
      await open(tester);
      expect(plainNames(name), isEmpty);
      expect(named(name), count);
      await tester.pumpWidget(const SizedBox());
    });
  }

  testWidgets('FEAT242 XC24 TC105 a name without its look is found', (
    tester,
  ) async {
    for (final (style, isPlain) in const [
      (TextStyle(color: AppColor.ink), true),
      (TextStyle(color: blue, fontWeight: FontWeight.w600), true),
      (TextStyle(color: blue, backgroundColor: blueSoft), true),
      (
        TextStyle(
          color: blue,
          fontWeight: FontWeight.w600,
          backgroundColor: blueSoft,
        ),
        false,
      ),
    ]) {
      await tester.pumpWidget(MaterialApp(home: Text(infraName, style: style)));
      expect(plainNames(infraName), isPlain ? hasLength(1) : isEmpty);
    }
  });

  for (final name in const [
    'Example Finance Limited',
    'A.B. Finance (India) Co. Ltd.',
    r'[Fin]* $1 + \d? Limited',
    'bond',
  ]) {
    testWidgets('FEAT242 XC24 TC106 only the name in the message: $name', (
      tester,
    ) async {
      tall(tester);
      await openMessage(tester, name);
      final pieces = piecesOf(
        find
            .descendant(of: message, matching: find.byType(RichText))
            .evaluate()
            .single,
      );
      expect(pieces.map((piece) => piece.text), [name, rest]);
      expect(isNamed(pieces.first), isTrue);
      expect(pieces.last.color, AppColor.error);
      expect(pieces.last.weight, FontWeight.w400);
      expect(find.text(other), findsOne, reason: 'the ISIN keeps its place');
      expect(
        find.byWidgetPredicate(
          (part) =>
              part is Semantics &&
              (part.properties.label ?? '').endsWith('. $name$rest'),
        ),
        findsOne,
        reason: 'the spoken text',
      );
    });
  }

  testWidgets('FEAT242 XC24 TC107 the other looks stay', (tester) async {
    tall(tester);
    await openMessage(tester, null);
    final pieces = piecesOf(
      find
          .descendant(of: message, matching: find.byType(RichText))
          .evaluate()
          .single,
    );
    expect(pieces.map((piece) => piece.text), [other, rest]);
    expect(pieces.first.color, AppColor.isin);
    expect(pieces.first.behind, AppColor.isinSoft);

    await typeOwn(tester, 'Company Name', 'Own Finance Limited');
    for (final name in ['Own Finance Limited', fetchedName]) {
      final own = drawnWith(name).single;
      expect(own.map((piece) => piece.color), everyElement(AppColor.warning));
    }
    await tapOn(tester, pencil('Company Name'));
    expect(tester.widget<EditableText>(openField).style.color, isNot(blue));

    await tester.pumpWidget(const SizedBox());
    await openBond(
      tester,
      changedBond(
        old: const BondFacts(isin: 'INE000Y05678', company: 'Old Name Limited'),
      ),
    );
    final synced = drawnWith('Old Name Limited').single;
    expect(synced.map((piece) => piece.color), everyElement(AppColor.isin));
    expect(plainNames(infraName, synced: true), isEmpty);

    await tester.pumpWidget(const SizedBox());
    await openLedger(
      tester,
      FakeWatchlist()
        ..pages = [
          const LedgerPage(rows: [nameless], watching: 1),
        ],
    );
    expect(drawnWith('Company name missing').single.single.color, AppColor.ink);
  });

  for (final width in [360.0, 412.0]) {
    testWidgets('FEAT242 XC24 TC108 a long name at 200 %, $width dp', (
      tester,
    ) async {
      tall(tester, width: width);
      tester.platformDispatcher.textScaleFactorTestValue = 2;
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      void expectWhole() {
        expect(tester.takeException(), isNull);
        expect(plainNames(long), isEmpty);
        final names = find.byWidgetPredicate(
          (part) => part is RichText && part.text.toPlainText().contains(long),
        );
        expect(names, findsWidgets);
        for (final one in names.evaluate()) {
          final drawn = tester.getRect(find.byWidget(one.widget));
          expect(drawn.left, greaterThanOrEqualTo(0));
          expect(drawn.right, lessThanOrEqualTo(width));
          expect(drawn.height, greaterThan(60), reason: 'more than one line');
        }
      }

      final bond = WatchedBond(
        id: infra.id,
        isin: infra.isin,
        companyKey: infra.companyKey,
        company: long,
        tier: infra.tier,
        hasNews: true,
      );
      await openLedger(
        tester,
        FakeWatchlist()
          ..pages = [
            LedgerPage(rows: [bond], watching: 1),
          ]
          ..stored = {
            'b1': SavedBond(
              id: 'b1',
              site: BondFacts(isin: facts.isin, company: long),
            ),
          },
      );
      expectWhole();
      await tapOn(tester, firstRow);
      expectWhole();
      await openMessage(tester, long);
      expectWhole();
    });
  }
}
