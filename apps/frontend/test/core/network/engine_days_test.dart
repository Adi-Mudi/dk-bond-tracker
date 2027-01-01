// traces: FEAT-088
import 'package:app/core/network/all_pages.dart';
import 'package:app/core/utils/engine_days.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('FEAT088 TC4 a day and a month there and back', () {
    expect(dayFrom('2026-12-15'), DateTime.utc(2026, 12, 15));
    expect(monthFrom('2027-01'), DateTime.utc(2027));
    expect(dayText(DateTime.utc(2027, 1, 5)), '2027-01-05');
    expect(monthText(DateTime.utc(2027, 1, 5)), '2027-01');
    expect(dayOrNull(null), isNull);
  });

  test('FEAT088 TC4 the day in India', () {
    expect(indiaDayAt('2026-12-28T18:29:59Z'), DateTime.utc(2026, 12, 28));
    expect(indiaDayAt('2026-12-28T18:30:00Z'), DateTime.utc(2026, 12, 29));
    expect(indiaDayAt(null), isNull);
    expect(indiaDayAt('no day'), isNull);
  });

  test('FEAT088 TC2 the same cursor twice ends the reading', () async {
    var asked = 0;
    final all = await allPages<int>((cursor) async {
      asked++;
      return (items: [asked], next: 'x');
    });
    expect(all, [1, 2]);
  });
}
