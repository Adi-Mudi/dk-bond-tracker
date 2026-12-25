import 'dart:io';

import 'package:app/features/watchlist/domain/entities/bond_companies.dart';
import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/domain/usecases/isin_fixes.dart';
import 'package:flutter_test/flutter_test.dart';

const pairs = {
  '1': 'IL',
  'I': '1L',
  'L': '1I',
  '0': 'O',
  'O': '0',
  '5': 'S',
  'S': '5',
  '8': 'B',
  'B': '8',
  '2': 'Z',
  'Z': '2',
  '6': 'G',
  'G': '6',
};

final companies = BondCompanies.parse(
  File('assets/data/bond_companies.tsv').readAsStringSync(),
);

List<String> fixes(String typed) => [
  for (final fix in isinFixes(typed, companies)) fix.isin,
];

void main() {
  test('FEAT-009 TC53 the right ISIN is always among the look-alikes', () {
    var slips = 0;
    for (final right in [
      'INE0I5X07125',
      'INE002Z08143',
      'INE601U07236',
      'INE721A07NU1',
      'INE615R07125',
      'IN0020200294',
    ]) {
      for (var at = 2; at < 12; at++) {
        for (final wrong in (pairs[right[at]] ?? '').split('')) {
          if (wrong.isEmpty) continue;
          final typed = right.replaceRange(at, at + 1, wrong);
          final found = isinFixes(typed, companies);
          slips++;
          expect(found.map((h) => h.isin), contains(right), reason: typed);
          expect(found.length, lessThan(5), reason: typed);
          expect(found.every((h) => isValidIsin(h.isin)), isTrue);
        }
      }
    }
    expect(slips, greaterThan(20));
  });

  test('FEAT-009 TC54 the letter I is offered, with its place', () {
    final fix = isinFixes('INE015X07125', companies).single;
    expect(fix.isin, 'INE0I5X07125');
    expect(fix.kind, FixKind.lookAlike);
    expect(fix.changes, [(place: 5, typed: '1', meant: 'I')]);
    expect(fixes(''), isEmpty);
    expect(fixes('INE601U0723'), isEmpty);
  });

  test('FEAT-009 TC66 two neighbours that were swapped', () {
    for (final (typed, right, places) in [
      ('INE841O07667', 'INE814O07667', [5, 6]),
      ('INE530B07620', 'INE530B07260', [10, 11]),
      ('INE848E07562', 'INE848E07526', [11, 12]),
    ]) {
      final fix = isinFixes(
        typed,
        companies,
      ).firstWhere((fix) => fix.isin == right);
      expect(fix.kind, FixKind.swapped);
      expect([for (final change in fix.changes) change.place], places);
    }
  });

  test('FEAT-009 TC67 two look-alikes at once', () {
    final fix = isinFixes('INE8I4007667', companies).single;
    expect(fix.isin, 'INE814O07667');
    expect(fix.changes, [
      (place: 5, typed: 'I', meant: '1'),
      (place: 7, typed: '0', meant: 'O'),
    ]);
  });

  test('FEAT-009 TC68 one character too many', () {
    for (var at = 3; at < 12; at++) {
      final typed = 'INE601U07236'.replaceRange(at, at, 'X');
      expect(fixes(typed), contains('INE601U07236'), reason: typed);
      expect(isinFixes(typed, companies).first.kind, FixKind.extra);
    }
  });

  test('FEAT-009 TC69 one character missing: at most 3 guesses, or none', () {
    var offered = 0;
    for (final right in ['INE0I5X07125', 'INE601U07236', 'INE814O07667']) {
      for (var at = 2; at < 12; at++) {
        final typed = right.replaceRange(at, at + 1, '');
        final found = missingFixes(typed, companies);
        expect(found.length, lessThan(4), reason: typed);
        if (found.isEmpty) continue;
        offered++;
        expect(found.map((fix) => fix.isin), contains(right), reason: typed);
      }
    }
    expect(offered, greaterThan(10));
    expect(missingFixes('INE601U072', companies), isEmpty);
    expect(missingFixes('INE601U072\u{1F600}', companies), isEmpty);
  });

  test('FEAT-009 TC70 the one ISIN inside a text', () {
    for (final text in [
      'ISIN: INE601U08093',
      'NTPC INE733E07JF7 8.48%',
      'ine-601u-08093 / bond',
    ]) {
      final fix = isinFixes(cleanIsin(text), companies).single;
      expect(fix.kind, FixKind.inText, reason: text);
      expect(slipToShow(text)?.rule, anyOf(isNull, IsinRule.length));
    }
    expect(fixes('INE601U08093,INE733E07JF7'), isEmpty);
    expect(slipToShow('NTPC 8.48%')?.place, 1);
  });

  test('FEAT-009 TC71 the letter O of a government bond', () {
    expect(fixes('INO020240019'), ['IN0020240019']);
    expect(fixes('IN1040A08AB1'), isEmpty);
    expect(firstSlip('INO')?.rule, IsinRule.issuerType);
  });

  test('FEAT-009 TC72 no made-up ISIN for an unknown company', () {
    expect(fixes('INE0IY766799'), isEmpty);
  });

  test('FEAT-009 TC85 a right ISIN of a known company gets no other', () {
    for (final isin in ['INE0I5X07125', 'INE601U07236', 'INE814O07667']) {
      expect(fixes(isin), isEmpty, reason: isin);
    }
    expect(fixes('INE814007667'), ['INE814O07667']);
  });

  test('FEAT-009 TC73 without the list the look-alikes still work', () {
    expect(
      isinFixes('INE015X07125', BondCompanies.none).map((fix) => fix.isin),
      contains('INE0I5X07125'),
    );
    expect(BondCompanies.none.nameOf('INE0I5X07125'), isNull);
  });
}
