import 'package:flutter/foundation.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/features/goals/presentation/state/goal_form.dart';
import 'package:app/features/goals/presentation/state/goals_reading.dart';

enum GoalsView { list, form, goal }

@immutable
class GoalsPlace {
  const GoalsPlace(this.view, {this.goalId, this.visit = 0, this.leave});

  final GoalsView view;

  /// The goal of the goal page, or the one that is edited; null in a new goal.
  final String? goalId;

  /// Another number: the list starts at its top again.
  final int visit;

  /// Back from the goal leads to another page of the app, for example a bond.
  final VoidCallback? leave;
}

/// Where the owner is on the Goals tab; it stays when another tab is opened.
class GoalsPlaceController extends Store<GoalsPlace> {
  @override
  GoalsPlace build() => const GoalsPlace(GoalsView.list);

  void list() => state = GoalsPlace(GoalsView.list, visit: state.visit);

  /// The first page from its top: a second tap on the tab.
  void start() => state = GoalsPlace(GoalsView.list, visit: state.visit + 1);

  void newGoal() => state = GoalsPlace(GoalsView.form, visit: state.visit);

  void goal(String id, {VoidCallback? leave}) {
    state = GoalsPlace(
      GoalsView.goal,
      goalId: id,
      visit: state.visit,
      leave: leave,
    );
    ref.read(goalPageProvider.notifier).open(id);
  }

  void edit() => state = GoalsPlace(
    GoalsView.form,
    goalId: state.goalId,
    visit: state.visit,
    leave: state.leave,
  );

  /// From the form of a goal to its page, which is loaded already.
  void edited() => state = GoalsPlace(
    GoalsView.goal,
    goalId: state.goalId,
    visit: state.visit,
    leave: state.leave,
  );

  /// One step back; false when only the first page is left. A form that is
  /// being saved stays until the answer is there.
  bool back() {
    if (state.view == GoalsView.form && ref.read(goalFormProvider).busy) {
      return true;
    }
    switch (state) {
      case GoalsPlace(view: GoalsView.list):
        return false;
      case GoalsPlace(view: GoalsView.form, goalId: _?):
        edited();
      case GoalsPlace(view: GoalsView.goal, :final leave?):
        list();
        leave();
      case _:
        list();
    }
    return true;
  }
}

final goalsPlaceProvider = StoreProvider<GoalsPlaceController, GoalsPlace>(
  GoalsPlaceController.new,
);

/// The goal form, as the menu, "+" and Back see it.
class GoalsAdd implements AddBond {
  const GoalsAdd();

  GoalsPlaceController _place(StateReader ref) =>
      ref.read(goalsPlaceProvider.notifier);

  @override
  void open(StateReader ref) => _place(ref).newGoal();

  @override
  void close(StateReader ref) => _place(ref).start();

  @override
  bool back(StateReader ref) => _place(ref).back();

  /// Only the list has the round button.
  @override
  bool isOpen(StateReader ref) =>
      ref.watch(goalsPlaceProvider).view != GoalsView.list;
}
