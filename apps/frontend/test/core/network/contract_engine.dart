// A small engine for the tests. It keeps goals, links, payments and settings in
// memory and answers as contracts/openapi.yaml says: every good answer is
// checked against the schemas first.
import 'dart:convert';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/utils/engine_days.dart';
import 'package:app/core/network/web_client.dart' as http;

import 'contract_schema.dart';
import 'web_double.dart';

typedef Json = Map<String, Object?>;

Json rupeesOf(int minor) => {'amountMinor': minor, 'currency': 'INR'};

const _plan = {
  'maturityDate': '2028-10-15',
  'noEndDate': false,
  'ended': false,
  'monthsLeft': 21,
  'daysLeft': 655,
  'endsSoon': false,
  'paymentsLeft': 22,
  'nextInterestDate': '2027-01-15',
  'nextInterestEstimated': false,
};

/// Example Housing: four payouts are paid, the one of December is missing.
Json housingBond([Json more = const {}]) => {
  'id': 'h1',
  'isin': 'INE000S07086',
  'company': 'Example Housing Finance Ltd',
  'companyKey': 'example housing finance',
  'name': 'Example Housing Finance Ltd',
  'amount': rupeesOf(10000000),
  'watchState': 'holding',
  'status': 'Danger',
  'dangerReason': 'missedPayout',
  'creditDay': 15,
  'listingStatus': 'listed',
  'createdAt': '2026-08-10T05:00:00Z',
  'updatedAt': '2026-12-20T05:00:00Z',
  'series': null,
  'exchange': null,
  'payoutBlock': {
    'label': 'missed',
    'date': '2026-12-15',
    'amount': rupeesOf(72000),
  },
  'startDate': null,
  'endDate': null,
  'tenureMonths': null,
  'maturity': null,
  'maturityDate': '2028-10-15',
  'faceValue': rupeesOf(100000),
  'rating': 'AA-',
  'agency': 'crisil',
  'agencyName': null,
  'couponPercent': 9.6,
  'expectedYieldPercent': null,
  'payoutCycle': 'monthly',
  'issuerType': 'ncd',
  'secured': true,
  'broker': 'GoldenPi',
  'purchaseDate': '2026-08-10',
  'goalId': 'g1',
  'sourceNote': null,
  'qty': 100,
  'brokerRef': 'Zerodha-Kite',
  'interestPayout': null,
  'fieldSources': null,
  'unrated': false,
  'noEndDate': false,
  'daysToMaturity': 655,
  'ownValues': null,
  'payoutPlan': _plan,
  'liquidityGrade': null,
  'missing': <Object?>[],
  'hasNewDetails': false,
  'goalName': 'Child Education Fund',
  'payoutsDue': 1,
  'ratingLowered': false,
  ...more,
};

/// Example Cement: no payout was asked for yet, and it has no goal.
Json cementBond([Json more = const {}]) => housingBond({
  'id': 'h2',
  'isin': 'INE000T07076',
  'company': 'Example Cement Ltd',
  'companyKey': 'example cement',
  'name': 'Example Cement Ltd',
  'status': 'On-going',
  'dangerReason': null,
  'payoutBlock': {
    'label': 'next',
    'date': '2027-01-15',
    'amount': rupeesOf(72000),
  },
  'broker': null,
  'brokerRef': null,
  'goalId': null,
  'goalName': null,
  'payoutsDue': 0,
  'purchaseDate': '2026-12-20',
  ...more,
});

String _two(int number) => '$number'.padLeft(2, '0');

/// One line of the payouts, planned or saved.
Json payoutLine(
  int? number,
  String month,
  String state, {
  int principal = 0,
  String? paymentId,
}) => {
  'cycleNumber': number,
  'month': month,
  'date': '$month-15',
  'state': state,
  'amount': rupeesOf(state == 'notForMe' ? 0 : 72000 + principal),
  'tds': rupeesOf(state == 'notForMe' ? 0 : 8000),
  'scheduledGross': number == null ? null : rupeesOf(80000),
  'scheduledPrincipal': number == null ? null : rupeesOf(principal),
  'expectedNet': number == null ? null : rupeesOf(72000 + principal),
  'paymentId': paymentId,
};

