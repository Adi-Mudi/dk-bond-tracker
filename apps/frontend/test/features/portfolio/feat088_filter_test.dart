import 'package:app/features/portfolio/domain/entities/cashflow.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/usecases/holding_filter.dart';
import 'package:flutter_test/flutter_test.dart';

import 'portfolio_examples.dart';

void main() {
  late List<HeldBond> bonds;
  setUp(() async => bonds = await FakePortfolio().holdings());
  List<String> ids(bool Function(HeldBond bond) test) => [
    for (final bond in bonds)
      if (test(bond)) bond.id,
  ];

  test('FEAT088 TC23 Danger first, then Maturing, On-going, Matured', () {
    expect(ids((_) => true), ['h1', 'h5', 'h2', 'h3', 'h4']);
  });

  test('FEAT088 TC6 the chips', () {
    expect(ids((bond) => inGroup(bond, HoldingGroup.all)), hasLength(5));
    expect(ids((bond) => inGroup(bond, HoldingGroup.danger)), ['h1', 'h5']);
    expect(ids((bond) => inGroup(bond, HoldingGroup.onGoing)), ['h3']);
    expect(ids((bond) => inGroup(bond, HoldingGroup.maturing)), ['h2', 'h4']);
  });

  test('FEAT088 TC7 the search looks at company, ISIN, broker and goal', () {
    for (final (query, wanted) in [
      ('  HOUSING ', ['h1']),
      ('t07076', ['h2']),
      ('goldenpi', ['h1', 'h5']),
      ('vacation', ['h3']),
      ('zzz', <String>[]),
      ('', ['h1', 'h5', 'h2', 'h3', 'h4']),
    ]) {
      expect(ids((bond) => found(bond, query)), wanted, reason: query);
    }
  });

  test('FEAT088 TC7 one part: any value; several parts: all of them', () {
    expect(
      ids(
        (bond) => passes(bond, {
          FilterPart.state: {BondState.danger, BondState.matured},
          FilterPart.rating: <Object?>{},
        }),
      ),
      ['h1', 'h5', 'h4'],
    );
    expect(
      ids(
        (bond) => passes(bond, {
          FilterPart.state: {BondState.danger},
          FilterPart.payment: {true},
        }),
      ),
      ['h1'],
    );
    expect(
      ids(
        (bond) => passes(bond, {
          FilterPart.goal: {null},
        }),
      ),
      ['h5', 'h2'],
    );
  });

  test('FEAT088 TC9 each value with its number of bonds', () {
    expect(countsOf(bonds, FilterPart.payment), {true: 1, false: 4});
    expect(countsOf(bonds, FilterPart.broker), {
      'GoldenPi': 2,
      'Zerodha-Kite': 2,
      'Grip': 1,
    });
  });

  test('FEAT088 TC9 the cycles stand from the shortest to the longest', () {
    expect(countsOf(bonds, FilterPart.payout).keys, [
      PayoutCycle.monthly,
      PayoutCycle.quarterly,
      PayoutCycle.halfYearly,
    ]);
  });

  test('FEAT088 TC10 a demat number is no broker', () {
    HeldBond of(String ref) => HeldBond(
      id: 'x',
      company: 'x',
      isin: 'x',
      investedMinor: 1,
      state: BondState.onGoing,
      payoutLabel: PayoutLabel.next,
      broker: 'Grip',
      brokerRef: ref,
    );
    expect(valueOf(of('1203'), FilterPart.broker), 'Grip');
    expect(valueOf(of('IndiaBonds'), FilterPart.broker), 'IndiaBonds');
  });

  test('FEAT095 TC8 FEAT096 a month before the purchase or after the end is not owned', () {
    CashflowCell cell(DateTime month, [CellKind kind = CellKind.none]) =>
        (month: month, kind: kind, day: null, amountMinor: 0, tdsMinor: 0);
    final row = CashflowRow(
      bondId: 'x',
      purchasedOn: DateTime.utc(2026, 3, 26),
      lastMonth: month(2026, 11),
      cells: const [],
    );
    expect(row.notOwned(cell(month(2026, 2))), isTrue);
    expect(row.notOwned(cell(month(2026, 3))), isFalse);
    expect(row.notOwned(cell(month(2026, 11))), isFalse);
    expect(row.notOwned(cell(month(2026, 12))), isTrue);
    expect(row.notOwned(cell(month(2026, 12), CellKind.paid)), isFalse);
  });
}
