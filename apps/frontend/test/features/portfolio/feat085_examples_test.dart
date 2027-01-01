// The stand-in gives the numbers of docs/reviews/portfolio-goals/engine-plan.json, section 8.
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/usecases/month_totals.dart';
import 'package:flutter_test/flutter_test.dart';

import 'portfolio_examples.dart';

void main() {
  for (final (bond, payouts, first, gross, paid, state, received, xirr, next)
      in [
        (
          housing(),
          27,
          DateTime.utc(2026, 8, 15),
          80000,
          4,
          BondState.danger,
          288000,
          7.72,
          864000,
        ),
        (
          cement(),
          7,
          DateTime.utc(2025, 8, 20),
          105000,
          6,
          BondState.maturing,
          567000,
          7.56,
          94500,
        ),
        (
          roads(),
          27,
          DateTime.utc(2026, 11, 18),
          7500,
          2,
          BondState.onGoing,
          13500,
          9.37,
          81000,
        ),
        (
          steel(),
          11,
          DateTime.utc(2026, 1, 10),
          20000,
          11,
          BondState.matured,
          3198000,
          8.02,
          0,
        ),
        (
          energy(),
          7,
          DateTime.utc(2026, 9, 25),
          92000,
          1,
          BondState.danger,
          82800,
          5.68,
          165600,
        ),
      ]) {
    test(
      'FEAT088 TC4 FEAT085 ${bond.company} has the numbers of the plan',
      () async {
        final page = await FakePortfolio([bond]).bond(bond.id);
        expect(bond.plan, hasLength(payouts));
        expect(bond.plan.first.day, first);
        expect(bond.plan.first.grossMinor, gross);
        expect(page.counts.received, paid);
        expect(page.bond.state, state);
        expect(page.receivedMinor, received);
        expect(page.xirrPercent, xirr);
        expect(page.nextInterestMinor, next);
      },
    );
  }

  test(
    'FEAT088 TC4 FEAT085 the bonds of the Watchlist, bought on 10 Jan 2026',
    () {
      int due(ExampleBond bond) =>
          bond.lines.where((one) => one.state == PayoutState.due).length;
      expect(finance().plan, hasLength(39));
      expect(due(finance()), 12);
      expect(finance().plan.first.grossMinor, 79167);
      expect(finance().plan.first.tdsMinor, 7917);
      expect(due(power()), 1);
      expect(bank().plan.last.day, DateTime.utc(2031, 8, 20));
      expect(bank().plan, hasLength(6));
      expect(due(old()), 1);
      expect(infra().plan.single.grossMinor, 38419452);
    },
  );

  test('FEAT095 TC6 December has 15 months, the total of the plan', () async {
    final year = await FakePortfolio().cashflow(2026);
    expect(year.months, hasLength(15));
    expect(year.months.take(5), [
      month(2026, 12),
      month(2027, 1),
      month(2027, 2),
      month(2027, 3),
      month(2026, 11),
    ]);
    expect(totalOf(year.rows, 0), (
      inflowMinor: 6750,
      tdsMinor: 750,
      dueMinor: 72000,
    ));
  });
}