Json savedRow(String bond, String month, [Json more = const {}]) => {
  'id': 'p-$month',
  'bondId': bond,
  'month': month,
  'amount': rupeesOf(72000),
  'paid': true,
  'tdsApplied': true,
  'paymentType': 'interestAfterTds',
  'cycleNumber': 1,
  'scheduledGross': rupeesOf(80000),
  'expectedNet': rupeesOf(72000),
  'interest': rupeesOf(80000),
  'principal': rupeesOf(0),
  'tds': rupeesOf(8000),
  'creditDate': '$month-15',
  'remarksChip': 'onTime',
  'note': null,
  'exitDate': null,
  'liquidationProceeds': null,
  'exitReasonChip': null,
  'exitRemark': null,
  'updatedAt': '2026-12-20T05:00:00Z',
  'notForMe': false,
  ...more,
};

Json goalRow(String id, String name, [Json more = const {}]) => {
  'id': id,
  'name': name,
  'monthlyAmount': rupeesOf(2500000),
  'startDate': '2026-07-01',
  'endDate': '2028-10-31',
  'totalMonths': 28,
  'targetAmount': rupeesOf(70000000),
  'savedAmount': rupeesOf(10288000),
  'note': null,
  'status': 'active',
  'health': 'behind',
  'completedMonths': 1,
  'missedMonthsCount': 4,
  'paceText': null,
  'updatedAt': '2026-12-20T05:00:00Z',
  ...more,
};

/// An answer, or a throw: the engine does not answer.
typedef Turn = http.Response Function(http.Request request);

http.Response _json(Object? body, int status, [Map<String, String>? more]) =>
    http.Response.bytes(
      utf8.encode(jsonEncode(body)),
      status,
      headers: {
        'content-type': status < 400
            ? 'application/json'
            : 'application/problem+json',
        ...?more,
      },
    );

/// The answer that stands in the contract for a failure.
Turn refuse(
  int status,
  String code, {
  String? field,
  String message = 'This value does not fit.',
  Map<String, String> headers = const {},
}) => (_) {
  final body = {
    'code': code,
    'title': 'Refused',
    'status': status,
    'correlationId': 'c-1',
    if (field != null)
      'errors': [
        {'field': field, 'message': message},
      ],
  };
  _mustFit('problem', body);
  return _json(body, status, headers);
};

Never silent(http.Request request) => throw http.ClientException('no answer');

void _mustFit(String schema, Object? body) {
  final wrong = wrongIn(schema, body);
  if (wrong.isNotEmpty) throw StateError('not the contract: $wrong');
}

class ContractEngine {
  ContractEngine() {
    bonds = [housingBond(), cementBond()];
    goals = {
      'g1': goalRow('g1', 'Child Education Fund'),
      'g3': goalRow('g3', 'Emergency Fund', {
        'status': 'achieved',
        'health': 'achieved',
      }),
      'g4': goalRow('g4', 'Old Fund', {'status': 'archived', 'health': null}),
    };
  }

  static const nonce = 'the-nonce';

  late List<Json> bonds;
  late Map<String, Json> goals;

  /// The saved payments of Example Housing, the newest first.
  List<Json> payments = [
    for (final month in [11, 10, 9, 8])
      savedRow('h1', '2026-${_two(month)}', {'cycleNumber': month - 7}),
  ];
  bool hideAmounts = false;
  bool startupHideAmounts = false;
  bool lockOn = true;
  DateTime? lockPausedUntil;
  DateTime Function() clock = DateTime.timestamp;
  String fetchedAt = '2026-12-28T20:00:00Z';

  /// The most items of one page.
  int page = 1000;

  /// Operations that this engine does not have yet.
  final Set<String> missing = {};

