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
      'US0378331005',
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
    for (final isin in ['', 'INE002Z0814', 'ine002z08143', '1NE002Z08143']) {
      expect(isValidIsin(isin), isFalse, reason: isin);
    }
  });
}
