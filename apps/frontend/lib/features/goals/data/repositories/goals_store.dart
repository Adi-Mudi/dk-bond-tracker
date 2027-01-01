import 'dart:math';

import 'package:app/core/network/all_pages.dart';
import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart' as engine;
import 'package:app/core/utils/engine_days.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/entities/goal_detail.dart';
import 'package:app/features/goals/domain/repositories/goals_repository.dart';

/// The goals as the engine keeps them.
class GoalsStore implements GoalsRepository {
  GoalsStore(this._api);

  static const pageSize = 1000;
  static const _changedSince = 412;

  final engine.EngineApi _api;

  /// The version of each goal the owner saw last. A change tells it, so that
  /// newer values are never written over.
  final _versions = <String, String>{};

  @override
  Future<List<Goal>> goals() async {
    try {
      return await allPages((cursor) async {
        final page = (await _api.getGoals(
          cursor: cursor,
          limit: pageSize,
        )).value;
        return (
          items: [for (final goal in page.items) _goal(goal)],
          next: page.nextCursor,
        );
      });
    } on ApiFailure {
      throw const GoalsFault();
    }
  }

  @override
  Future<GoalDetail?> goal(String id) async {
    try {
      final answer = await _api.getGoalDetail(goalId: id);
      _keep(id, answer.etag);
      return _detail(answer.value);
    } on ApiFailure catch (failure) {
      if (failure.code == engine.ErrorCode.notFound) return null;
      throw const GoalsFault();
    }
  }

  @override
  Future<GoalSaveOutcome> create(GoalInput input, {required String key}) =>
      _save(
        () => _api.createGoal(
          body: engine.CreateGoalRequest(
            name: input.name,
            monthlyAmount: _money(input.monthly),
            startDate: _firstDay(input.start),
            endDate: _lastDay(input.end),
          ),
          idempotencyKey: key,
        ),
      );

  @override
  Future<GoalSaveOutcome> change(
    String id,
    GoalInput input, {
    required String key,
  }) => _save(
    () => _api.updateGoal(
      goalId: id,
      ifMatch: _versions[id],
      body: engine.UpdateGoalRequest(
        name: input.name,
        monthlyAmount: _money(input.monthly),
        startDate: _firstDay(input.start),
        endDate: _lastDay(input.end),
      ),
      idempotencyKey: key,
    ),
  );

  Future<GoalSaveOutcome> _save(
    Future<Answer<engine.Goal>> Function() call,
  ) async {
    try {
      final answer = await call();
      _keep(answer.value.id, answer.etag);
      return GoalSaved(answer.value.id);
    } on ApiFailure catch (failure) {
      return switch (failure.code) {
        engine.ErrorCode.notFound => const GoalIsNewer(),
        // 409 and 412 have the same code.
        engine.ErrorCode.conflict
            when failure.problem?.status == _changedSince =>
          const GoalIsNewer(),
        engine.ErrorCode.conflict => const SameGoal(),
        _ => const GoalNotSaved(),
      };
    }
  }

  @override
  Future<bool> archive(String id, {required String key}) =>
      _turn(() => _api.archiveGoal(goalId: id, idempotencyKey: key));

  @override
  Future<bool> restore(String id, {required String key}) =>
      _turn(() => _api.restoreGoal(goalId: id, idempotencyKey: key));

  Future<bool> _turn(Future<Answer<engine.Goal>> Function() call) async {
    try {
      final answer = await call();
      _keep(answer.value.id, answer.etag);
      return true;
    } on ApiFailure {
      return false;
    }
  }

  void _keep(String id, String? version) =>
      version == null ? _versions.remove(id) : _versions[id] = version;

  static engine.Money _money(int minor) =>
      engine.Money(amountMinor: minor, currency: 'INR');

  static String _firstDay(GoalMonth month) =>
      dayText(DateTime.utc(month.year, month.month));

  /// Day 0 of a month is the last day of the month before it.
  static String _lastDay(GoalMonth month) =>
      dayText(DateTime.utc(month.year, month.month + 1, 0));

  /// From 2026-12 or 2026-12-31.
  static GoalMonth _month(String text) {
    final day = monthFrom(text.substring(0, 7));
    return GoalMonth.of(day.year, day.month);
  }

  static Goal _goal(engine.Goal goal) => Goal(
    id: goal.id,
    name: goal.name,
    start: _month(goal.startDate),
    end: _month(goal.endDate),
    monthly: goal.monthlyAmount.amountMinor,
    saved: goal.savedAmount?.amountMinor ?? 0,
    target: goal.targetAmount.amountMinor,
    totalMonths: goal.totalMonths,
    completed: goal.completedMonths ?? 0,
    missed: goal.missedMonthsCount ?? 0,
    state: switch ((goal.status, goal.health)) {
      (engine.GoalStatus.archived, _) => GoalState.archived,
      (engine.GoalStatus.achieved, _) ||
      (_, engine.GoalHealth.achieved) => GoalState.completed,
      (_, engine.GoalHealth.behind) => GoalState.behind,
      (_, engine.GoalHealth.dueSoon) => GoalState.dueSoon,
      _ => GoalState.onTrack,
    },
  );

  static GoalDetail _detail(engine.GoalDetail detail) => GoalDetail(
    goal: _goal(detail.goal),
    before: (
      invested: detail.before.invested.amountMinor,
      returns: detail.before.returns.amountMinor,
    ),
    after: (
      invested: detail.after.invested.amountMinor,
      returns: detail.after.returns.amountMinor,
    ),
    months: [
      for (final row in detail.months)
        GoalMonthRow(
          month: _month(row.month),
          target: row.target.amountMinor,
          invested: row.invested.amountMinor,
          returns: row.returns.amountMinor,
          running: row.runningTotal.amountMinor,
          state: switch (row.state) {
            engine.GoalDetailMonthsItemState.met => GoalMonthState.met,
            engine.GoalDetailMonthsItemState.missed => GoalMonthState.missed,
            engine.GoalDetailMonthsItemState.open => GoalMonthState.open,
            // Also a month before the goal was made: nothing is asked of it.
            _ => GoalMonthState.later,
          },
        ),
    ],
    totals: (
      months: detail.totals.months,
      completed: detail.totals.completed,
      target: detail.totals.target.amountMinor,
      invested: detail.totals.invested.amountMinor,
      returns: detail.totals.returns.amountMinor,
    ),
    bonds: [
      for (final bond in detail.linkedBonds)
        LinkedBond(
          id: bond.bondId,
          company: bond.name,
          isin: bond.isin,
          interest: bond.totalInterestReceived.amountMinor,
          coupon: bond.couponPercent,
        ),
    ],
  );
}

final goalsRepositoryProvider = SharedProvider<GoalsRepository>(
  (ref) => GoalsStore(ref.watch(apiProvider)),
);

/// A new key for a write; a test gives its own.
final goalKeyProvider = SharedProvider<String Function()>(
  (ref) =>
      () => randomKey(Random.secure()),
);
