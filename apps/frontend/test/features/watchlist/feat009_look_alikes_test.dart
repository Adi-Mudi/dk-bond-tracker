import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:app/features/watchlist/domain/usecases/look_alikes.dart';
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
          final found = lookAlikes(typed);
          slips++;
          expect(found.map((h) => h.isin), contains(right), reason: typed);
          expect(found.length, lessThan(6), reason: typed);
          expect(found.every((h) => isValidIsin(h.isin)), isTrue);
        }
      }
    }
    expect(slips, greaterThan(20));
  });

  test('FEAT-009 TC54 the letter I comes first, with its place', () {
    expect(lookAlikes('INE015X07125').first, (
      isin: 'INE0I5X07125',
      place: 5,
      typed: '1',
      meant: 'I',
    ));
    expect(lookAlikes(''), isEmpty);
    expect(lookAlikes('INE601U0723'), isEmpty);
  });
}
