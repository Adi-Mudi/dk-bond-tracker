// traces: FEAT-060, FEAT-070, FEAT-088, FEAT-095, FEAT-098, FEAT-157
// The stores of Portfolio and Goals with the real engine and the ten example
// bonds of the locked page, on 30 Dec 2026.
import 'dart:async';
import 'dart:io';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/engine.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/network/web_client.dart' as http;
import 'package:app/core/router/amounts_shown.dart';
import 'package:app/features/goals/data/repositories/goals_store.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/repositories/goals_repository.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/repositories/portfolio_repository.dart';
import 'package:app/core/storage/lock_sign.dart';
import 'package:app/features/settings/data/repositories/app_lock_store.dart';
import 'package:app/features/settings/domain/repositories/app_lock_repository.dart';
import 'package:flutter_test/flutter_test.dart';

import 'core/network/identity_help.dart';

final isSaved = isA<PaymentSaved>();
final isNotSaved = isA<PaymentNotSaved>();

void main() {
  late Directory folder;
  late Process process;
  late EngineApi api;
  late PortfolioStore portfolio;
  late GoalsStore goals;

  setUp(() async {
    final socket = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
    final port = socket.port;
    await socket.close();
    folder = Directory.systemTemp.createTempSync('feat033-engine-');
    final line = http.EngineLine();
    final engine = Engine(
      dataDir: folder,
      port: port,
      client: line,
      newLock: (_) async => line.trust((await giveIdentity(folder)).codeUnits),
      run: (environment) async {
        process = await Process.start(
          '../../.venv/bin/python',
          ['-B', '../../tests/helpers/engine_with_example_bonds.py'],
          environment: {...environment, 'DKBT_BOOT_COUNT': '7'},
        );
        unawaited(process.stdout.drain<void>());
        unawaited(process.stderr.drain<void>());
      },
    );
    await engine.start(release: false);
    api = EngineApi(
      ApiClient(nonce: () => engine.nonce, port: port, client: line),
    );
    portfolio = PortfolioStore(api);
    goals = GoalsStore(api);
  });

  tearDown(() async {
    process.kill();
    await process.exitCode;
    folder.deleteSync(recursive: true);
  });

  // The engine has no list of the held bonds (getBonds, view=holding) and no
  // linkGoal yet, so the bonds are found by the rows of the year.
  Future<List<String>> ids() async => [
    for (final row in (await portfolio.cashflow(2026)).rows) row.bondId,
  ];

  Future<BondPage> bond(String company) async =>
      [for (final id in await ids()) await portfolio.bond(id)]
          .firstWhere((one) => one.bond.company == 'Example $company Limited');

  test(
    'FEAT157 TC19 the real engine keeps the app lock and its pause',
    () async {
      final lock = AppLockStore(api, LockSign(() async => folder));
      expect((await lock.read()).asks, isTrue);
      final paused = await lock.pause(90);
      expect((paused.isOn, paused.asks), (true, false));
      final left = paused.pausedUntil!.difference(DateTime.timestamp());
      expect(left.inMinutes, isIn([89, 90]));
      expect((await lock.read()).pausedUntil, paused.pausedUntil);
      expect((await lock.resume()).asks, isTrue);
      expect((await lock.turn(on: false)).isOn, isFalse);
      await expectLater(lock.pause(60), throwsA(isA<LockFault>()));
      expect((await lock.read()).isOn, isFalse);
      expect((await lock.turn(on: true)).asks, isTrue);
    },
  );

  test('FEAT088 TC58 the real engine gives the pages and the months', () async {
    final pages = [for (final id in await ids()) await portfolio.bond(id)];
    expect(
      {for (final one in pages) one.bond.company.split(' ')[1]: one.bond.state},
      {
        'Housing': BondState.danger,
        'Energy': BondState.danger,
        'Cement': BondState.maturing,
        'Roads': BondState.onGoing,
        'Steel': BondState.matured,
      },
    );
    final housing = await bond('Housing');
    expect(housing.receivedMinor, 288000);
    expect(housing.xirrPercent, 7.72);
    expect(housing.bond.goalName, 'Example Education');
    expect(housing.bond.payoutsDue, 1);
  });

  test('FEAT098 TC17 a payment is stored once and shows as paid', () async {
    final housing = (await bond('Housing')).bond;
    final month = DateTime.utc(2026, 12);
    final key = portfolio.newKey();
    final entry = ReceivedEntry(
      type: PaymentType.netInterest,
      amountMinor: 72000,
      tdsApplied: true,
      creditedOn: DateTime.utc(2026, 12, 15),
      remark: Remark.onTime,
    );
    expect(await portfolio.save(housing.id, month, entry, key: key), isSaved);
    expect(await portfolio.save(housing.id, month, entry, key: key), isSaved);
    expect(
      await portfolio.save(housing.id, month, entry, key: portfolio.newKey()),
      isNotSaved,
    );
    expect((await bond('Housing')).bond.state, BondState.onGoing);
    expect((await bond('Housing')).receivedMinor, 360000);
  });

  test(
    'FEAT098 TC67 TC70 the real engine: what a payment is made of, and why an '
    'exit is refused',
    () async {
      final housing = (await bond('Housing')).bond;
      final november = await portfolio.payment(
        housing.id,
        DateTime.utc(2026, 11),
      );
      final saved = november.saved! as ReceivedPayment;
      expect(
        (saved.amountMinor, saved.interestMinor, saved.tdsMinor),
        (72000, 72000, 8000),
      );
      Future<Map<PayField, Refusal>> refused(DateTime on, int proceeds) async {
        final answer = await portfolio.save(
          housing.id,
          DateTime.utc(2026, 12),
          ExitEntry(
            EarlyExit(
              on: on,
              proceedsMinor: proceeds,
              reason: ExitReason.marketSale,
              remark: 'sold',
            ),
          ),
          key: portfolio.newKey(),
        );
        return (answer as PaymentNotSaved).refused;
      }

      expect(await refused(DateTime.utc(2026, 10, 20), 9900000), {
        PayField.exitOn: Refusal.beforeSavedPayment,
      });
      expect(await refused(DateTime.utc(2026, 8), 0), {
        PayField.exitOn: Refusal.beforePurchase,
        PayField.proceeds: Refusal.notAboveZero,
      });
      expect(await refused(DateTime.utc(2027), 9900000), {
        PayField.exitOn: Refusal.inFuture,
      });
    },
  );

  test('FEAT060 TC20 a goal is made, changed and archived', () async {
    const input = GoalInput(
      name: 'New roof',
      start: GoalMonth.of(2026, 12),
      end: GoalMonth.of(2027, 11),
      monthly: 1000000,
    );
    final made = await goals.create(input, key: portfolio.newKey());
    expect(made, isA<GoalSaved>());
    final id = (await goals.goals())
        .firstWhere((one) => one.name == 'New roof')
        .id;
    expect((await goals.goal(id))!.goal.end, const GoalMonth.of(2027, 11));
    const changed = GoalInput(
      name: 'Roof',
      start: GoalMonth.of(2026, 12),
      end: GoalMonth.of(2027, 11),
      monthly: 1000000,
    );
    expect(
      await goals.change(id, changed, key: portfolio.newKey()),
      isA<GoalSaved>(),
    );
    expect(await goals.archive(id, key: portfolio.newKey()), isTrue);
    expect(await goals.restore(id, key: portfolio.newKey()), isTrue);
    expect(await goals.goal('0' * 26), isNull);
  });

  test('FEAT088 TC59 the eye is stored by the real engine', () async {
    final eye = EyeMemory(api);
    expect(await eye.read(), isFalse);
    expect(await eye.store(hidden: true), isTrue);
    expect(await eye.read(), isTrue);
  });
}