  /// The next answers of an operation, before the usual one.
  final Map<String, List<Turn>> next = {};
  final List<http.Request> seen = [];
  final _versions = <String, int>{};
  final _answers = <String, ({String asked, http.Response answer})>{};

  EngineApi api({http.Client? client}) => EngineApi(
    ApiClient(
      door: () => (port: 5000, nonce: nonce),
      pause: (_) async {},
      client: client ?? MockClient((request) async => answer(request)),
    ),
  );

  Iterable<http.Request> of(String operation) =>
      seen.where((request) => _name(request) == operation);

  List<String?> keysOf(String operation) => [
    for (final request in of(operation)) request.headers['Idempotency-Key'],
  ];

  Json bodyOf(String operation) =>
      jsonDecode(of(operation).last.body) as Map<String, dynamic>;

  /// Somebody else changed the goal.
  void changeGoal(String id, Json more) {
    goals[id] = {...goals[id]!, ...more};
    _versions[id] = (_versions[id] ?? 1) + 1;
  }

  String _tag(String id) => '"${_versions[id] ?? 1}"';

  static String _name(http.Request request) =>
      switch ((request.method, request.url.pathSegments)) {
        ('GET', ['bonds']) => 'getBonds',
        ('GET', ['bonds', _, 'detail']) => 'getBondDetail',
        ('GET', ['bonds', _, 'payments']) => 'getPayments',
        ('POST', ['bonds', _, 'payments']) => 'createPayment',
        ('POST', ['bonds', _, 'goal']) => 'linkGoal',
        ('POST', ['bonds', _, 'refresh']) => 'refreshBondFacts',
        ('GET', ['portfolio', 'cashflow']) => 'getCashflowMatrix',
        ('GET', ['goals']) => 'getGoals',
        ('POST', ['goals']) => 'createGoal',
        ('GET', ['goals', _]) => 'getGoalDetail',
        ('PATCH', ['goals', _]) => 'updateGoal',
        ('POST', ['goals', _, 'archive']) => 'archiveGoal',
        ('POST', ['goals', _, 'restore']) => 'restoreGoal',
        ('GET', ['prefs']) => 'getPrefs',
        ('PATCH', ['prefs']) => 'updatePrefs',
        _ => 'other',
      };

  http.Response answer(http.Request request) {
    seen.add(request);
    final operation = _name(request);
    if (request.headers['X-DKBT-Nonce'] != nonce) {
      return refuse(401, 'authRequired')(request);
    }
    if (operation == 'other' || missing.contains(operation)) {
      return refuse(404, 'notFound')(request);
    }
    if (next[operation] case final turns? when turns.isNotEmpty) {
      return turns.removeAt(0)(request);
    }
    if (request.method == 'GET') return _do(operation, request);
    final key = request.headers['Idempotency-Key'];
    if (key == null) return refuse(400, 'validationError')(request);
    final asked = '${request.method} ${request.url.path} ${request.body}';
    if (_answers[key] case final before?) {
      return before.asked == asked
          ? before.answer
          : refuse(422, 'validationError')(request);
    }
    final answer = _do(operation, request);
    if (answer.statusCode < 300) {
      _answers[key] = (asked: asked, answer: answer);
    }
    return answer;
  }

