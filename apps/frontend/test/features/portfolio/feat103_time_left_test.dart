import 'package:app/features/portfolio/domain/usecases/time_left.dart';
import 'package:flutter_test/flutter_test.dart';

import 'portfolio_examples.dart';

void main() {
  test('FEAT088 TC41 FEAT103 full months and days until the end', () {
    expect(timeLeft(DateTime.utc(2028, 10, 15), today), (
      months: 21,
      days: 655,
    ));
    expect(timeLeft(DateTime.utc(2027, 2, 20), today), (months: 1, days: 52));
    expect(timeLeft(DateTime.utc(2027, 1, 30), today), (months: 1, days: 31));
    expect(timeLeft(DateTime.utc(2027, 1, 29), today), (months: 0, days: 30));
    expect(timeLeft(DateTime.utc(2026, 11, 10), today), (months: 0, days: 0));
  });
}
