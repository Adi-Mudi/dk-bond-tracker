// The real store of the Portfolio against an engine that answers as the
// contract says.
import 'package:app/core/network/web_client.dart' as http;
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/cashflow.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/usecases/payment_parts.dart';
import 'package:app/features/portfolio/domain/repositories/portfolio_repository.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../core/network/contract_engine.dart';

final december = DateTime.utc(2026, 12);
final isFault = throwsA(isA<PortfolioFault>());
final isSaved = isA<PaymentSaved>();
final isNotSaved = isA<PaymentNotSaved>();

ReceivedEntry received({String? note}) => ReceivedEntry(
  type: PaymentType.netInterest,
  amountMinor: 72000,
  tdsApplied: true,
  creditedOn: DateTime.utc(2026, 12, 16),
  remark: Remark.lateBankHoliday,
  note: note,
);

void main() {
  late ContractEngine engine;
  late PortfolioStore store;
  setUp(() {
    engine = ContractEngine();
    store = PortfolioStore(engine.api());
  });

  test('FEAT088 TC58 the list holds every value of the engine', () async {
    final [housing, cement] = await store.holdings();
    expect(housing.id, 'h1');
    expect(housing.company, 'Example Housing Finance Ltd');
    expect(housing.isin, 'INE000S07086');
    expect(housing.investedMinor, 10000000);
    expect(housing.state, BondState.danger);
    expect(housing.reason, DangerReason.missedPayout);
    expect(housing.payoutLabel, PayoutLabel.missed);
    expect(housing.payoutDay, DateTime.utc(2026, 12, 15));
    expect(housing.payoutsDue, 1);
    expect((housing.agency, housing.rating), ('CRISIL', 'AA-'));
    expect(housing.ratingLowered, isFalse);
    expect(housing.secured, isTrue);
    expect(housing.issuerType, IssuerType.ncd);
    expect(housing.cycle, PayoutCycle.monthly);
    expect((housing.broker, housing.brokerRef), ('GoldenPi', 'Zerodha-Kite'));
    expect(housing.goalName, 'Child Education Fund');
    expect(cement.state, BondState.onGoing);
    expect(cement.reason, isNull);
    expect(cement.goalName, isNull);
  });

  test('FEAT088 TC58 every page of a long list is read', () async {
    engine
      ..bonds = [
        for (var i = 0; i < 5; i++) housingBond({'id': 'b$i'}),
      ]
      ..page = 2;
    expect((await store.holdings()).map((bond) => bond.id), [
      for (var i = 0; i < 5; i++) 'b$i',
    ]);
    expect(engine.of('getBonds'), hasLength(3));
  });

  test('FEAT088 TC58 each state and what nobody told', () async {
    engine.bonds = [
      for (final state in ['Danger', 'Maturing', 'On-going', 'Matured'])
        housingBond({
          'status': state,
          'dangerReason': state == 'Danger' ? 'ratingLowered' : null,
          'payoutBlock': state == 'Matured'
              ? {'label': 'last', 'date': null, 'amount': null}
              : null,
          'agency': null,
          'rating': null,
          'payoutCycle': null,
          'issuerType': null,
          'secured': null,
          'broker': ' ',
        }),
    ];
    final bonds = await store.holdings();
    expect(bonds.map((bond) => bond.state), BondState.values);
    expect(bonds.first.reason, DangerReason.ratingLowered);
    expect(bonds.first.payoutLabel, PayoutLabel.next);
    expect(bonds.last.payoutLabel, PayoutLabel.last);
    expect(bonds.last.payoutDay, isNull);
    expect(bonds.first.agency, isNull);
    expect(bonds.first.cycle, isNull);
    expect(bonds.first.issuerType, isNull);
    expect(bonds.first.broker, isNull);
  });

  test('FEAT088 TC58 the page of a bond holds every value', () async {
    final page = await store.bond('h1');
    expect(page.receivedMinor, 288000);
    expect(page.percentReturned, 2.88);
    expect(page.leftMinor, 9712000);
    expect(page.xirrPercent, 8.91);
    expect(page.principalMinor, 10000000);
    expect(page.quantity, 100);
    expect(page.purchasedOn, DateTime.utc(2026, 8, 10));
    expect(page.creditDay, 15);
    expect(page.listed, isTrue);
    expect(page.endsOn, DateTime.utc(2028, 10, 15));
    // 20:00 in Greenwich is the next day in India.
    expect(page.factsOf, DateTime.utc(2026, 12, 29));
    expect(page.goal, (
      id: 'g1',
      name: 'Child Education Fund',
      savedMinor: 10288000,
      state: GoalState.behind,
    ));
    expect(page.fall, (
      agency: 'CARE',
      from: 'AA-',
      to: 'A+',
      on: DateTime.utc(2026, 11, 20),
    ));
    expect(page.otherRatings, [(agency: 'Brickwork Ratings', rating: 'AA')]);
    expect(page.eachPayout, (
      grossMinor: 80000,
      tdsMinor: 8000,
      netMinor: 72000,
    ));
    expect((page.nextPayouts, page.nextInterestMinor), (12, 864000));
    expect(page.counts, (
      received: 4,
      planned: 27,
      due: 1,
      dueSince: DateTime.utc(2026, 12, 15),
      pending: 22,
    ));
    expect(page.payouts, hasLength(27));
    expect(page.payouts.first, (
      month: DateTime.utc(2026, 8),
      day: DateTime.utc(2026, 8, 15),
      state: PayoutState.paid,
      amountMinor: 72000,
    ));
  });

  test('FEAT088 TC58 each state of the goal of a bond', () async {
    for (final (status, health, state) in [
      ('active', 'onTrack', GoalState.onTrack),
      ('active', 'safe', GoalState.onTrack),
      ('active', 'dueSoon', GoalState.dueSoon),
      ('achieved', 'achieved', GoalState.completed),
      ('archived', null, GoalState.archived),
    ]) {
      engine.changeGoal('g1', {'status': status, 'health': health});
      expect((await store.bond('h1')).goal?.state, state);
    }
  });

  test('FEAT095 TC18 a year keeps the order of its months', () async {
    final year = await store.cashflow(2026);
    expect(year.year, 2026);
    expect(year.years, [2026, 2027, 2028]);
    expect(year.months, hasLength(15));
    expect(year.months.take(2), [december, DateTime.utc(2027)]);
    final row = year.rows.single;
    expect(row.bondId, 'h1');
    expect(row.purchasedOn, DateTime.utc(2026, 8, 10));
    expect(row.lastMonth, DateTime.utc(2028, 10));
    expect(row.cells.map((cell) => cell.month), year.months);
    expect(row.cells.first, (
      month: december,
      kind: CellKind.due,
      day: DateTime.utc(2026, 12, 15),
      amountMinor: 72000,
      tdsMinor: 8000,
    ));
    expect(row.cells[1].kind, CellKind.scheduled);
    expect(row.cells[4].kind, CellKind.paid);
    expect(row.cells.last.kind, CellKind.none);
    expect(row.cells.last.amountMinor, 0);
  });

  test('FEAT098 TC1 a payout that is due', () async {
    final month = await store.payment('h1', december);
    expect(month.company, 'Example Housing Finance Ltd');
    expect(month.principalMinor, 10000000);
    expect(month.purchasedOn, DateTime.utc(2026, 8, 10));
    expect(month.endsOn, DateTime.utc(2028, 10, 15));
    expect(month.cycle, PayoutCycle.monthly);
    expect(month.isDue, isTrue);
    expect(month.isFinished, isFalse);
    expect(month.saved, isNull);
    expect(month.firstDue, december);
    final planned = month.planned!;
    expect((planned.number, planned.day), (5, DateTime.utc(2026, 12, 15)));
    expect((planned.grossMinor, planned.tdsMinor), (80000, 8000));
    expect(planned.principalMinor, 0);
    expect(month.next!.day, DateTime.utc(2027, 1, 15));
  });

  test('FEAT098 TC2 the last payout brings the principal', () async {
    final month = await store.payment('h1', DateTime.utc(2028, 10));
    expect(month.planned!.principalMinor, 10000000);
    expect(month.planned!.tdsMinor, 8000);
    expect(month.planned!.expectedMinor, 10072000);
    expect(month.isDue, isFalse);
    expect(month.next, isNull);
  });

  test('FEAT098 TC76 the exit goes past every payout until its day', () async {
    final month = await store.payment('h1', december);
    DateTime at(int day) => month.monthOfExit(DateTime.utc(2026, 12, day));
    // The payout of 15 December is due; before that day it is over.
    expect((at(20), at(15)), (DateTime.utc(2027), DateTime.utc(2027)));
    expect(at(14), december);
    final saved = await store.payment('h1', DateTime.utc(2026, 11));
    expect(saved.monthOfExit(DateTime.utc(2026, 12, 20)), DateTime.utc(2027));
    expect(saved.monthOfExit(DateTime.utc(2026, 12, 14)), december);
  });

  test('FEAT098 TC77 the principal that came before is gone', () async {
    final last = DateTime.utc(2028, 10);
    for (final (came, left) in [(4000000, 6000000), (10000000, 0)]) {
      engine.payments = [
        savedRow('h1', '2026-11', {
          'paymentType': 'principalOnly',
          'amount': rupeesOf(came),
          'tds': rupeesOf(0),
          'principal': rupeesOf(came),
          'interest': rupeesOf(0),
        }),
      ];
      expect((await store.payment('h1', december)).principalMinor, left);
      final month = await store.payment('h1', last);
      expect(offeredTypes(left + 72000, month), [PaymentType.maturity]);
      // All of it came before: nothing but interest ends the bond.
      expect(offeredTypes(null, month), [
        for (final type in PaymentType.values)
          if (left > 0 || !type.isPartOfPrincipal) type,
      ]);
      expect(matchType(left + 72000, month).type, PaymentType.maturity);
    }
  });

  test('FEAT098 TC77 interest is all that a maturity brings then', () async {
    engine.payments = [
      for (final (month, type, amount, principal) in [
        ('2026-10', 'principalOnly', 10000000, 10000000),
        ('2026-11', 'maturityRedemption', 72000, 0),
      ])
        savedRow('h1', month, {
          'paymentType': type,
          'amount': rupeesOf(amount),
          'tds': rupeesOf(0),
          'principal': rupeesOf(principal),
          'interest': rupeesOf(amount - principal),
        }),
    ];
    final month = await store.payment('h1', DateTime.utc(2026, 11));
    expect((month.saved! as ReceivedPayment).interestMinor, 72000);
  });

  test('FEAT098 TC3 a saved payment, also on a later page', () async {
    engine.page = 2;
    final month = await store.payment('h1', DateTime.utc(2026, 8));
    final saved = month.saved! as ReceivedPayment;
    expect(saved.type, PaymentType.netInterest);
    expect((saved.amountMinor, saved.tdsMinor), (72000, 8000));
    expect((saved.interestMinor, saved.principalMinor), (72000, 0));
    expect(saved.creditedOn, DateTime.utc(2026, 8, 15));
    expect(saved.remark, Remark.onTime);
    expect(saved.note, isNull);
  });

  test(
    'FEAT098 TC67 the interest after TDS of every type, with and without TDS',
    () async {
      // amount, TDS, principal, as the engine keeps them; then the interest.
      for (final (type, amount, tds, principal, left) in [
        ('interestAfterTds', 72000, 8000, 0, 72000),
        ('grossInterest', 80000, 0, 0, 80000),
        ('interestPlusPrincipal', 5072000, 8000, 5000000, 72000),
        ('interestPlusPrincipal', 5080000, 0, 5000000, 80000),
        ('principalOnly', 5000000, 0, 5000000, 0),
        ('maturityRedemption', 10072000, 8000, 10000000, 72000),
        ('maturityRedemption', 10080000, 0, 10000000, 80000),
        // All the principal came before.
        ('maturityRedemption', 72000, 8000, 0, 72000),
      ]) {
        engine.payments = [
          savedRow('h1', '2026-11', {
            'paymentType': type,
            'amount': rupeesOf(amount),
            'tdsApplied': tds > 0,
            'tds': rupeesOf(tds),
            'principal': rupeesOf(principal),
            'interest': rupeesOf(amount + tds - principal),
          }),
        ];
        final month = await store.payment('h1', DateTime.utc(2026, 11));
        final saved = month.saved! as ReceivedPayment;
        expect(saved.interestMinor, left, reason: '$type $amount');
        expect(
          (saved.amountMinor, saved.tdsMinor, saved.principalMinor),
          (amount, tds, principal),
        );
      }
    },
  );

  test('FEAT098 TC81 a maturity of the old app brought the principal, whatever '
      'an older month says', () async {
    Json row(String month, String type, int amount, int principal) =>
        savedRow('h1', month, {
          'paymentType': type,
          'amount': rupeesOf(amount),
          'tds': rupeesOf(0),
          'principal': rupeesOf(principal),
          'interest': rupeesOf(amount - principal),
        });
    final old = {
      ...row('2026-11', 'maturityRedemption', 10072000, 0),
      'creditDate': null,
    };
    for (final older in [
      <Json>[],
      [row('2026-10', 'principalOnly', 10000000, 10000000)],
    ]) {
      engine.payments = [...older, old];
      final month = await store.payment('h1', DateTime.utc(2026, 11));
      expect((month.saved! as ReceivedPayment).interestMinor, 72000);
      final missing = await store.payment('h1', DateTime.utc(2026, 9));
      expect((missing.principalMinor, missing.isFinished), (0, true));
      expect(offeredTypes(72000, missing), [
        PaymentType.netInterest,
        PaymentType.grossInterest,
      ]);
    }
  });

  test('FEAT098 TC80 after an exit the last payout is interest', () async {
    engine
      ..bonds = [
        housingBond({'maturityDate': '2026-12-15'}),
      ]
      ..payments = [
        savedRow('h1', '2027-01', {
          'paymentType': 'earlyExit',
          'amount': rupeesOf(50000),
          'exitDate': '2026-12-20',
          'creditDate': null,
          'tds': null,
          'principal': null,
          'interest': null,
        }),
      ];
    final last = await store.payment('h1', december);
    expect((last.isDue, last.isLast, last.principalMinor), (true, true, 0));
    for (final minor in [null, 60000, 72000, 80000, 10072000]) {
      expect(offeredTypes(minor, last), [
        PaymentType.netInterest,
        PaymentType.grossInterest,
      ], reason: '$minor');
    }
    expect(matchType(72000, last).type, PaymentType.netInterest);
    expect(matchType(80000, last).type, PaymentType.grossInterest);
  });

  Json soldOn(String day) => savedRow('h1', '2027-01', {
    'paymentType': 'earlyExit',
    'amount': rupeesOf(50000),
    'exitDate': day,
    'creditDate': null,
    'tds': null,
    'principal': null,
    'interest': null,
  });

  test('FEAT098 TC89 the saved last payout stays the last one', () async {
    for (final credited in ['2026-12-15', '2026-12-17', '2027-01-04']) {
      engine
        ..bonds = [
          housingBond({'maturityDate': '2026-12-15', 'status': 'Matured'}),
        ]
        ..payments = [
          savedRow('h1', '2026-12', {'creditDate': credited}),
          soldOn('2026-12-20'),
        ];
      final last = await store.payment('h1', december);
      expect(last.saved, isA<ReceivedPayment>(), reason: credited);
      expect((last.isLast, last.principalMinor), (true, 0), reason: credited);
      expect(offeredTypes(10072000, last), [
        PaymentType.netInterest,
        PaymentType.grossInterest,
      ], reason: credited);
    }
  });

  test('FEAT098 TC89 an older payout that came on the last day', () async {
    engine
      ..bonds = [
        housingBond({'maturityDate': '2026-12-15'}),
      ]
      ..payments = [
        savedRow('h1', '2026-11', {'creditDate': '2026-12-15'}),
        soldOn('2026-12-20'),
      ];
    final older = await store.payment('h1', DateTime.utc(2026, 11));
    expect((older.isLast, older.principalMinor), (false, 10000000));
  });

  test('FEAT098 TC82 the state of the bond says that it is finished', () async {
    engine.bonds = [
      housingBond({'status': 'Matured', 'dangerReason': null}),
    ];
    expect((await store.payment('h1', december)).isFinished, isTrue);
  });

  test('FEAT098 TC4 a month without a payout', () async {
    final month = await store.payment('h1', DateTime.utc(2026, 7));
    expect(month.planned, isNull);
    expect(month.saved, isNull);
    expect(month.next!.day, DateTime.utc(2026, 12, 15));
    expect(month.firstDue, december);
  });

  test('FEAT098 TC17 a payment is sent as the contract wants it', () async {
    final key = store.newKey();
    expect(await store.save('h1', december, received(), key: key), isSaved);
    expect(engine.bodyOf('createPayment'), {
      'month': '2026-12',
      'amount': {'amountMinor': 72000, 'currency': 'INR'},
      'paymentType': 'interestAfterTds',
      'tdsApplied': true,
      'creditDate': '2026-12-16',
      'remarksChip': 'lateBankHoliday',
    });
    expect(engine.keysOf('createPayment'), [key]);
    final saved = await store.payment('h1', december);
    expect((saved.saved! as ReceivedPayment).remark, Remark.lateBankHoliday);
    expect(
      await store.save(
        'h1',
        DateTime.utc(2027),
        received(note: 'from the bank'),
        key: store.newKey(),
      ),
      isSaved,
    );
    expect(engine.bodyOf('createPayment')['note'], 'from the bank');
  });

  test('FEAT098 TC25 an early exit finishes the bond', () async {
    final exit = EarlyExit(
      on: DateTime.utc(2026, 12, 20),
      proceedsMinor: 9900000,
      reason: ExitReason.issuerCall,
      remark: 'called back',
    );
    expect(
      await store.save('h1', december, ExitEntry(exit), key: store.newKey()),
      isSaved,
    );
    expect(engine.bodyOf('createPayment'), {
      'month': '2026-12',
      'paymentType': 'earlyExit',
      'exitDate': '2026-12-20',
      'liquidationProceeds': {'amountMinor': 9900000, 'currency': 'INR'},
      'exitReasonChip': 'issuerCallOption',
      'exitRemark': 'called back',
    });
    final month = await store.payment('h1', december);
    expect(month.isFinished, isTrue);
    final saved = month.saved! as EarlyExit;
    expect((saved.on, saved.proceedsMinor), (exit.on, 9900000));
    expect((saved.reason, saved.remark), (ExitReason.issuerCall, exit.remark));
    expect((await store.payment('h1', DateTime.utc(2027))).isFinished, isTrue);
  });

  test('FEAT098 TC29 a payout of the seller stands alone', () async {
    const entry = NotForMeEntry();
    expect(
      await store.save('h1', december, entry, key: store.newKey()),
      isSaved,
    );
    expect(engine.bodyOf('createPayment'), {
      'month': '2026-12',
      'notForMe': true,
    });
    expect((await store.payment('h1', december)).saved, isA<NotForMe>());
    expect((await store.bond('h1')).payouts[4].state, PayoutState.notForMe);
  });

  test(
    'FEAT098 TC17 every type, remark and reason comes back the same',
    () async {
      for (final type in PaymentType.values) {
        if (type == PaymentType.earlyExit) continue;
        for (final remark in Remark.values) {
          engine.payments = [];
          final entry = ReceivedEntry(
            type: type,
            amountMinor: 72000,
            tdsApplied: false,
            creditedOn: DateTime.utc(2026, 12, 15),
            remark: remark,
          );
          expect(
            await store.save('h1', december, entry, key: '$type$remark'),
            isSaved,
          );
          final saved = (await store.payment('h1', december)).saved!;
          expect((saved as ReceivedPayment).type, type);
          expect(saved.remark, remark);
        }
      }
      for (final reason in ExitReason.values) {
        engine.payments = [];
        final entry = ExitEntry(
          EarlyExit(
            on: DateTime.utc(2026, 12, 15),
            proceedsMinor: 1,
            reason: reason,
            remark: 'x',
          ),
        );
        expect(
          await store.save('h1', december, entry, key: '$reason'),
          isSaved,
        );
        final saved = (await store.payment('h1', december)).saved!;
        expect((saved as EarlyExit).reason, reason);
      }
    },
  );

  test('FEAT098 TC36 a repeat after a lost answer stores it once', () async {
    final key = store.newKey();
    // The engine stores the payment; its answer gets lost.
    engine.next['createPayment'] = [refuse(500, 'internalError')];
    expect(await store.save('h1', december, received(), key: key), isNotSaved);
    expect(await store.save('h1', december, received(), key: key), isSaved);
    expect(await store.save('h1', december, received(), key: key), isSaved);
    expect(engine.keysOf('createPayment').toSet(), {key});
    expect(engine.payments, hasLength(5));
  });

  test('FEAT098 TC70 a refusal names its box and its reason', () async {
    const words = {
      'is missing': Refusal.missing,
      'is above 0': Refusal.notAboveZero,
      'is too high': Refusal.tooLarge,
      'is not after today': Refusal.inFuture,
      'is not before the day of the purchase': Refusal.beforePurchase,
      'is before a payment that is saved already': Refusal.beforeSavedPayment,
      'fits only when more than the interest came': Refusal.noPrincipal,
      'is less than the interest of this payout': Refusal.belowInterest,
      'is less than the principal of this bond': Refusal.belowPrincipal,
      'is more than the principal of this bond': Refusal.abovePrincipal,
      'is a maturity redemption: the full principal came with the last payout':
          Refusal.onlyMaturity,
      'is a sentence of a later engine': Refusal.other,
    };
    const fields = {
      '/amount': PayField.amount,
      '/paymentType': PayField.type,
      '/creditDate': PayField.creditedOn,
      '/remarksChip': PayField.remark,
      '/note': PayField.note,
      '/exitDate': PayField.exitOn,
      '/liquidationProceeds': PayField.proceeds,
      '/exitReasonChip': PayField.reason,
      '/exitRemark': PayField.exitRemark,
    };
    Future<Map<PayField, Refusal>> told(String field, String message) async {
      engine.next['createPayment'] = [
        refuse(422, 'validationError', field: field, message: message),
      ];
      final answer = await store.save(
        'h1',
        december,
        received(),
        key: store.newKey(),
      );
      return (answer as PaymentNotSaved).refused;
    }

    for (final MapEntry(key: field, value: box) in fields.entries) {
      expect(await told(field, 'is missing'), {box: Refusal.missing});
    }
    for (final MapEntry(key: message, value: why) in words.entries) {
      expect(await told('/exitDate', message), {PayField.exitOn: why});
    }
    for (final field in ['/month', '/notForMe', '/tds']) {
      expect(await told(field, 'is missing'), isEmpty, reason: field);
    }
  });

  test('FEAT098 TC36 every refusal of a save is told, never thrown', () async {
    for (final turn in <Turn>[
      refuse(400, 'validationError'),
      refuse(404, 'notFound'),
      refuse(409, 'conflict'),
      refuse(422, 'validationError', field: '/amount'),
      refuse(429, 'rateLimited'),
      refuse(500, 'internalError'),
      (_) => http.Response('not json', 201),
    ]) {
      engine.next['createPayment'] = [turn];
      expect(
        await store.save('h1', december, received(), key: store.newKey()),
        isNotSaved,
      );
    }
    expect(engine.payments, hasLength(4));
  });

  test('FEAT060 TC24 the open goals, and one link', () async {
    engine.goals['g5'] = goalRow('g5', 'House', {
      'startDate': '2027-01-01',
      'endDate': '2027-12-31',
    });
    engine.page = 1;
    final goals = await store.openGoals();
    expect(goals, [
      (
        id: 'g1',
        name: 'Child Education Fund',
        from: DateTime.utc(2026, 7),
        to: DateTime.utc(2028, 10),
      ),
      (
        id: 'g5',
        name: 'House',
        from: DateTime.utc(2027),
        to: DateTime.utc(2027, 12),
      ),
    ]);
    engine.page = 1000;
    expect(await store.linkGoal('h2', 'g5', key: 'k1'), isTrue);
    expect(engine.bodyOf('linkGoal'), {'goalId': 'g5'});
    expect(engine.keysOf('linkGoal'), ['k1']);
    expect((await store.bond('h2')).goal?.name, 'House');
    // Linked already; archived; unknown.
    expect(await store.linkGoal('h2', 'g1', key: 'k2'), isFalse);
    engine.bonds = [cementBond()];
    expect(await store.linkGoal('h2', 'g4', key: 'k3'), isFalse);
    expect(await store.linkGoal('h2', 'gx', key: 'k4'), isFalse);
  });

  test('FEAT088 TC48 Sync this bond: nothing new, and something new', () async {
    final same = await store.refresh('h1');
    expect((same as Refreshed).changed, isFalse);
    engine.next['refreshBondFacts'] = [
      (request) {
        engine.bonds = [
          housingBond({'rating': 'A+'}),
        ];
        return engine.answer(request);
      },
    ];
    final changed = await store.refresh('h1');
    expect((changed as Refreshed).changed, isTrue);
  });

  test('FEAT088 TC48 Sync this bond: too early, and failed', () async {
    engine.next['refreshBondFacts'] = [
      refuse(429, 'rateLimited', headers: {'retry-after': '12'}),
    ];
    expect(
      await store.refresh('h1'),
      isA<RefreshTooEarly>().having((wait) => wait.seconds, 'seconds', 12),
    );
    for (final turn in <Turn>[
      refuse(502, 'fetchFailed'),
      refuse(404, 'notFound'),
      silent,
    ]) {
      engine.next['refreshBondFacts'] = [turn];
      expect(await store.refresh('h1'), isA<RefreshFailed>());
    }
  });

  test('FEAT088 TC45 no answer and a missing operation are a fault', () async {
    Future<Object?> read(int which) => switch (which) {
      0 => store.holdings(),
      1 => store.bond('h1'),
      2 => store.cashflow(2026),
      3 => store.payment('h1', december),
      _ => store.openGoals(),
    };
    const operations = [
      'getBonds', 'getBondDetail', 'getCashflowMatrix', //
      'getPayments', 'getGoals',
    ];
    for (final (which, operation) in operations.indexed) {
      engine.missing.add(operation);
      await expectLater(read(which), isFault);
      engine.missing.clear();
      for (final turn in <Turn>[
        refuse(500, 'internalError'),
        refuse(429, 'rateLimited'),
        (_) => http.Response('{}', 200),
      ]) {
        engine.next[operation] = [turn];
        await expectLater(read(which), isFault);
      }
    }
    await expectLater(store.bond('unknown'), isFault);
  });

  test('FEAT088 TC45 the engine is silent, then it answers', () async {
    engine.next['getBonds'] = [silent];
    // The client itself asks once more when nobody answered.
    expect(await store.holdings(), hasLength(2));
    engine.next['getBonds'] = [for (var i = 0; i < 9; i++) silent];
    await expectLater(store.holdings(), isFault);
  });
}