  http.Response _do(String operation, http.Request request) {
    final id = request.url.pathSegments.elementAtOrNull(1) ?? '';
    final body = request.body.isEmpty
        ? const <String, dynamic>{}
        : jsonDecode(request.body) as Map<String, dynamic>;
    return switch (operation) {
      'getBonds' => _bonds(request),
      'getBondDetail' => _ofBond(id, _detail),
      'getPayments' => _page(request, [
        for (final one in payments)
          if (one['bondId'] == id) one,
      ], 'payment'),
      'createPayment' => _pay(id, body),
      'linkGoal' => _link(id, body['goalId']! as String),
      'refreshBondFacts' => _ofBond(id, (_) => _good('sync-result', _synced)),
      'getCashflowMatrix' => _matrix(request.url.queryParameters['cy']!),
      'getGoals' => _page(
        request,
        [...goals.values],
        'goal',
        more: {
          'total': goals.length,
          'counts': {
            for (final one in ['all', 'active', 'achieved', 'archived']) one: 0,
          },
        },
      ),
      'createGoal' => _newGoal(body),
      'getGoalDetail' => _ofGoal(id, _goalDetail),
      'updateGoal' => _ofGoal(id, (goal) => _edit(id, body, request)),
      'archiveGoal' => _ofGoal(
        id,
        (_) => _turn(id, {'status': 'archived', 'health': null}),
      ),
      'restoreGoal' => _ofGoal(
        id,
        (_) => _turn(id, {'status': 'active', 'health': 'behind'}),
      ),
      'getPrefs' => _prefs(),
      'updatePrefs' => _keep(body),
      _ => throw StateError(operation),
    };
  }

  http.Response _good(
    String schema,
    Object? body, {
    int status = 200,
    String? tag,
  }) {
    _mustFit(schema, body);
    return _json(body, status, {'etag': ?tag});
  }

  http.Response _ofBond(String id, http.Response Function(Json bond) answer) =>
      switch (bonds.where((one) => one['id'] == id).firstOrNull) {
        final bond? => answer(bond),
        null => refuse(404, 'notFound')(seen.last),
      };

  http.Response _ofGoal(String id, http.Response Function(Json goal) answer) =>
      switch (goals[id]) {
        final goal? => answer(goal),
        null => refuse(404, 'notFound')(seen.last),
      };

  http.Response _page(
    http.Request request,
    List<Json> all,
    String schema, {
    Json more = const {},
  }) {
    for (final one in all) {
      _mustFit(schema, one);
    }
    final asked = request.url.queryParameters;
    final from = int.parse(asked['cursor'] ?? '0');
    final most = int.parse(asked['limit'] ?? '50').clamp(1, page);
    final end = from + most;
    return _json({
      'items': [...all.skip(from).take(most)],
      'nextCursor': end < all.length ? '$end' : null,
      ...more,
    }, 200);
  }

  http.Response _bonds(http.Request request) {
    if (request.url.queryParameters['view'] != 'holding') {
      return refuse(400, 'validationError')(request);
    }
    return _page(
      request,
      [for (final one in bonds) _ofToday(one)],
      'bond',
      more: {
        'sort': 'monthsLeft',
        'counts': {
          for (final one in [
            'all',
            'danger',
            'maturing',
            'onGoing',
            'matured',
            'newDetails',
            'ratingLowered',
            'watching',
            'holding',
            'heldDanger',
            'heldOnGoing',
            'activeAccruing',
            'maturingRedeemed',
          ])
            one: 0,
        },
      },
    );
  }

  /// Months 1 to 27 from August 2026 to October 2028.
  List<Json> _lines(Json bond) {
    final saved = {
      for (final one in payments)
        if (one['bondId'] == bond['id']) one['month']: one,
    };
    final isFinished = saved.values.any(
      (one) => ['earlyExit', 'maturityRedemption'].contains(one['paymentType']),
    );
    // A payout until the day of an early exit is still due.
    final soldOn = saved.values.map((one) => one['exitDate']).nonNulls;
    bool isOver(String month) =>
        isFinished &&
        (soldOn.isEmpty || '$month-15'.compareTo('${soldOn.first}') > 0);
    // The sale or the maturity that ended the bond stands last.
    bool ends(String month) => [
      'earlyExit',
      'maturityRedemption',
    ].contains(saved[month]?['paymentType']);
    final lines = [
      for (var number = 1; number <= 27; number++)
        if ('${2026 + (number + 6) ~/ 12}-${_two((number + 6) % 12 + 1)}'
            case final month)
          if (saved[month] case final row?)
            {
              ...payoutLine(
                number,
                month,
                row['notForMe'] == true ? 'notForMe' : 'paid',
                paymentId: row['id']! as String,
              ),
              if (row['notForMe'] != true) ...{
                'date': row['exitDate'] ?? row['creditDate'] ?? '$month-15',
                'amount': row['amount'],
              },
            }
          else if (!isOver(month))
            if (bond['id'] == 'h1' || number > 5)
              payoutLine(
                number,
                month,
                month.compareTo('2026-12') <= 0 ? 'due' : 'scheduled',
                principal: number == 27 ? 10000000 : 0,
              ),
    ];
    return [
      for (final isEnd in [false, true])
        for (final one in lines)
          if (ends('${one['month']}') == isEnd) one,
    ];
  }

