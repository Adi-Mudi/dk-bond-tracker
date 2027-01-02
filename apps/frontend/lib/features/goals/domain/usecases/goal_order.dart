import 'package:app/features/goals/domain/entities/goal.dart';

int _group(Goal goal) => switch (goal.state) {
  GoalState.archived => 2,
  GoalState.completed => 1,
  _ => 0,
};

/// Open goals first, then completed, then archived; each by its end date.
List<Goal> inOrder(List<Goal> goals) {
  final places = [for (final (at, goal) in goals.indexed) (at, goal)];
  places.sort((a, b) {
    final group = _group(a.$2).compareTo(_group(b.$2));
    if (group != 0) return group;
    final end = a.$2.end.index.compareTo(b.$2.end.index);
    return end != 0 ? end : a.$1.compareTo(b.$1);
  });
  return [for (final (_, goal) in places) goal];
}
