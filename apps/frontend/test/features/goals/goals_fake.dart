import 'dart:async';

import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/entities/goal_detail.dart';
import 'package:app/features/goals/domain/repositories/goals_repository.dart';

/// The day of the three examples.
DateTime exampleDay() => DateTime.utc(2026, 12, 30, 6);
const thisMonth = GoalMonth.of(2026, 12);

/// A bond of the Portfolio with what it paid, month by month, in paise.
class ExampleBond {
  const ExampleBond(
    this.id,
    this.company,
    this.isin,
    this.coupon, {
    required this.invested,
    required this.bought,
    required this.each,
    required this.paid,
  });

  final String id;
  final String company;
  final String isin;
  final double? coupon;
  final int invested;
  final GoalMonth bought;
  final int each;

  /// Number of payouts, the first one in the month of the purchase.
  final int paid;

  int interestIn(GoalMonth month) {
    final at = month.index - bought.index;
    return at >= 0 && at < paid ? each : 0;
  }

  int investedIn(GoalMonth month) => month == bought ? invested : 0;
  int get interest => each * paid;
}

const housing = ExampleBond(
  'h1',
  'Example Housing Limited',
  'INE000S07086',
  9.6,
  invested: 10000000,
  bought: GoalMonth.of(2026, 8),
  each: 72000,
  paid: 4,
);
const roads = ExampleBond(
  'h3',
  'Example Roads Limited',
  'INE000U07066',
  9,
  invested: 1000000,
  bought: GoalMonth.of(2026, 11),
  each: 6750,
  paid: 2,
);
const steel = ExampleBond(
  'h4',
  'Example Steel Limited',
  'INE000W07047',
  8,
  invested: 3000000,
  bought: GoalMonth.of(2026, 1),
  each: 18000,
  paid: 11,
);

class ExampleGoal {
  ExampleGoal(this.id, this.input, {this.bonds = const [], GoalMonth? made})
    : made = made ?? input.start;

  final String id;
  GoalInput input;
  List<ExampleBond> bonds;
  final GoalMonth made;
  bool archived = false;
}

ExampleGoal education() => ExampleGoal(
  'g1',
  const GoalInput(
    name: 'Child Education Fund',
    start: GoalMonth.of(2026, 7),
    end: GoalMonth.of(2028, 10),
    monthly: 2500000,
  ),
  bonds: [housing],
);
ExampleGoal vacation() => ExampleGoal(
  'g2',
  const GoalInput(
    name: 'Family Vacation 2027',
    start: GoalMonth.of(2026, 11),
    end: GoalMonth.of(2027, 12),
    monthly: 1000000,
  ),
  bonds: [roads],
);
ExampleGoal emergency() => ExampleGoal(
  'g3',
  const GoalInput(
    name: 'Emergency Fund',
    start: GoalMonth.of(2026, 1),
    end: GoalMonth.of(2026, 6),
    monthly: 500000,
  ),
  bonds: [steel],
);

/// Stands in for the engine until its goal operations exist: the same rules,
/// the three example goals. Only tests can reach it.
class FakeGoals implements GoalsRepository {
  FakeGoals([List<ExampleGoal>? goals])
    : stored = goals ?? [education(), vacation(), emergency()];

  final List<ExampleGoal> stored;

  /// The next calls that fail.
  int failReads = 0;
  int failWrites = 0;

  /// Holds every answer back until it is completed.
  Completer<void>? wait;

  /// The name of each write with its key.
  final List<(String, String)> writes = [];
  int reads = 0;

  Future<void> _read() async {
    reads++;
    await wait?.future;
    if (failReads > 0) {
      failReads--;
      throw const GoalsFault();
    }
  }

  Future<bool> _write(String name, String key) async {
    writes.add((name, key));
    await wait?.future;
    if (failWrites == 0) return true;
    failWrites--;
    return false;
  }

  @override
  Future<List<Goal>> goals() async {
    await _read();
    return [for (final one in stored) _detail(one).goal];
  }

