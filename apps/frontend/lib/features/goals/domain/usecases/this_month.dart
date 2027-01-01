import 'package:app/features/goals/domain/entities/goal.dart';

const _indiaTime = Duration(hours: 5, minutes: 30);

/// The day in India at [now], as midnight UTC of that day.
DateTime indiaDay(DateTime now) {
  final there = now.toUtc().add(_indiaTime);
  return DateTime.utc(there.year, there.month, there.day);
}

/// The month in India at [now].
GoalMonth thisMonth(DateTime now) {
  final day = indiaDay(now);
  return GoalMonth.of(day.year, day.month);
}
