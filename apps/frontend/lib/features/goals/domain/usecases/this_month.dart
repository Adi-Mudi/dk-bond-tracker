import 'package:app/features/goals/domain/entities/goal.dart';

const _indiaTime = Duration(hours: 5, minutes: 30);

/// The month in India at [now].
GoalMonth thisMonth(DateTime now) {
  final there = now.toUtc().add(_indiaTime);
  return GoalMonth.of(there.year, there.month);
}
