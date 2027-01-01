import 'dart:math' as math;

import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/entities/goal_detail.dart';

sealed class MonthPart {
  const MonthPart();
}

class ShownMonth extends MonthPart {
  const ShownMonth(this.row);

  final GoalMonthRow row;
}

/// "20 more months" stands in their place.
class HiddenMonths extends MonthPart {
  const HiddenMonths(this.count);

  final int count;
}

/// The months around [now], with the first and the last one of the goal.
List<MonthPart> shownMonths(List<GoalMonthRow> rows, GoalMonth now) {
  if (rows.isEmpty) return const [];
  final start = rows.first.month.index;
  final end = rows.last.month.index;
  final from = math.min(now.index, end) - 5;
  final to = math.max(now.index + 1, start + 2);
  final parts = <MonthPart>[];
  var hidden = 0;
  for (final row in rows) {
    final at = row.month.index;
    if (at != start && at != end && (at < from || at > to)) {
      hidden++;
      continue;
    }
    if (hidden > 0) parts.add(HiddenMonths(hidden));
    hidden = 0;
    parts.add(ShownMonth(row));
  }
  return parts;
}
