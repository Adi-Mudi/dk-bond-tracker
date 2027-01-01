import 'package:flutter/foundation.dart';

import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/goals/data/repositories/goals_store.dart';
import 'package:app/features/goals/domain/entities/goal.dart';
import 'package:app/features/goals/domain/repositories/goals_repository.dart';
import 'package:app/features/goals/domain/usecases/goal_draft.dart';
import 'package:app/features/goals/presentation/state/goals_place.dart';
import 'package:app/features/goals/presentation/state/goals_reading.dart';

/// One form as the owner left it.
@immutable
class TypedGoal {
  const TypedGoal(this.draft, {this.tried = false, this.left = const {}});

  final GoalDraft draft;

  /// Save was tapped: every slip shows.
  final bool tried;

  /// Boxes the cursor has left: their slips show, but an empty box is not
  /// "Needed" before Save.
  final Set<GoalBox> left;

  GoalSlip? shown(GoalBox box) {
    final slip = draft.slips[box];
    return tried ||
            slip == GoalSlip.endBeforeStart ||
            (left.contains(box) &&
                (slip != GoalSlip.needed ||
                    (box == GoalBox.name && draft.name.trim().isNotEmpty)))
        ? slip
        : null;
  }
}

@immutable
class GoalForms {
  const GoalForms({this.typed = const {}, this.busy = false, this.refusal});

  /// By the id of the goal; the new goal has null.
  final Map<String?, TypedGoal> typed;
  final bool busy;

  /// Why the last Save did not store the goal.
  final GoalSaveOutcome? refusal;

  TypedGoal? operator [](String? id) => typed[id];

  /// The new goal has something typed.
  bool get started => !(typed[null]?.draft.isEmpty ?? true);
}

class GoalFormController extends Store<GoalForms> {
  /// One key for one content: a repeat after a lost answer stores nothing
  /// twice.
  ({String? id, GoalInput input, String key})? _sent;

  @override
  GoalForms build() => const GoalForms();

  void _keep(String? id, TypedGoal goal) => state = GoalForms(
    typed: {...state.typed, id: goal},
    busy: state.busy,
    refusal: state.refusal,
  );

  /// Opens the form of a saved goal, with what was typed before.
  void edit(Goal goal) {
    dismiss();
    if (state[goal.id] == null) _keep(goal.id, TypedGoal(GoalDraft.of(goal)));
  }

  void type(String? id, GoalDraft draft) {
    final was = state[id];
    _keep(
      id,
      TypedGoal(draft, tried: was?.tried ?? false, left: was?.left ?? const {}),
    );
    if (state.refusal is SameGoal) dismiss();
  }

  void leave(String? id, GoalBox box) {
    final was = state[id];
    if (was == null || was.left.contains(box)) return;
    _keep(id, TypedGoal(was.draft, tried: was.tried, left: {...was.left, box}));
  }

  void dismiss() => state = GoalForms(typed: state.typed, busy: state.busy);

  /// Cancel: what was typed goes away.
  void clear(String? id) {
    _sent = null;
    state = GoalForms(typed: {...state.typed}..remove(id), busy: state.busy);
  }

  /// Shows what is missing; true when the goal can be saved.
  bool check(String? id) {
    final draft = state[id]?.draft ?? const GoalDraft();
    _keep(id, TypedGoal(draft, tried: true));
    dismiss();
    return draft.slips.isEmpty;
  }

  /// Gives back the id of the saved goal, or null. [done] is said at the end.
  Future<String?> save(String? id, {required String done}) async {
    final input = state[id]?.draft.input;
    if (state.busy || input == null) return null;
    state = GoalForms(typed: state.typed, busy: true);
    final store = ref.read(goalsRepositoryProvider);
    final key = _key(id, input);
    final outcome = id == null
        ? await store.create(input, key: key)
        : await store.change(id, input, key: key);
    if (!ref.mounted) return null;
    if (outcome is! GoalNotSaved) _sent = null;
    if (outcome is! GoalSaved) {
      state = GoalForms(typed: state.typed, refusal: outcome);
      // The next Save starts from the newest version; a goal that is gone leads
      // back to the list.
      if (outcome is GoalIsNewer && id != null) {
        ref.read(goalPageProvider.notifier).read().ignore();
      }
      return null;
    }
    await Future.wait([
      ref.read(goalListProvider.notifier).read(),
      if (id != null) ref.read(goalPageProvider.notifier).read(),
    ]);
    if (!ref.mounted) return null;
    clear(id);
    state = GoalForms(typed: state.typed);
    final place = ref.read(goalsPlaceProvider);
    // The owner can have gone to another page meanwhile.
    if (place.view == GoalsView.form && place.goalId == id) {
      final places = ref.read(goalsPlaceProvider.notifier);
      id == null ? places.start() : places.edited();
    }
    ref.read(toastProvider.notifier).show(done);
    return outcome.id;
  }

  String _key(String? id, GoalInput input) {
    final sent = _sent;
    if (sent != null && sent.id == id && sent.input == input) return sent.key;
    final key = ref.read(goalKeyProvider)();
    _sent = (id: id, input: input, key: key);
    return key;
  }
}

final goalFormProvider = StoreProvider<GoalFormController, GoalForms>(
  GoalFormController.new,
);