  /// A maturity or an early exit finishes the bond, and its payout is the last.
  Json _ofToday(Json bond) {
    final isOver = payments.any(
      (one) =>
          one['bondId'] == bond['id'] &&
          {'maturityRedemption', 'earlyExit'}.contains(one['paymentType']),
    );
    if (!isOver) return bond;
    final lines = _lines(bond);
    final missed = lines.where((one) => one['state'] == 'due').firstOrNull;
    final last = missed ?? lines.last;
    return {
      ...bond,
      'status': 'Matured',
      'dangerReason': null,
      'payoutBlock': {
        'label': missed == null ? 'last' : 'missed',
        'date': last['date'],
        'amount': last['amount'],
      },
    };
  }

  http.Response _detail(Json bond) {
    final lines = _lines(bond);
    int count(String state) =>
        lines.where((one) => one['state'] == state).length;
    final goal = goals[bond['goalId']];
    final each = {
      'interest': rupeesOf(80000),
      'tds': rupeesOf(8000),
      'net': rupeesOf(72000),
    };
    return _good('bond-detail', {
      'bond': _ofToday(bond),
      'facts': {
        'isin': bond['isin'],
        'company': bond['company'],
        'couponPercent': 9.6,
        'payoutCycle': 'monthly',
        'faceValue': rupeesOf(100000),
        'rating': bond['rating'],
        'ratingAgency': bond['agency'],
        'issuerType': 'ncd',
        'secured': true,
        'listingStatus': 'listed',
        'maturityDate': '2028-10-15',
        'source': 'nsdl',
        'fetchedAt': fetchedAt,
      },
      'returnsOverview': {
        'invested': rupeesOf(10000000),
        'received': rupeesOf(288000),
        'percentReturned': 2.88,
        'remaining': rupeesOf(9712000),
        'xirrPercent': 8.91,
      },
      'ratingAudit': {
        'state': 'mismatch',
        'bondRating': 'AA-',
        'agencyRating': 'AA',
        'note': null,
      },
      'nextPayout': null,
      'recentReceipts': <Object?>[],
      'paymentsMiniLedger': <Object?>[],
      'payouts': lines,
      'payoutCounts': {
        'paid': count('paid'),
        'notForMe': count('notForMe'),
        'due': count('due'),
        'scheduled': count('scheduled'),
        'total': 27,
        'firstDueDate': count('due') == 0 ? null : '2026-12-15',
      },
      'eachPayout': each,
      'next12Months': {'payouts': 12, 'netInterest': rupeesOf(864000)},
      'goal': goal == null
          ? null
          : {
              'id': goal['id'],
              'name': goal['name'],
              'savedAmount': goal['savedAmount'],
              'status': goal['status'],
              'health': goal['health'],
            },
      'ratingSincePurchase': {
        'agency': 'care',
        'agencyName': null,
        'from': 'AA-',
        'to': 'A+',
        'changedOn': '2026-11-20',
      },
      'otherAgencies': [
        {'agency': 'other', 'agencyName': 'brickwork ratings', 'rating': 'AA'},
      ],
    });
  }

