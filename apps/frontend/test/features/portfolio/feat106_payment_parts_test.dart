import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/usecases/payment_parts.dart';
import 'package:app/features/portfolio/domain/usecases/typed_amount.dart';
import 'package:flutter_test/flutter_test.dart';

import 'portfolio_examples.dart';

void main() {
  late PaymentMonth december;
  late PaymentMonth last;
  setUp(() async {
    final store = FakePortfolio();
    december = await store.payment('h1', month(2026, 12));
    last = await store.payment('h2', month(2027, 2));
  });

  group('FEAT098 TC21 FEAT106 a typed amount', () {
    for (final (typed, minor) in [
      ('720', 72000),
      ('1,00,720.5', 10072050),
      ('₹ 0.05', 5),
      ('.5', 50),
      ('007', 700),
      ('1,00,00,00,000', 100000000000),
      ('0001,00,00,00,000.00', 100000000000),
      ('', null),
    ]) {
      test('FEAT098 TC21 "$typed" is $minor paise', () {
        expect(readAmount(typed), (minor: minor, problem: null));
      });
    }
    for (final (typed, problem) in [
      ('.', AmountProblem.notNumber),
      ('-', AmountProblem.notNumber),
      ('7a', AmountProblem.notNumber),
      ('1.2.3', AmountProblem.notNumber),
      ('0', AmountProblem.notAboveZero),
      ('0.000', AmountProblem.notAboveZero),
      ('-5', AmountProblem.notAboveZero),
      ('1.505', AmountProblem.tooManyDecimals),
      ('1,00,00,00,000.01', AmountProblem.tooLarge),
      ('1,00,00,00,001', AmountProblem.tooLarge),
      ('9999999999999', AmountProblem.tooLarge),
    ]) {
      test('FEAT098 TC21 "$typed" is refused: ${problem.name}', () {
        expect(readAmount(typed), (minor: null, problem: problem));
      });
    }
  });

  group('FEAT098 TC6 FEAT108 the amount finds its type', () {
    for (final (minor, type, tds, matched) in [
      (72000, PaymentType.netInterest, true, true),
      (72500, PaymentType.netInterest, true, true),
      (72501, PaymentType.netInterest, true, false),
      (71500, PaymentType.netInterest, true, true),
      (80000, PaymentType.grossInterest, false, true),
      (10000000, PaymentType.principal, false, true),
      (10072000, PaymentType.interestAndPrincipal, true, true),
      (10080000, PaymentType.interestAndPrincipal, false, true),
      (60000, PaymentType.netInterest, true, false),
    ]) {
      test('FEAT098 TC6 $minor is ${type.name}, matched: $matched', () {
        expect(matchType(minor, december), (
          type: type,
          tds: tds,
          matched: matched,
        ));
      });
    }

    test(
      'FEAT098 TC13 on the last payout principal and interest are the maturity',
      () {
        expect(matchType(5094500, last).type, PaymentType.maturity);
        expect(matchType(5105000, last), (
          type: PaymentType.maturity,
          tds: false,
          matched: true,
        ));
        expect(matchType(123, last).type, PaymentType.maturity);
      },
    );

    test(
      'FEAT098 TC13 interest as large as the principal hides no maturity',
      () async {
        final only = await FakePortfolio([metals()])
            .payment('metals', month(2026, 11));
        expect(
          (
            only.planned!.grossMinor,
            only.planned!.netMinor,
            only.principalMinor,
          ),
          (120000, 108000, 100000),
        );
        for (final (minor, tds) in [
          (108000, true),
          (120000, true),
          (100000, true),
          (208000, true),
          (220000, false),
        ]) {
          expect(matchType(minor, only), (
            type: PaymentType.maturity,
            tds: tds,
            matched: true,
          ), reason: '$minor');
        }
      },
    );

    test('FEAT098 TC7 a small payout may be ₹ 1 away, never more', () {
      expect(near(6850, 6750), isTrue);
      expect(near(6851, 6750), isFalse);
      expect(near(50, 0), isFalse);
    });
  });

  group(
    'FEAT098 TC13 D-06 the full principal on the last day is a maturity',
    () {
      test(
        'FEAT098 TC13 only this type is offered from the full principal on',
        () {
          expect(offeredTypes(5000000, last), [PaymentType.maturity]);
          expect(offeredTypes(5094500, last), [PaymentType.maturity]);
          expect(offeredTypes(9000000, last), [PaymentType.maturity]);
        },
      );

      test('FEAT098 TC15 below it, without an amount and on other days all are offered', () {
        expect(offeredTypes(4999999, last), PaymentType.values);
        expect(offeredTypes(null, last), PaymentType.values);
        expect(offeredTypes(10072000, december), PaymentType.values);
      });

      test('FEAT098 TC13 the amount finds it, also without any interest', () {
        for (final minor in [5000000, 5050000, 9000000]) {
          final match = matchType(minor, last);
          expect((match.type, match.matched), (PaymentType.maturity, true));
        }
        expect(matchType(4999999, last).type, PaymentType.principal);
      });
    },
  );

  test('FEAT098 TC68 a finished bond takes no second final payment', () async {
    PaymentMonth finished(PaymentMonth of, {SavedPayment? saved}) =>
        PaymentMonth(
          bondId: of.bondId,
          company: of.company,
          isin: of.isin,
          month: of.month,
          purchasedOn: of.purchasedOn,
          principalMinor: of.principalMinor,
          planned: of.planned,
          saved: saved,
          isDue: true,
          isFinished: true,
        );
    const others = [
      PaymentType.netInterest,
      PaymentType.grossInterest,
      PaymentType.interestAndPrincipal,
      PaymentType.principal,
    ];
    ReceivedPayment paid(PaymentType type) => ReceivedPayment(
      type: type,
      amountMinor: 72000,
      interestMinor: 72000,
      tdsMinor: 8000,
      principalMinor: 0,
      creditedOn: DateTime.utc(2026, 12, 15),
      remark: Remark.onTime,
    );
    for (final minor in [null, 72000, 4999999, 5000000, 5094500]) {
      for (final saved in [null, paid(PaymentType.netInterest)]) {
        expect(offeredTypes(minor, finished(december, saved: saved)), others);
        expect(offeredTypes(minor, finished(last, saved: saved)), others);
      }
    }
    for (final minor in [1, 72000, 5000000, 5094500, 5105000, 9000000]) {
      for (final month in [december, last]) {
        expect(others, contains(matchType(minor, finished(month)).type));
      }
    }
    // The final payment itself keeps its type.
    for (final own in [
      paid(PaymentType.maturity),
      EarlyExit(
        on: DateTime.utc(2026, 12, 15),
        proceedsMinor: 1,
        reason: ExitReason.other,
        remark: 'x',
      ),
    ]) {
      expect(
        offeredTypes(null, finished(last, saved: own)),
        PaymentType.values,
      );
      expect(offeredTypes(5094500, finished(last, saved: own)), [
        PaymentType.maturity,
      ]);
    }
  });

  group('FEAT098 TC9 FEAT109 the parts', () {
    PaymentSplit parts(
      int minor,
      PaymentType type, {
      bool tds = true,
      PaymentMonth? of,
    }) => splitPayment(minor, of ?? december, type: type, tds: tds);

    test(
      'FEAT098 TC10 the planned amount has the planned TDS and is reconciled',
      () {
        final split = parts(72000, PaymentType.netInterest);
        expect(split, (
          interestMinor: 72000,
          tdsMinor: 8000,
          principalMinor: 0,
          totalMinor: 80000,
          moreMinor: 0,
          problem: null,
        ));
        expect(reconciled(split, december), isTrue);
      },
    );

    test('FEAT098 TC11 ₹ 600 is ₹ 133.33 less than planned', () {
      final split = parts(60000, PaymentType.netInterest);
      expect(split.tdsMinor, 6667);
      expect(split.moreMinor, -13333);
      expect(reconciled(split, december), isFalse);
    });

    test('FEAT098 TC9 gross interest and principal have no TDS', () {
      expect(parts(80000, PaymentType.grossInterest).tdsMinor, 0);
      final back = parts(10000000, PaymentType.principal);
      expect((back.tdsMinor, back.interestMinor), (0, 0));
      expect(back.principalMinor, 10000000);
    });

    test('FEAT098 TC9 interest and principal stand apart', () {
      final split = parts(10072000, PaymentType.interestAndPrincipal);
      expect((split.interestMinor, split.principalMinor), (72000, 10000000));
      final gross = parts(
        10080000,
        PaymentType.interestAndPrincipal,
        tds: false,
      );
      expect((gross.interestMinor, gross.tdsMinor), (80000, 0));
    });

    test('FEAT098 TC9 a maturity gives back the whole principal', () {
      final split = parts(5094500, PaymentType.maturity, of: last);
      expect(
        (split.interestMinor, split.tdsMinor, split.principalMinor),
        (94500, 10500, 5000000),
      );
      expect(split.moreMinor, 0);
    });

    test('FEAT098 TC22 what does not fit is refused', () {
      SplitProblem? problem(int minor, PaymentType type) =>
          parts(minor, type).problem;
      expect(problem(50000, PaymentType.maturity), SplitProblem.tooLow);
      expect(
        problem(50000, PaymentType.interestAndPrincipal),
        SplitProblem.tooLow,
      );
      expect(problem(10000001, PaymentType.principal), SplitProblem.tooHigh);
      expect(
        problem(72000, PaymentType.interestAndPrincipal),
        SplitProblem.noPrincipal,
      );
    });

    test('FEAT098 TC15 the whole principal is not too much', () {
      expect(parts(10000000, PaymentType.principal).problem, isNull);
    });

    test('FEAT098 TC10 the planned amount takes the planned TDS, also where a ninth of it '
        'is another number', () {
      final small = PaymentMonth(
        bondId: 'x',
        company: 'x',
        isin: 'x',
        month: month(2026, 12),
        purchasedOn: today,
        principalMinor: 100,
        planned: PlannedPayout(
          number: 1,
          day: today,
          grossMinor: 5,
          tdsMinor: 1,
        ),
      );
      final split = parts(4, PaymentType.netInterest, of: small);
      expect((split.tdsMinor, split.moreMinor), (1, 0));
    });

    test(
      'FEAT098 TC10 net and TDS are the gross again, for every planned amount',
      () {
        for (var gross = 1; gross < 200000; gross += 7) {
          final net = gross - tdsOf(gross);
          expect(net + tdsOf(gross), gross);
          expect((tdsOf(gross) * 10 - gross).abs() <= 5, isTrue);
        }
      },
    );
  });

  test('FEAT098 TC23 FEAT110 the day of a payment', () {
    final bought = DateTime.utc(2026, 8, 10);
    DayProblem? check(DateTime day) =>
        checkDay(day, purchasedOn: bought, today: today);
    expect(check(today), isNull);
    expect(check(bought), isNull);
    expect(check(DateTime.utc(2026, 12, 31)), DayProblem.inFuture);
    expect(check(DateTime.utc(2026, 8, 9)), DayProblem.beforePurchase);
  });
}
