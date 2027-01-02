// traces: FEAT-033
// The rules of the boxes and of the old payouts, without a page.
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/usecases/money_slip.dart';
import 'package:app/features/watchlist/domain/usecases/move_checks.dart';
import 'package:app/features/watchlist/domain/usecases/payout_lines.dart';
import 'package:app/features/watchlist/domain/usecases/quantity_slip.dart';
import 'package:flutter_test/flutter_test.dart';

final today = DateTime.utc(2026, 12, 30);

OldPayout payout({
  int number = 2,
  String month = '2026-11',
  int gross = 79167,
  int net = 71250,
  int principal = 0,
}) => OldPayout(
  number: number,
  month: month,
  on: DateTime.parse('$month-15T00:00:00Z'),
  grossMinor: gross,
  netMinor: net,
  principalMinor: principal,
);

/// The principal of 100 units of Example Finance.
const principal = 10000000;

void main() {
  test('FEAT033 TC3 the quantity is a whole number from 1 to 1 crore', () {
    expect(quantitySlip('1'), isNull);
    expect(quantitySlip('1,00,00,000'), isNull);
    expect(quantitySlip('0'), QuantitySlip.outOfRange);
    expect(quantitySlip('1,00,00,001'), QuantitySlip.outOfRange);
    expect(quantitySlip('2.5'), QuantitySlip.notWhole);
  });

  test('FEAT033 TC4 the amount is more than 0 with at most 2 decimals', () {
    expect(moneySlip('abc'), MoneySlip.notNumber);
    expect(moneySlip('0'), MoneySlip.notAboveZero);
    expect(moneySlip('1,500.505'), MoneySlip.tooManyDecimals);
    expect(moneySlip('1,500.50'), isNull);
  });

  test('FEAT033 TC5 what goes above the maximum', () {
    bool above(String typed) => aboveMaximum(typed, 10500000);
    expect(above('1,05,000'), isFalse);
    expect(above('1,05,000.00'), isFalse);
    expect(above('1,05,001'), isTrue);
    expect(above('105000.01'), isTrue);
    expect(above('105000.001'), isTrue);
    expect(above('abc'), isFalse);
    expect(above('-105001'), isFalse);
    expect(above(''), isFalse);
    expect(above('99999999999999999999999999'), isTrue);
  });

  test('FEAT033 TC6 a purchase of today is taken, one of tomorrow is not', () {
    DaySlip? slip(DateTime day) =>
        purchaseDaySlip(day, today: today, end: DateTime.utc(2029, 3, 31));
    expect(slip(today), isNull);
    expect(slip(DateTime.utc(2026, 12, 31)), DaySlip.inFuture);
    expect(slip(DateTime.utc(1990)), isNull);
    expect(slip(DateTime.utc(1989, 12, 31)), isNotNull);
    expect(
      slip(DateTime.utc(1989, 12, 31)),
      isNot(anyOf(DaySlip.inFuture, DaySlip.afterEnd)),
    );
  });

  test('FEAT033 TC7 the day stands before the end of the bond', () {
    final end = DateTime.utc(2026, 11, 30);
    DaySlip? slip(DateTime day) => purchaseDaySlip(day, today: today, end: end);
    expect(slip(DateTime.utc(2026, 11, 29)), isNull);
    expect(slip(end), DaySlip.afterEnd);
    expect(purchaseDaySlip(end, today: today, end: null), isNull);
  });

  test('FEAT033 TC16 the credit day is a number from 1 to 31', () {
    for (final wrong in [
      '0',
      '32',
      'x',
      '1.5',
      '-3',
      '999999999999999999999',
    ]) {
      expect(creditDayWrong(wrong), isTrue, reason: wrong);
      expect(typedCreditDay(wrong), isNull, reason: wrong);
    }
    for (final right in ['1', '31', ' 20 ']) {
      expect(creditDayWrong(right), isFalse, reason: right);
    }
    expect(typedCreditDay('20'), 20);
    expect(creditDayWrong(''), isFalse);
    expect(typedCreditDay(''), isNull);
  });

  test('FEAT033 TC28 TC31 what an old payout is made of', () {
    PayoutFit? fit(int amount, OldPayout plan) =>
        fitOf(amount, plan, principal);
    final month = payout();
    expect(fit(71250, month), (kind: PayoutKind.netInterest, tds: true));
    expect(fit(70000, month), (kind: PayoutKind.netInterest, tds: true));
    expect(fit(79167, month), (kind: PayoutKind.grossInterest, tds: false));
    expect(fit(principal + 71250, month), (
      kind: PayoutKind.interestAndPrincipal,
      tds: true,
    ));
    expect(fit(principal + 79167, month), (
      kind: PayoutKind.interestAndPrincipal,
      tds: false,
    ), reason: 'the gross interest and all of the principal');
    expect(fit(principal, month), (kind: PayoutKind.principal, tds: false));
    expect(
      fit(principal + 50, month),
      isNull,
      reason: 'more principal than the bond has',
    );

    final last = payout(gross: 90000, net: 1081000, principal: 1000000);
    PayoutFit? ending(int amount) => fitOf(amount, last, 1000000);
    expect(ending(1081000), (kind: PayoutKind.maturity, tds: true));
    expect(ending(1090000), (kind: PayoutKind.maturity, tds: false));
    expect(ending(1000000), (kind: PayoutKind.maturity, tds: true));
    expect(ending(81000), (kind: PayoutKind.netInterest, tds: true));
    expect(ending(999999), isNull);
    expect(ending(500000), isNull);
  });

  test('FEAT033 TC97 the principal of an older payout is gone', () {
    final old = PayoutLine.expected(payout(month: '2026-09'));
    final last = PayoutLine.expected(
      payout(gross: 90000, net: 10081000, principal: principal),
    );
    List<int> lefts(List<String> typed) => leftAt([
      for (final one in typed) old.having(typed: one),
      last,
    ], principal);
    expect(lefts(['712.50']), [principal, principal]);
    expect(lefts(['1,00,000']), [principal, 0]);
    expect(lefts(['1,00,712.50', '712.50']), [principal, 0, 0]);
    expect(leftAt([old.ticked(), old.sellers(), last], principal), [
      principal,
      principal,
      principal,
    ]);
    expect(
      (last.saysOf(0) as SaysDifferent).moreMinor,
      principal,
      reason: 'only the interest is still expected',
    );
    expect(last.having(typed: '810').saysOf(0), isA<SaysExpected>());
    expect(fitOf(81000, last.plan, 0)!.kind, PayoutKind.maturity);
  });

  test('FEAT033 TC28 each line says what its amount means', () {
    final line = PayoutLine.expected(payout());
    expect(line.typed, '712.50');
    expect(line.saysOf(principal), isA<SaysExpected>());
    SaysDifferent different(String typed) =>
        line.having(typed: typed).saysOf(principal) as SaysDifferent;
    expect(different('700').moreMinor, -1250);
    expect(different('715').moreMinor, 250);
    expect(line.ticked().saysOf(principal), isA<SaysDue>());
    expect(line.having(typed: ' ').saysOf(principal), isA<SaysEmpty>());
    expect(
      (line.having(typed: '7.123').saysOf(principal) as SaysWrong).slip,
      MoneySlip.tooManyDecimals,
    );
  });

  test('FEAT033 TC29 TC30 only the first payout without principal can be of '
      'the seller', () {
    final first = PayoutLine.expected(payout(number: 1));
    expect(first.canBeSellers, isTrue);
    expect(PayoutLine.expected(payout()).canBeSellers, isFalse);
    expect(
      PayoutLine.expected(payout(number: 1, principal: 1)).canBeSellers,
      isFalse,
    );
    final given = first.sellers();
    expect((given.isOn, given.isSellers), (false, true));
    expect(given.saysOf(principal), isA<SaysSellers>());
    final back = given.sellers();
    expect((back.isOn, back.isSellers), (true, false));
    final ticked = given.ticked();
    expect((ticked.isOn, ticked.isSellers), (true, false));
  });

  test('FEAT033 TC32 TC34 the sum, and the list after a new reading', () {
    final lines = [
      PayoutLine.expected(payout(number: 1, month: '2026-10')),
      PayoutLine.expected(payout()).having(typed: '700'),
      PayoutLine.expected(payout(number: 3, month: '2026-12')).ticked(),
    ];
    expect(receivedMinor(lines), 141250);
    final again = keptLines(lines, [
      payout(net: 72000),
      payout(number: 3, month: '2026-12'),
      payout(number: 4, month: '2027-01'),
    ]);
    expect([for (final one in again) one.typed], ['700', '712.50', '712.50']);
    expect([for (final one in again) one.isOn], [true, false, true]);
    expect(again.first.plan.netMinor, 72000);
  });

  test('FEAT033 TC62 two moves with the same values are the same move', () {
    BondMove move({int? creditDay, int amount = 71250}) => BondMove(
      quantity: 100,
      investedMinor: principal,
      boughtOn: DateTime.utc(2026, 1, 10),
      brokerRef: 'Grip',
      creditDay: creditDay,
      payouts: [
        PayoutAnswer(
          '2026-01',
          amountMinor: amount,
          fit: (kind: PayoutKind.netInterest, tds: true),
        ),
        const PayoutAnswer.ofTheSeller('2026-02'),
      ],
    );
    expect(move(), move());
    expect(move().hashCode, move().hashCode);
    expect(move(), isNot(move(creditDay: 20)));
    expect(move(), isNot(move(amount: 70000)));
  });
}
