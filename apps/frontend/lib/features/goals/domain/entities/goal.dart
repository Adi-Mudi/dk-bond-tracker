/// A month of the calendar; one month later is one more.
extension type const GoalMonth(int index) {
  const GoalMonth.of(int year, int month) : this(year * 12 + month - 1);

  int get year => index ~/ 12;
  int get month => index % 12 + 1;

  GoalMonth plus(int months) => GoalMonth(index + months);
}

/// The engine works it out; the app only shows it.
enum GoalState { behind, dueSoon, onTrack, completed, archived }

/// A goal as the list shows it. All money is paise.
class Goal {
  const Goal({
    required this.id,
    required this.name,
    required this.start,
    required this.end,
    required this.monthly,
    required this.saved,
    required this.target,
    required this.totalMonths,
    required this.completed,
    required this.missed,
    required this.state,
  });

  final String id;
  final String name;
  final GoalMonth start;
  final GoalMonth end;
  final int monthly;
  final int saved;
  final int target;
  final int totalMonths;

  /// Months that reached their target.
  final int completed;

  /// Months that are over and below it.
  final int missed;
  final GoalState state;

  /// Completed or archived: grey, and nothing is asked of the owner any more.
  bool get isClosed =>
      state == GoalState.completed || state == GoalState.archived;

  /// From 0 to 1. A goal of the old app can have the target 0.
  double get progress => saved >= target ? 1 : saved / target;
}

/// The four inputs of the form.
class GoalInput {
  const GoalInput({
    required this.name,
    required this.start,
    required this.end,
    required this.monthly,
  });

  final String name;
  final GoalMonth start;
  final GoalMonth end;
  final int monthly;

  @override
  bool operator ==(Object other) =>
      other is GoalInput &&
      other.name == name &&
      other.start == start &&
      other.end == end &&
      other.monthly == monthly;

  @override
  int get hashCode => Object.hash(name, start, end, monthly);
}
