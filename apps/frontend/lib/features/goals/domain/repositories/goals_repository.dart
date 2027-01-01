import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/entities/goal_detail.dart';

sealed class GoalSaveOutcome {
  const GoalSaveOutcome();
}

class GoalSaved extends GoalSaveOutcome {
  const GoalSaved(this.id);

  final String id;
}

/// Another goal has the same name and the same months (409).
class SameGoal extends GoalSaveOutcome {
  const SameGoal();
}

/// The goal was changed or is gone since the owner opened it (412, 404).
class GoalIsNewer extends GoalSaveOutcome {
  const GoalIsNewer();
}

class GoalNotSaved extends GoalSaveOutcome {
  const GoalNotSaved();
}

/// Thrown by the reading calls when the engine gave no proper answer.
class GoalsFault implements Exception {
  const GoalsFault();
}

/// The goals as the engine keeps them. Every write has a key; a repeat of the
/// same write has the same key, so nothing is stored twice.
abstract interface class GoalsRepository {
  /// All goals, also the completed and the archived ones (getGoals).
  Future<List<Goal>> goals();

  /// Null when the goal is not there any more (getGoalDetail, 404).
  Future<GoalDetail?> goal(String id);

  Future<GoalSaveOutcome> create(GoalInput input, {required String key});
  Future<GoalSaveOutcome> change(
    String id,
    GoalInput input, {
    required String key,
  });

  /// True when the goal is archived, also when it was before.
  Future<bool> archive(String id, {required String key});

  /// Undo of Archive (POST /goals/{goalId}/restore).
  Future<bool> restore(String id, {required String key});
}