  @override
  Future<GoalDetail?> goal(String id) async {
    await _read();
    final found = stored.where((one) => one.id == id);
    return found.isEmpty ? null : _detail(found.first);
  }

  bool _same(GoalInput input, {String? but}) => stored.any(
    (one) =>
        one.id != but &&
        one.input.name.toLowerCase() == input.name.toLowerCase() &&
        one.input.start == input.start &&
        one.input.end == input.end,
  );

  @override
  Future<GoalSaveOutcome> create(GoalInput input, {required String key}) async {
    if (!await _write('create', key)) return const GoalNotSaved();
    if (_same(input)) return const SameGoal();
    final id = 'n${stored.length}';
    stored.add(ExampleGoal(id, input, made: thisMonth));
    return GoalSaved(id);
  }

  @override
  Future<GoalSaveOutcome> change(
    String id,
    GoalInput input, {
    required String key,
  }) async {
    if (!await _write('change', key)) return const GoalNotSaved();
    if (_same(input, but: id)) return const SameGoal();
    stored.firstWhere((one) => one.id == id).input = input;
    return GoalSaved(id);
  }

  Future<bool> _archived(String name, String id, String key, bool to) async {
    if (!await _write(name, key)) return false;
    stored.firstWhere((one) => one.id == id).archived = to;
    return true;
  }

  @override
  Future<bool> archive(String id, {required String key}) =>
      _archived('archive', id, key, true);

  @override
  Future<bool> restore(String id, {required String key}) =>
      _archived('restore', id, key, false);

  static GoalDetail _detail(ExampleGoal one) {
    final ExampleGoal(:input, :bonds) = one;
    GoalSide side(bool Function(GoalMonth) at) {
      var invested = 0;
      var returns = 0;
      for (final bond in bonds) {
        if (at(bond.bought)) invested += bond.invested;
        for (var n = 0; n < bond.paid; n++) {
          if (at(bond.bought.plus(n))) returns += bond.each;
        }
      }
      return (invested: invested, returns: returns);
    }

    final before = side((month) => month.index < input.start.index);
    final after = side((month) => month.index > input.end.index);
    final count = input.end.index - input.start.index + 1;
    var running = before.invested + before.returns;
    final months = <GoalMonthRow>[];
    for (var n = 0; n < count; n++) {
      final month = input.start.plus(n);
      final now = side((at) => at == month);
      running += now.invested + now.returns;
      final met = now.invested + now.returns >= input.monthly;
      months.add(
        GoalMonthRow(
          month: month,
          target: input.monthly,
          invested: now.invested,
          returns: now.returns,
          running: running,
          state: met
              ? GoalMonthState.met
              : month == thisMonth
              ? GoalMonthState.open
              : month.index < thisMonth.index && month.index >= one.made.index
              ? GoalMonthState.missed
              // Still to come, or over before the goal was made.
              : GoalMonthState.later,
        ),
      );
    }
    final all = side((_) => true);
    final saved = all.invested + all.returns;
    final target = input.monthly * count;
    int counted(GoalMonthState state) =>
        months.where((row) => row.state == state).length;
    final missed = counted(GoalMonthState.missed);
    return GoalDetail(
      goal: Goal(
        id: one.id,
        name: input.name,
        start: input.start,
        end: input.end,
        monthly: input.monthly,
        saved: saved,
        target: target,
        totalMonths: count,
        completed: counted(GoalMonthState.met),
        missed: missed,
        state: one.archived
            ? GoalState.archived
            : saved >= target
            ? GoalState.completed
            : missed > 0
            ? GoalState.behind
            : input.end.index - thisMonth.index <= 3
            ? GoalState.dueSoon
            : GoalState.onTrack,
      ),
      before: before,
      months: months,
      after: after,
      totals: (
        months: count,
        completed: counted(GoalMonthState.met),
        target: target,
        invested: all.invested,
        returns: all.returns,
      ),
      bonds: [
        for (final bond in bonds)
          LinkedBond(
            id: bond.id,
            company: bond.company,
            isin: bond.isin,
            coupon: bond.coupon,
            interest: bond.interest,
          ),
      ],
    );
  }
}
