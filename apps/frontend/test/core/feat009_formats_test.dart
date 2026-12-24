import 'package:app/core/utils/formats.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('rupees have Indian grouping, paise only when there are any', () {
    expect(rupees(0), '₹\u00a00');
    expect(rupees(100000), '₹\u00a01,000');
    expect(rupees(10000000), '₹\u00a01,00,000');
    expect(rupees(1234567850), '₹\u00a01,23,45,678.50');
  });

  test('a percent has two to four places', () {
    expect([9.5, 9.125, 10.0, 7.3333].map(percent), [
      '9.50',
      '9.125',
      '10.00',
      '7.3333',
    ]);
  });

  test('a day is DD Mon YYYY', () {
    expect(dayWords(DateTime(2028, 9, 5)), '05 Sep 2028');
  });
}
