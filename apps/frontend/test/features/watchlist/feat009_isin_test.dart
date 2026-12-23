import 'package:app/features/watchlist/domain/usecases/isin.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('spaces go and letters become capitals', () {
    expect(cleanIsin(' ine 002z08143\n'), 'INE002Z08143');
  });

  test('TC47 real numbers pass, one wrong sign does not', () {
    for (final isin in [
      'INE002Z08143',
      'INE601U07236',
      'INE721A07NU1',
      'INE000A00006',
      'IN0020200294',
      'IN0020120047',
      'IN1020160405',
    ]) {
      expect(isValidIsin(isin), isTrue, reason: isin);
      final last = int.parse(isin[11]);
      for (var other = 0; other < 10; other++) {
        final changed = '${isin.substring(0, 11)}$other';
        expect(isValidIsin(changed), other == last, reason: changed);
      }
    }
  });

  test('a wrong form never passes', () {
    for (final isin in [
      '',
      'INE002Z0814',
      'ine002z08143',
      '1NE002Z08143',
      'US0378331005',
    ]) {
      expect(isValidIsin(isin), isFalse, reason: isin);
    }
  });

  test('FEAT-009 TC59 no part of a real ISIN is marked wrong', () {
    for (final isin in [
      'INE002Z08143',
      'INE721A07NU1',
      'IN0020200294',
      'IN1020160405',
      'INF789F01XA0',
      ' ine 002z08143 ',
    ]) {
      for (var length = 0; length <= isin.length; length++) {
        expect(firstSlip(isin.substring(0, length)), isNull, reason: isin);
      }
    }
    expect(firstSlip(' iM'), (
      rule: IsinRule.country,
      place: 2,
      from: 2,
      to: 3,
    ));
  });

  test('FEAT-009 TC64 letters of other alphabets never pass', () {
    for (final typed in [
      'INE01\u017FX07125',
      'INE0\u01315X07125',
      'INE0І5X07125',
    ]) {
      expect(isValidIsin(cleanIsin(typed)), isFalse, reason: typed);
      expect(firstSlip(typed)?.rule, IsinRule.sign, reason: typed);
    }
    expect(firstSlip('\u0131NE')?.rule, IsinRule.country);
  });

  test('FEAT-009 TC65 places 4 to 11 take every letter and number', () {
    for (var place = 4; place < 12; place++) {
      for (final sign in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'.split('')) {
        final typed = 'INE00000000'.replaceRange(place - 1, place, sign);
        expect(firstSlip(typed), isNull, reason: typed);
      }
    }
  });
}
