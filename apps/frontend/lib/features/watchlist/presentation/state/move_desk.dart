import 'package:app/core/utils/state.dart';
import 'package:app/features/watchlist/data/repositories/move_store.dart';
import 'package:app/features/watchlist/data/repositories/watchlist_store.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/move_repository.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/presentation/state/india_day.dart';
import 'package:app/features/watchlist/presentation/state/ledger.dart';
import 'package:app/features/watchlist/presentation/state/move_draft.dart';

/// The typed values of each entry, on their own (AC-1).
class MoveDrafts {
  final _all = <String, MoveDraft>{};

  MoveDraft of(SavedBond bond) =>
      (_all[bond.id] ??= MoveDraft(bond))..bond = bond;

  MoveDraft? find(String bondId) => _all[bondId];

  void forget(String bondId) => _all.remove(bondId)?.dispose();

  void dispose() => [..._all.keys].forEach(forget);
}

final moveDraftsProvider = SharedProvider<MoveDrafts>((ref) {
  final drafts = MoveDrafts();
  ref.onDispose(drafts.dispose);
  return drafts;
});

/// The entry whose move waits while the owner is in Goals; null for none.
class MoveDetour extends Store<String?> {
  @override
  String? build() => null;

  void start(String bondId) => state = bondId;

  /// A new goal is chosen for the move that waits.
  void saved(String goalId) {
    if (state case final bondId?) {
      ref.read(moveDraftsProvider).find(bondId)?.chooseNew(goalId);
    }
  }

  void end() => state = null;
}

final moveDetourProvider = StoreProvider<MoveDetour, String?>(MoveDetour.new);

/// What comes after the tap on the button of the form.
enum MoveStep {
  /// Something in the form is wrong, or the engine did not answer.
  stay,

  /// The question or the list of old payouts.
  ask,

  /// A move whose answer was lost is stored already.
  moved,
}

/// Asks the engine for the form. It sends a move only after the question, and
/// each move once: a repeat of the same move has the same key.
class MoveDesk {
  const MoveDesk(this._ref);

  final StateLink _ref;

  MoveRepository get _store => _ref.read(moveRepositoryProvider);

  Future<void> readGoals(MoveDraft draft) async {
    try {
      draft.offer(await _store.openGoals());
    } on WatchlistFault {
      // The last known goals stay; a chosen one is checked before the question.
    }
  }

  Future<MoveStep> check(MoveDraft draft) async {
    if (draft.stage != MoveStage.ready) return MoveStep.stay;
    draft.tried();
    final today = _ref.read(indiaDayProvider);
    if (draft.slips(today).isNotEmpty) return MoveStep.stay;
    draft.run(MoveStage.reading);
    try {
      if (draft.hasGoal) {
        draft.offer(await _store.openGoals());
        if (draft.closedGoal != null) return MoveStep.stay;
      }
      if (draft.takeLostGoal()) return MoveStep.stay;
      final question = draft.question;
      final answer = await _store.oldPayouts(
        draft.bond.id,
        boughtOn: question.boughtOn,
        quantity: question.quantity,
        creditDay: question.creditDay,
      );
      draft.list(answer, question);
      return draft.slips(today).isEmpty ? MoveStep.ask : MoveStep.stay;
    } on EntryGone {
      return await _gone(draft) ? MoveStep.moved : MoveStep.stay;
    } on WatchlistFault {
      draft.fail(const MoveNotStored());
      return MoveStep.stay;
    } finally {
      draft.run(MoveStage.ready);
    }
  }

  /// The entry is not on the Watchlist. When the answer of a move was lost, its
  /// key tells if that was the reason; without the entry nothing new is stored.
  Future<bool> _gone(MoveDraft draft) async {
    if (draft.sent case (:final move, :final key) when draft.isUnanswered) {
      final answer = await _store.move(draft.bond.id, move, key: key);
      if (answer is Moved) return _moved(draft);
    }
    await _failed(draft, const MoveNotFound());
    return false;
  }

  /// The owner said yes. True when the bond is in the Portfolio.
  Future<bool> confirm(MoveDraft draft) async {
    if (draft.stage != MoveStage.ready) return false;
    final move = draft.move;
    final sent = draft.sent;
    final key = sent != null && sent.move == move
        ? sent.key
        : _ref.read(newKeyProvider)();
    draft
      ..sent = (move: move, key: key)
      ..run(MoveStage.moving);
    try {
      var answer = await _store.move(draft.bond.id, move, key: key);
      if (answer is MoveUnanswered) {
        answer = await _store.move(draft.bond.id, move, key: key);
      }
      draft.isUnanswered = answer is MoveUnanswered;
      if (answer is Moved) return _moved(draft);
      await _failed(draft, answer);
      return false;
    } finally {
      draft.run(MoveStage.ready);
    }
  }

  bool _moved(MoveDraft draft) {
    draft.isUnanswered = false;
    _ref.read(ledgerProvider.notifier).read().ignore();
    return true;
  }

  Future<void> _failed(MoveDraft draft, MoveOutcome why) async {
    draft.fail(why);
    if (why is MoveNotFound) {
      _ref.read(ledgerProvider.notifier).read().ignore();
    }
    if (draft.hasGoal && (why is MoveNotFound || why is MoveGoalClosed)) {
      await readGoals(draft);
    }
  }
}

final moveDeskProvider = SharedProvider<MoveDesk>(MoveDesk.new);
