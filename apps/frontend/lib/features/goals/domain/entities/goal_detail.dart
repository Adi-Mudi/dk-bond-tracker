import 'package:app/features/goals/domain/entities/goal.dart';

/// met: the target is reached. missed: over and below it. open: this month.
/// later: nothing is asked of it and nothing is said about it: a month that is
/// still to come, or one that was over before the goal was made (notCounted in
/// the contract), so it is never missed.
enum GoalMonthState { met, missed, open, later }

class GoalMonthRow {
  const GoalMonthRow({
    required this.month,
    required this.target,
    required this.invested,
    required this.returns,
    required this.running,
    required this.state,
  });

  final GoalMonth month;
  final int target;
  final int invested;
  final int returns;
  final int running;
  final GoalMonthState state;

  /// What is missing to the target; never below 0.
  int get short {
    final missing = target - invested - returns;
    return missing > 0 ? missing : 0;
  }
}

/// Purchases and returns outside the months of the goal.
typedef GoalSide = ({int invested, int returns});

/// The last row of the table, with the rows Before and After in it.
typedef GoalTotals = ({
  int months,
  int completed,
  int target,
  int invested,
  int returns,
});

class LinkedBond {
  const LinkedBond({
    required this.id,
    required this.company,
    required this.isin,
    required this.interest,
    this.coupon,
  });

  final String id;
  final String company;
  final String isin;

  /// Interest received until now, in paise.
  final int interest;

  /// Null when no website and no owner told it.
  final double? coupon;
}

class GoalDetail {
  const GoalDetail({
    required this.goal,
    required this.before,
    required this.months,
    required this.after,
    required this.totals,
    required this.bonds,
  });

  final Goal goal;
  final GoalSide before;
  final List<GoalMonthRow> months;
  final GoalSide after;
  final GoalTotals totals;
  final List<LinkedBond> bonds;

  List<GoalMonthRow> get missed => [
    for (final row in months)
      if (row.state == GoalMonthState.missed) row,
  ];
}
