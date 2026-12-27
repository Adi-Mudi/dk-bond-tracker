import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/own_risk.dart';
import 'package:flutter_test/flutter_test.dart';

import 'feat009_fetch_test.dart' show found;
import 'feat009_risk_test.dart' show show;
import 'feat240_rating_test.dart' show boxes;

void main() {
  final today = DateTime.utc(2026, 12, 27);

  test('FEAT249 AC1 TC31 two orange signs, also beside an own value', () {
    const site = BondFacts(
      isin: found,
      rating: 'AA',
      earlyEnd: EarlyEnd(),
      paidLast: PaidLast.perpetual,
    );
    final risk = CountedRisk(site, OwnValues.none.put(Fact.coupon, 9.6), today);
    expect(risk.signs, [RiskSign.earlyEnd, RiskSign.paidLast]);
    expect(risk.signs.any((sign) => sign.high), isFalse);
    expect(risk.blocksSave, isFalse);
  });

  testWidgets('FEAT249 AC1 AC2 TC32 counted, and told in two boxes', (
    tester,
  ) async {
    await show(tester, {
      'earlyEnd': {'from': '2028-06-20'},
      'paidLast': 'subordinated',
    });
    expect(find.text('2 risk signs: Can end early, Paid last'), findsOne);
    expect(
      find.text(
        'The company may pay back from 20 Jun 2028. Then your interest stops.',
      ),
      findsOne,
    );
    expect(find.text('Paid last if the company fails'), findsOne);
    expect(
      find.text(
        'This bond is subordinated: other lenders get their money first.',
      ),
      findsOne,
    );
    expect(boxes(tester), isNotEmpty);
  });

  testWidgets('FEAT249 XC1 TC33 no date, and a perpetual bond', (tester) async {
    await show(tester, {
      'earlyEnd': {'from': null},
      'paidLast': 'perpetual',
    });
    expect(
      find.text(
        'The company may pay back before the end. Then your interest stops.',
      ),
      findsOne,
    );
    expect(
      find.text('This bond is perpetual: other lenders get their money first.'),
      findsOne,
    );
  });

  testWidgets('FEAT249 XC2 TC34 no website says it: no sign', (tester) async {
    await show(tester, {});
    expect(find.textContaining('Can end early'), findsNothing);
    expect(find.textContaining('Paid last'), findsNothing);
    expect(find.textContaining('in parts'), findsNothing);
  });
}
