// Every word of each list of the contract that the pages of the Portfolio and
// of the Goals read: none may be lost on the way (PG-51). The lists come from
// contracts/, so a new word of the contract makes its test red.
import 'dart:convert';
import 'dart:io';

import 'package:app/core/network/web_client.dart' as http;
import 'package:app/features/goals/data/repositories/goals_store.dart';
import 'package:app/features/goals/domain/entities/goal.dart' as goals;
import 'package:app/features/goals/domain/entities/goal_detail.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/cashflow.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/l10n/app_localizations_en.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../core/network/contract_engine.dart';

/// The list at [path] of a file of contracts/.
List<String> listOf(String file, List<String> path) {
  Object? at = jsonDecode(File('../../contracts/$file').readAsStringSync());
  for (final part in [...path, 'enum']) {
    at = at is List ? at[int.parse(part)] : (at! as Map)[part];
  }
  return (at! as List).cast<String>();
}

List<String> shared(String name) =>
    listOf('shared-conventions.json', [r'$defs', name]);

void main() {
  late ContractEngine engine;
  late PortfolioStore store;
  setUp(() {
    engine = ContractEngine();
    store = PortfolioStore(engine.api());
  });

  /// The next answer of [operation], with one thing changed.
  void change(String operation, void Function(Map<String, dynamic>) edit) =>
      engine.next[operation] = [
        (request) {
          final body =
              jsonDecode(engine.answer(request).body) as Map<String, dynamic>;
          edit(body);
          return http.Response.bytes(
            utf8.encode(jsonEncode(body)),
            200,
            headers: const {'content-type': 'application/json'},
          );
        },
      ];

  /// [read] gives for each word of the contract what [words] says.
  Future<void> walk<T>(
    List<String> contract,
    Map<String, T> words,
    Future<T> Function(String word) read,
  ) async {
    expect(words.keys, unorderedEquals(contract));
    for (final word in contract) {
      expect(await read(word), words[word], reason: word);
    }
  }

  Future<HeldBond> card(Json more) async {
    engine.bonds = [housingBond(more)];
    return (await store.holdings()).single;
  }

  Map<String, dynamic> first(Object? rows) =>
      (rows! as List).first as Map<String, dynamic>;

  test('FEAT088 TC99 each Issuer Type has its name on the page', () async {
    final text = AppLocalizationsEn();
    await walk(
      shared('IssuerType'),
      {
        'corporate_bond': (IssuerType.corporateBond, 'Corporate bond'),
        'ncd': (IssuerType.ncd, 'NCD'),
        'sdi': (IssuerType.sdi, 'SDI'),
        'government': (IssuerType.government, 'Government'),
        'fd': (IssuerType.fd, 'FD'),
        'nbfc': (IssuerType.nbfc, 'NBFC'),
      },
      (word) async {
        final type = (await card({'issuerType': word})).issuerType;
        return (type, text.issuer(type));
      },
    );
  });

  test('FEAT088 TC99 each word of a card', () async {
    await walk(shared('PayoutCycle'), const {
      'monthly': PayoutCycle.monthly,
      'quarterly': PayoutCycle.quarterly,
      'halfYearly': PayoutCycle.halfYearly,
      'annual': PayoutCycle.annual,
      'atMaturity': PayoutCycle.atMaturity,
    }, (word) async => (await card({'payoutCycle': word})).cycle);
    await walk(shared('BondStatus'), const {
      'Danger': BondState.danger,
      'Maturing': BondState.maturing,
      'On-going': BondState.onGoing,
      'Matured': BondState.matured,
    }, (word) async => (await card({'status': word})).state);
    await walk(shared('DangerReason'), const {
      'missedPayout': DangerReason.missedPayout,
      'ratingLowered': DangerReason.ratingLowered,
    }, (word) async => (await card({'dangerReason': word})).reason);
    await walk(
      shared('RatingAgency'),
      const {
        'crisil': 'CRISIL',
        'icra': 'ICRA',
        'care': 'CARE',
        'acuite': 'Acuite',
        'indiaRatings': 'India Ratings',
        'other': 'Brickwork',
      },
      (word) async => (await card({
        'agency': word,
        'agencyName': word == 'other' ? 'brickwork' : null,
      })).agency,
    );
    await walk(
      listOf('schemas/bond.json', [
        'properties',
        'payoutBlock',
        'oneOf',
        '0',
        'properties',
        'label',
      ]),
      const {
        'next': PayoutLabel.next,
        'missed': PayoutLabel.missed,
        'last': PayoutLabel.last,
      },
      (word) async => (await card({
        'payoutBlock': {'label': word, 'date': null, 'amount': null},
      })).payoutLabel,
    );
  });

  test('FEAT088 TC99 each word of the page of a bond', () async {
    await walk(
      shared('ListingStatus'),
      const {'listed': true, 'unlisted': false, 'unknown': null},
      (word) async {
        engine.bonds = [
          housingBond({'listingStatus': word}),
        ];
        return (await store.bond('h1')).listed;
      },
    );
    await walk(
      shared('PayoutState'),
      const {
        'paid': PayoutState.paid,
        'notForMe': PayoutState.notForMe,
        'due': PayoutState.due,
        'scheduled': PayoutState.scheduled,
      },
      (word) async {
        change(
          'getBondDetail',
          (body) => first(body['payouts'])['state'] = word,
        );
        return (await store.bond('h1')).payouts.first.state;
      },
    );
    await walk(
      shared('GoalStatus'),
      const {
        'active': GoalState.onTrack,
        'achieved': GoalState.completed,
        'archived': GoalState.archived,
      },
      (word) async {
        engine.changeGoal('g1', {'status': word, 'health': null});
        return (await store.bond('h1')).goal?.state;
      },
    );
    await walk(
      shared('GoalHealth'),
      const {
        'behind': GoalState.behind,
        'onTrack': GoalState.onTrack,
        'dueSoon': GoalState.dueSoon,
        'safe': GoalState.onTrack,
        'achieved': GoalState.completed,
      },
      (word) async {
        engine.changeGoal('g1', {'status': 'active', 'health': word});
        return (await store.bond('h1')).goal?.state;
      },
    );
  });

  test('FEAT095 TC28 each word of a cell of Payout Details', () async {
    await walk(
      listOf('schemas/portfolio-matrix.json', [
        ...['properties', 'rows', 'items', 'properties', 'cells', 'items'],
        ...['properties', 'kind'],
      ]),
      const {
        'due': CellKind.due,
        'sched': CellKind.scheduled,
        'paid': CellKind.paid,
        'matured': CellKind.matured,
        'none': CellKind.none,
        'notForMe': CellKind.notForMe,
      },
      (word) async {
        change(
          'getCashflowMatrix',
          (body) => first(first(body['rows'])['cells'])['kind'] = word,
        );
        return (await store.cashflow(2026)).rows.single.cells.first.kind;
      },
    );
  });

  test('FEAT098 TC90 each word of a payment, read and sent', () async {
    final november = DateTime.utc(2026, 11);
    Future<SavedPayment?> saved(Json more) async {
      engine.payments = [savedRow('h1', '2026-11', more)];
      return (await store.payment('h1', november)).saved;
    }

    Future<Object?> sent(PaymentEntry entry, String field) async {
      engine.payments = [];
      await store.save(
        'h1',
        november,
        entry,
        key: 'k-$field-${engine.seen.length}',
      );
      return engine.bodyOf('createPayment')[field];
    }

    ReceivedEntry received({
      PaymentType type = PaymentType.netInterest,
      Remark remark = Remark.onTime,
    }) => ReceivedEntry(
      type: type,
      amountMinor: 72000,
      tdsApplied: true,
      creditedOn: DateTime.utc(2026, 11, 16),
      remark: remark,
    );

    const types = {
      'interestAfterTds': PaymentType.netInterest,
      'grossInterest': PaymentType.grossInterest,
      'interestPlusPrincipal': PaymentType.interestAndPrincipal,
      'principalOnly': PaymentType.principal,
      'maturityRedemption': PaymentType.maturity,
      'earlyExit': PaymentType.earlyExit,
    };
    await walk<PaymentType?>(
      shared('PayoutType'),
      types,
      (word) async => switch (await saved({'paymentType': word})) {
        ReceivedPayment(:final type) => type,
        EarlyExit() => PaymentType.earlyExit,
        _ => null,
      },
    );
    const remarks = {
      'onTime': Remark.onTime,
      'lateBankHoliday': Remark.lateBankHoliday,
      'lateOther': Remark.lateOther,
      'tdsAdjusted': Remark.tdsAdjusted,
      'other': Remark.other,
    };
    await walk<Remark?>(
      shared('RemarksChip'),
      remarks,
      (word) async => switch (await saved({'remarksChip': word})) {
        ReceivedPayment(:final remark) => remark,
        _ => null,
      },
    );
    const reasons = {
      'secondaryMarketSale': ExitReason.marketSale,
      'issuerCallOption': ExitReason.issuerCall,
      'putExercised': ExitReason.putExercised,
      'other': ExitReason.other,
    };
    await walk<ExitReason?>(
      shared('ExitReasonChip'),
      reasons,
      (word) async => switch (await saved({
        'paymentType': 'earlyExit',
        'exitDate': '2026-11-20',
        'exitReasonChip': word,
      })) {
        EarlyExit(:final reason) => reason,
        _ => null,
      },
    );

    for (final MapEntry(:key, :value) in types.entries) {
      if (value == PaymentType.earlyExit) continue;
      expect(await sent(received(type: value), 'paymentType'), key);
    }
    for (final MapEntry(:key, :value) in remarks.entries) {
      expect(await sent(received(remark: value), 'remarksChip'), key);
    }
    for (final MapEntry(:key, :value) in reasons.entries) {
      final entry = ExitEntry(
        EarlyExit(
          on: DateTime.utc(2026, 11, 20),
          proceedsMinor: 9900000,
          reason: value,
          remark: 'sold',
        ),
      );
      expect(await sent(entry, 'exitReasonChip'), key);
    }
  });

  test('FEAT060 TC64 each word of a goal and of its months', () async {
    final store = GoalsStore(engine.api());
    await walk(
      shared('GoalStatus'),
      const {
        'active': goals.GoalState.onTrack,
        'achieved': goals.GoalState.completed,
        'archived': goals.GoalState.archived,
      },
      (word) async {
        engine.changeGoal('g1', {'status': word, 'health': null});
        return (await store.goals()).first.state;
      },
    );
    await walk(
      shared('GoalHealth'),
      const {
        'behind': goals.GoalState.behind,
        'onTrack': goals.GoalState.onTrack,
        'dueSoon': goals.GoalState.dueSoon,
        'safe': goals.GoalState.onTrack,
        'achieved': goals.GoalState.completed,
      },
      (word) async {
        engine.changeGoal('g1', {'status': 'active', 'health': word});
        return (await store.goals()).first.state;
      },
    );
    await walk(
      listOf('schemas/goal-detail.json', [
        ...['properties', 'months', 'items', 'properties', 'state'],
      ]),
      const {
        'met': GoalMonthState.met,
        'missed': GoalMonthState.missed,
        'open': GoalMonthState.open,
        'later': GoalMonthState.later,
        // A month before the goal was made: nothing is asked of it.
        'notCounted': GoalMonthState.later,
      },
      (word) async {
        change(
          'getGoalDetail',
          (body) => first(body['months'])['state'] = word,
        );
        return (await store.goal('g1'))!.months.first.state;
      },
    );
  });
}