  http.Response _pay(String id, Json body) => _ofBond(id, (bond) {
    bool isTaken(String month) =>
        payments.any((one) => one['bondId'] == id && one['month'] == month);
    var month = body['month']! as String;
    // An early exit goes to the next free month.
    while (body['paymentType'] == 'earlyExit' && isTaken(month)) {
      month = monthText(monthFrom(month).add(const Duration(days: 31)));
    }
    if (isTaken(month)) return refuse(409, 'conflict')(seen.last);
    const kinds = [
      {
        'month',
        'amount',
        'paymentType',
        'tdsApplied',
        'creditDate',
        'remarksChip',
      },
      {
        'month',
        'paymentType',
        'exitDate',
        'liquidationProceeds',
        'exitReasonChip',
        'exitRemark',
      },
      {'month', 'notForMe'},
    ];
    final sent = body.keys.toSet()..remove('note');
    if (!kinds.any(
      (one) => one.length == sent.length && one.containsAll(sent),
    )) {
      return refuse(422, 'validationError', field: '/month')(seen.last);
    }
    final isForSeller = body['notForMe'] == true;
    final row = savedRow(id, month, {
      ...body,
      'month': month,
      'amount': body['amount'] ?? body['liquidationProceeds'] ?? rupeesOf(0),
      if (isForSeller || body['paymentType'] == 'earlyExit') ...{
        'remarksChip': null,
        'creditDate': null,
        'interest': null,
        'tds': null,
      },
      if (isForSeller) 'paymentType': null,
    });
    payments = [row, ...payments];
    return _good('payment', row, status: 201, tag: '"1"');
  });

  http.Response _link(String id, String goal) => _ofBond(id, (bond) {
    if (bond['goalId'] != null) return refuse(409, 'conflict')(seen.last);
    return _ofGoal(goal, (found) {
      if (found['status'] != 'active') {
        return refuse(422, 'validationError', field: '/goalId')(seen.last);
      }
      final linked = {...bond, 'goalId': goal, 'goalName': found['name']};
      bonds = [for (final one in bonds) one['id'] == id ? linked : one];
      return _good('bond', linked);
    });
  });

  Json get _synced => {
    'state': 'success',
    'success': true,
    'lastFetched': '2026-12-30T05:00:00Z',
    'stale': false,
    'error': null,
    'done': 1,
    'total': 1,
    'failed': 0,
    'failure': null,
    'waitSeconds': 0,
    'nseReading': false,
    'nseSilent': false,
    'latestTradingDay': null,
  };

  http.Response _matrix(String year) {
    Json cell(String month, String kind) => {
      'month': month,
      'kind': kind,
      'date': kind == 'none' ? null : '$month-15',
      'amount': kind == 'none' ? null : rupeesOf(72000),
      'cycleNumber': null,
      'scheduledGross': null,
      'expectedNet': null,
      'paymentId': null,
      'tds': kind == 'none' ? null : rupeesOf(8000),
      'scheduledPrincipal': null,
    };
    final months = year == '2026'
        ? [
            '2026-12', '2027-01', '2027-02', '2027-03', //
            for (var month = 11; month > 0; month--) '2026-${_two(month)}',
          ]
        : [for (var month = 1; month <= 12; month++) '$year-${_two(month)}'];
    String kindOf(String month) => switch (month) {
      '2026-12' => 'due',
      _ when month.startsWith('2026') =>
        month.compareTo('2026-08') < 0 ? 'none' : 'paid',
      _ => 'sched',
    };
    return _good('portfolio-matrix', {
      'cy': year,
      'months': months,
      'rows': [
        {
          'bondId': 'h1',
          'issuer': 'Example Housing Finance Ltd',
          'isin': 'INE000S07086',
          'status': 'Danger',
          'rating': 'AA-',
          'ratingLowered': false,
          'purchaseDate': '2026-08-10',
          'lastMonth': '2028-10',
          'cells': [for (final month in months) cell(month, kindOf(month))],
        },
      ],
      'totalInflow': <Object?>[],
      'years': ['2026', '2027', '2028'],
    });
  }

