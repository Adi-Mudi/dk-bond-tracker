// The real store of the goals against an engine that answers as the contract
// says.
import 'package:app/features/goals/data/repositories/goals_store.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/entities/goal_detail.dart';
import 'package:app/features/goals/domain/repositories/goals_repository.dart';
import 'package:app/features/goals/domain/usecases/goal_draft.dart';
import 'package:app/features/goals/presentation/state/goal_form.dart';
import 'package:flutter_test/flutter_test.dart';

import '../../core/network/contract_engine.dart';

const house = GoalInput(
  name: 'House',
  start: GoalMonth.of(2027, 1),
  end: GoalMonth.of(2028, 2),
  monthly: 1000050,
);

void main() {
  late ContractEngine engine;
  late GoalsStore store;
  setUp(() {
    engine = ContractEngine();
    store = GoalsStore(engine.api());
  });

  test('FEAT060 TC3 the list holds every value, from every page', () async {
    engine.page = 2;
    final goals = await store.goals();
    expect(goals.map((goal) => goal.id), ['g1', 'g3', 'g4']);
    final goal = goals.first;
    expect(goal.name, 'Child Education Fund');
    expect(goal.start, const GoalMonth.of(2026, 7));
    expect(goal.end, const GoalMonth.of(2028, 10));
    expect(
      (goal.monthly, goal.saved, goal.target),
      (2500000, 10288000, 70000000),
    );
    expect((goal.totalMonths, goal.completed, goal.missed), (28, 1, 4));
    expect(goal.state, GoalState.behind);
  });

  test('FEAT060 TC9 each state of the engine', () async {
    for (final (status, health, state) in [
      ('active', 'behind', GoalState.behind),
      ('active', 'dueSoon', GoalState.dueSoon),
      ('active', 'onTrack', GoalState.onTrack),
      ('active', 'safe', GoalState.onTrack),
      ('achieved', 'achieved', GoalState.completed),
      ('archived', null, GoalState.archived),
    ]) {
      engine.changeGoal('g1', {'status': status, 'health': health});
      expect((await store.goals()).first.state, state);
    }
  });

  test('FEAT070 TC3 one goal with its months and bonds', () async {
    final detail = (await store.goal('g1'))!;
    expect(detail.goal.id, 'g1');
    expect(detail.before, (invested: 0, returns: 0));
    expect(detail.after, (invested: 0, returns: 90000));
    expect(detail.months.map((row) => row.state), [
      // A month before the goal was made is never missed.
      GoalMonthState.later,
      GoalMonthState.met,
      GoalMonthState.missed,
      GoalMonthState.open,
      GoalMonthState.later,
    ]);
    final met = detail.months[1];
    expect(met.month, const GoalMonth.of(2026, 9));
    expect((met.target, met.invested, met.returns), (2500000, 10000000, 72000));
    expect(met.running, 144000);
    expect(detail.totals, (
      months: 28,
      completed: 1,
      target: 70000000,
      invested: 10000000,
      returns: 288000,
    ));
    final bond = detail.bonds.single;
    expect((bond.id, bond.company), ('h1', 'Example Housing Finance Ltd'));
    expect((bond.isin, bond.interest), ('INE000S07086', 288000));
    expect(bond.coupon, 9.6);
  });

  test('FEAT070 TC21 a goal that is gone is no failure', () async {
    expect(await store.goal('unknown'), isNull);
  });

  test('FEAT060 TC19 a new goal goes out with its four values', () async {
    final saved = await store.create(house, key: 'k1');
    expect(engine.bodyOf('createGoal'), {
      'name': 'House',
      'monthlyAmount': {'amountMinor': 1000050, 'currency': 'INR'},
      'startDate': '2027-01-01',
      'endDate': '2028-02-29',
    });
    final id = (saved as GoalSaved).id;
    expect((await store.goal(id))!.goal.name, 'House');
    expect((await store.goal(id))!.goal.end, house.end);
  });

  test('FEAT060 TC20 a repeat with the same key makes one goal', () async {
    engine.next['createGoal'] = [
      (request) {
        engine.answer(request);
        return refuse(500, 'internalError')(request);
      },
    ];
    expect(await store.create(house, key: 'k1'), isA<GoalNotSaved>());
    expect(await store.create(house, key: 'k1'), isA<GoalSaved>());
    expect(engine.goals, hasLength(4));
    expect(engine.keysOf('createGoal').toSet(), {'k1'});
  });

  test('FEAT060 TC16 the same name and months', () async {
    const same = GoalInput(
      name: 'child education fund',
      start: GoalMonth.of(2026, 7),
      end: GoalMonth.of(2028, 10),
      monthly: 1,
    );
    expect(await store.create(same, key: 'k1'), isA<SameGoal>());
    engine.next['updateGoal'] = [refuse(409, 'conflict')];
    expect(await store.change('g3', same, key: 'k2'), isA<SameGoal>());
  });

  test('FEAT060 TC21 a change tells which version it was made from', () async {
    await store.goal('g1');
    expect(await store.change('g1', house, key: 'k1'), isA<GoalSaved>());
    expect(engine.of('updateGoal').last.headers['If-Match'], '"1"');
    // The answer of the change is the newest version.
    expect(await store.change('g1', house, key: 'k2'), isA<GoalSaved>());
    expect(engine.goals['g1']!['name'], 'House');
  });

  test('FEAT060 TC22 the newer values of a goal stay', () async {
    await store.goal('g1');
    engine.changeGoal('g1', {'name': 'Newer name'});
    expect(await store.change('g1', house, key: 'k1'), isA<GoalIsNewer>());
    expect(engine.goals['g1']!['name'], 'Newer name');
    await store.goal('g1');
    expect(await store.change('g1', house, key: 'k2'), isA<GoalSaved>());
  });

  test('FEAT060 TC22 a goal that is gone cannot be changed', () async {
    expect(await store.change('unknown', house, key: 'k'), isA<GoalIsNewer>());
  });

  test('FEAT060 TC20 every other refusal is told, never thrown', () async {
    for (final turn in <Turn>[
      refuse(400, 'validationError'),
      refuse(422, 'validationError', field: '/name'),
      refuse(429, 'rateLimited'),
      refuse(500, 'internalError'),
    ]) {
      engine.next['createGoal'] = [turn];
      expect(await store.create(house, key: 'k'), isA<GoalNotSaved>());
      engine.next['updateGoal'] = [turn];
      expect(await store.change('g1', house, key: 'k'), isA<GoalNotSaved>());
    }
  });

  test('FEAT070 TC16 archive and back, each with its key', () async {
    expect(await store.archive('g1', key: 'k1'), isTrue);
    expect(await store.archive('g1', key: 'k1'), isTrue);
    expect((await store.goal('g1'))!.goal.state, GoalState.archived);
    expect(await store.restore('g1', key: 'k2'), isTrue);
    expect((await store.goal('g1'))!.goal.state, GoalState.behind);
    expect(engine.keysOf('archiveGoal'), ['k1', 'k1']);
    expect(engine.keysOf('restoreGoal'), ['k2']);
  });

  test('FEAT070 TC20 an archive that fails says so', () async {
    engine.next['archiveGoal'] = [refuse(500, 'internalError')];
    expect(await store.archive('g1', key: 'k'), isFalse);
    engine.missing.add('restoreGoal');
    expect(await store.restore('g1', key: 'k'), isFalse);
  });

  test('FEAT060 TC28 no answer and a missing operation are a fault', () async {
    final isFault = throwsA(isA<GoalsFault>());
    engine.missing.add('getGoals');
    await expectLater(store.goals(), isFault);
    engine.next['getGoalDetail'] = [refuse(500, 'internalError')];
    await expectLater(store.goal('g1'), isFault);
    engine.next['getGoalDetail'] = [for (var i = 0; i < 9; i++) silent];
    await expectLater(store.goal('g1'), isFault);
  });

  test('FEAT060 TC17 a goal name needs a letter or a number', () {
    for (final (name, isRight) in [
      ('---', false),
      (' ₹ ! ', false),
      ('', false),
      ('2027', true),
      ('घर', true),
      ('- House -', true),
    ]) {
      final slips = GoalDraft(name: name).slips;
      expect(slips[GoalBox.name], isRight ? isNull : GoalSlip.needed);
    }
  });

  test('FEAT060 TC17 signs alone are marked when the box is left', () {
    GoalSlip? shown(String name) => TypedGoal(
      GoalDraft(name: name),
      left: const {GoalBox.name},
    ).shown(GoalBox.name);
    expect(shown('---'), GoalSlip.needed);
    expect(shown(' '), isNull);
  });
}
