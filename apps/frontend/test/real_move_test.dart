// traces: FEAT-033
// The store of Move to Portfolio with the real engine and the ten example
// bonds of the locked page, on 30 Dec 2026. Only this test hands the Portfolio
// to the Watchlist of the engine; app.py does it later.
import 'dart:async';
import 'dart:io';
import 'dart:math';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/generated/engine_api.dart'
    show EngineApi, WatchState;
import 'package:app/core/network/web_client.dart' as http;
import 'package:app/features/goals/data/repositories/goals_store.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/repositories/goals_repository.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/watchlist/data/repositories/move_store.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/repositories/move_repository.dart';
import 'package:app/features/watchlist/domain/usecases/payout_lines.dart';
import 'package:flutter_test/flutter_test.dart';

import 'core/network/identity_help.dart';

final isMoved = isA<Moved>();
final isNotFound = isA<MoveNotFound>();
final _signs = Random(7);

String newKey() => randomKey(_signs);

final tenth = DateTime.utc(2026, 1, 10);

void main() {
  late Directory folder;
  late Process process;
  late EngineApi api;
  late MoveStore store;
  late WatchlistStore watchlist;
  late GoalsStore goals;
  late String finance;

  setUp(() async {
    final socket = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
    final port = socket.port;
    await socket.close();
    folder = Directory.systemTemp.createTempSync('feat033-move-');
    final line = http.EngineLine();
    final engine = Engine(
      dataDir: folder,
      port: port,
      client: line,
      newLock: (_) async => line.trust((await giveIdentity(folder)).codeUnits),
      run: (environment) async {
        process = await Process.start('../../.venv/bin/python', [
          '-B',
          '../../tests/helpers/engine_with_example_bonds.py',
        ], environment: environment);
        unawaited(process.stdout.drain<void>());
        unawaited(process.stderr.drain<void>());
      },
    );
    await engine.start(release: false);
    api = EngineApi(
      ApiClient(nonce: () => engine.nonce, port: port, client: line),
    );
    store = MoveStore(api);
    watchlist = WatchlistStore(api);
    goals = GoalsStore(api);
    final rows = (await watchlist.bonds()).rows;
    finance = rows
        .firstWhere((one) => one.company == 'Example Finance Limited')
        .id;
  });

  tearDown(() async {
    process.kill();
    await process.exitCode;
    folder.deleteSync(recursive: true);
  });

  Future<List<PayoutLine>> lines({int quantity = 100, DateTime? on}) async => [
    for (final one in (await store.oldPayouts(
      finance,
      boughtOn: on ?? tenth,
      quantity: quantity,
    )).payouts)
      PayoutLine.expected(one),
  ];

  PayoutAnswer said(PayoutLine line) => line.isSellers
      ? PayoutAnswer.ofTheSeller(line.plan.month)
      : PayoutAnswer(
          line.plan.month,
          amountMinor: line.amountMinor!,
          fit: fitOf(line.amountMinor!, line.plan, 10000000)!,
        );

  BondMove move(
    List<PayoutLine> lines, {
    int invested = 10000000,
    String? goal,
    DateTime? on,
  }) => BondMove(
    quantity: 100,
    investedMinor: invested,
    boughtOn: on ?? tenth,
    brokerRef: 'Grip',
    goalId: goal,
    payouts: [
      for (final line in lines)
        if (line.isOn || line.isSellers) said(line),
    ],
  );

  Future<String> openGoal() async => (await store.openGoals()).first.id;

  Future<bool> isWatched() async =>
      (await watchlist.bonds()).rows.any((one) => one.id == finance);

  test('FEAT033 TC26 TC27 TC34 the old payouts of the real engine', () async {
    final answer = await store.oldPayouts(
      finance,
      boughtOn: tenth,
      quantity: 100,
    );
    expect(answer.maximumMinor, 10500000);
    expect(answer.payouts, hasLength(12));
    expect(answer.payouts.first.on, DateTime.utc(2026, 1, 15));
    expect({for (final one in answer.payouts) one.netMinor}, {71250});
    expect(receivedMinor(await lines()), 855000);
    expect(await lines(on: DateTime.utc(2026, 1, 15)), hasLength(11));
    expect(await lines(on: DateTime.utc(2026, 12, 15)), isEmpty);
    final half = await lines(quantity: 50);
    // Half of ₹ 791.67 is ₹ 395.84 before TDS: 39.58 goes, 356.25 stays.
    expect({for (final one in half) one.plan.netMinor}, {35625});
  });

  test('FEAT033 TC28 TC29 TC62 TC86 one key moves the bond once', () async {
    final [first, second, ...rest] = await lines();
    final whole = move([
      first.sellers(),
      second.having(typed: '700'),
      ...rest.take(9),
    ], goal: await openGoal());
    final key = newKey();
    expect(await store.move(finance, whole, key: key), isMoved);
    expect(await store.move(finance, whole, key: key), isMoved);
    expect(await store.move(finance, whole, key: newKey()), isNotFound);
    await expectLater(lines(), throwsA(isA<EntryGone>()));
    expect(await isWatched(), isFalse);

    final page = await PortfolioStore(api).bond(finance);
    // ₹ 700 and nine times ₹ 712.50; the payout of December stays due.
    expect(page.receivedMinor, 70000 + 9 * 71250);
    expect(page.bond.payoutsDue, 1);
    expect(page.bond.goalName, isNotNull);
    final held = (await api.getBonds(view: WatchState.holding)).value;
    expect(held.items.where((one) => one.id == finance), hasLength(1));
  });

  test(
    'FEAT033 TC60 what the real engine refuses stays on the Watchlist',
    () async {
      final all = await lines();
      Future<MoveOutcome> answer(BondMove one) =>
          store.move(finance, one, key: newKey());

      expect(
        await answer(move(all, invested: 10500001)),
        isA<MoveAboveMaximum>(),
      );
      final late =
          await answer(move(all, on: DateTime.utc(2026, 12, 31))) as MoveWrong;
      expect(late.boxes, {MoveBox.boughtOn});
      final twice = await answer(move([...all, all.last])) as MoveWrong;
      expect(twice.boxes, isEmpty);
      expect(twice.lines, {12});

      final goal = await openGoal();
      expect(await goals.archive(goal, key: newKey()), isTrue);
      expect(await answer(move(all, goal: goal)), isA<MoveGoalClosed>());
      expect(await answer(move(all, goal: '0' * 26)), isNotFound);
      expect(await isWatched(), isTrue);
      expect(await lines(), hasLength(12));
    },
  );

  /// Something that only a later version or a website can change.
  Future<void> change(String sql, List<String> values) async {
    final done = await Process.run('../../.venv/bin/python', [
      '-c',
      'import sqlite3, sys\n'
          'with sqlite3.connect(sys.argv[1], timeout=10) as conn:\n'
          '    found = conn.execute(sys.argv[2], sys.argv[3:]).rowcount\n'
          'sys.exit(0 if found > 0 else "changed nothing")',
      '${folder.path}/bonds.db',
      sql,
      ...values,
    ]);
    expect(done.exitCode, 0, reason: '${done.stderr}');
  }

  test(
    'FEAT033 TC60 a refused move is judged anew with the same key',
    () async {
      const company = 'Example Finance Limited';
      const ofBond =
          'FROM bond_position p JOIN bond_instrument i '
          'ON i.id = p.bond_instrument_id WHERE p.id = ?';
      Future<void> name(String known) => change(
        "UPDATE issuer_company SET company_name = nullif(?, '') "
        'WHERE id = (SELECT i.issuer_company_id $ofBond)',
        [known, finance],
      );
      Future<void> limit(int rupees) => change(
        'UPDATE app_settings SET company_limit_minor = ?',
        ['${rupees * 100}'],
      );
      final held = (await api.getBonds(view: WatchState.holding)).value;
      final bought = held.items.first.company;
      final goal = await openGoal();
      final whole = move(await lines(), goal: goal);
      final key = newKey();
      Future<MoveOutcome> again() => store.move(finance, whole, key: key);

      expect(await goals.archive(goal, key: newKey()), isTrue);
      expect(await again(), isA<MoveGoalClosed>());
      expect(await goals.restore(goal, key: newKey()), isTrue);
      await limit(50000);
      expect(await again(), isA<MoveAboveMaximum>());
      await limit(100000);
      // Each website now names a company that is bought already (DBC-03).
      await name('');
      await change(
        'INSERT INTO instrument_change (id, bond_instrument_id, '
        'data_source_id, changed_field, new_value, changed_at) '
        "SELECT '${'9' * 26}', i.id, (SELECT min(id) FROM data_source), "
        "'company_name', ?, 1798600000000 $ofBond",
        [bought, finance],
      );
      expect(await again(), isA<MoveCompanyBought>());
      expect(await isWatched(), isTrue);
      await name(company);
      expect(await again(), isMoved);
      expect(await isWatched(), isFalse);
    },
  );

  test('FEAT033 TC18 TC21 only open goals are offered', () async {
    const input = GoalInput(
      name: 'New roof',
      start: GoalMonth.of(2026, 7),
      end: GoalMonth.of(2028, 10),
      monthly: 1000000,
    );
    expect(await goals.create(input, key: newKey()), isA<GoalSaved>());
    final roof = (await store.openGoals()).firstWhere(
      (one) => one.name == 'New roof',
    );
    expect(
      (roof.from, roof.to),
      (DateTime.utc(2026, 7), DateTime.utc(2028, 10, 31)),
    );
    expect(await goals.archive(roof.id, key: newKey()), isTrue);
    final open = await store.openGoals();
    final all = await goals.goals();
    expect(
      {for (final one in open) one.id},
      {
        for (final one in all)
          if (!one.isClosed) one.id,
      },
    );
    expect(all.length, open.length + 1);
  });
}