  http.Response _newGoal(Json body) {
    bool isSame(Json goal) =>
        '${goal['name']}'.toLowerCase() == '${body['name']}'.toLowerCase() &&
        ['startDate', 'endDate'].every(
          (day) =>
              '${goal[day]}'.substring(0, 7) == '${body[day]}'.substring(0, 7),
        );
    if (goals.values.any(isSame)) return refuse(409, 'conflict')(seen.last);
    final id = 'g${goals.length + 10}';
    goals[id] = goalRow(id, '${body['name']}', body);
    return _good('goal', goals[id], status: 201, tag: _tag(id));
  }

  http.Response _edit(String id, Json body, http.Request request) {
    final wanted = request.headers['If-Match'];
    if (wanted != null && wanted != _tag(id)) {
      return refuse(412, 'conflict')(request);
    }
    return _turn(id, body);
  }

  http.Response _turn(String id, Json more) {
    changeGoal(id, more);
    return _good('goal', goals[id], tag: _tag(id));
  }

  http.Response _goalDetail(Json goal) {
    Json side(int returns) => {
      'invested': rupeesOf(0),
      'returns': rupeesOf(returns),
      'runningTotal': rupeesOf(returns),
    };
    return _good('goal-detail', {
      'goal': goal,
      'before': side(0),
      'after': side(90000),
      'missedMonthsCount': 1,
      'months': [
        for (final (i, state) in [
          'notCounted',
          'met',
          'missed',
          'open',
          'later',
        ].indexed)
          {
            'month': '2026-${_two(i + 8)}',
            'target': rupeesOf(2500000),
            'invested': rupeesOf(state == 'met' ? 10000000 : 0),
            'returns': rupeesOf(72000),
            'runningTotal': rupeesOf(72000 * (i + 1)),
            'state': state,
          },
      ],
      'totals': {
        'months': 28,
        'completed': 1,
        'target': rupeesOf(70000000),
        'invested': rupeesOf(10000000),
        'returns': rupeesOf(288000),
      },
      'linkedBonds': [
        for (final bond in bonds)
          if (bond['goalId'] == goal['id'])
            {
              'bondId': bond['id'],
              'name': bond['company'],
              'isin': bond['isin'],
              'totalInterestReceived': rupeesOf(288000),
              'couponPercent': 9.6,
            },
      ],
    }, tag: _tag('${goal['id']}'));
  }

  http.Response _prefs() => _good('prefs', {
    'hideAmounts': hideAmounts,
    'startupHideAmounts': startupHideAmounts,
    'emailAddress': null,
    'autoFetchLastSyncedAt': null,
    'lastBackupAt': null,
    'snapshotStatus': null,
    'notificationRetentionDays': null,
    'systemInformation': null,
    'biometricLock': lockOn,
    'lockTimeout': 'immediate',
    'lockPausedUntil': (lockPausedUntil?.isAfter(clock()) ?? false)
        ? lockPausedUntil!.toIso8601String()
        : null,
    'alertPayout': true,
    'alertRating': true,
    'alertSync': true,
    'emailAlert': false,
    'autoFetch': false,
    'autoFetchComingSoon': true,
    'gmailConnected': false,
    'driveConnected': false,
    'extraLockOn': false,
    'driveEmailAddress': null,
    'lastEmailSentAt': null,
    'watchlistAutoDeleteDays': 3,
  }, tag: '"1"');

  http.Response _keep(Json body) {
    const known = {
      'hideAmounts',
      'startupHideAmounts',
      'biometricLock',
      'lockPauseMinutes',
    };
    final on = body['biometricLock'] as bool? ?? lockOn;
    final pause = body['lockPauseMinutes'] as int?;
    if (body.keys.any((name) => !known.contains(name)) ||
        (pause != null && (!on || pause < 1 || pause > 1440))) {
      return refuse(422, 'validationError')(seen.last);
    }
    hideAmounts = body['hideAmounts'] as bool? ?? hideAmounts;
    if (body.keys.any((name) => name.contains('ock'))) {
      lockOn = on;
      lockPausedUntil = pause == null
          ? null
          : clock().add(Duration(minutes: pause));
    }
    return _prefs();
  }
}
