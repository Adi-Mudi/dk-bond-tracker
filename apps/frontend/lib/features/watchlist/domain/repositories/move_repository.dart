import 'package:app/features/watchlist/domain/entities/bond_move.dart';

/// The answer of the engine to a move (FEAT-033 AC-6).
sealed class MoveOutcome {
  const MoveOutcome();
}

class Moved extends MoveOutcome {
  const Moved();
}

/// More than one company may get.
class MoveAboveMaximum extends MoveOutcome {
  const MoveAboveMaximum();
}

class MoveCompanyBought extends MoveOutcome {
  const MoveCompanyBought({this.isin, this.company});

  /// The bond that is bought already.
  final String? isin;
  final String? company;
}

/// The entry is not on the Watchlist any more, or the goal is gone.
class MoveNotFound extends MoveOutcome {
  const MoveNotFound();
}

/// The goal was archived or completed meanwhile.
class MoveGoalClosed extends MoveOutcome {
  const MoveGoalClosed();
}

/// Some values break a rule of the engine.
class MoveWrong extends MoveOutcome {
  const MoveWrong({this.boxes = const {}, this.lines = const {}});

  final Set<MoveBox> boxes;

  /// The places in the list of payouts that was sent.
  final Set<int> lines;
}

class MoveNotStored extends MoveOutcome {
  const MoveNotStored();
}

/// No answer came at all: the bond may be moved or not.
class MoveUnanswered extends MoveOutcome {
  const MoveUnanswered();
}

/// The bond of a question is not on the Watchlist any more.
class EntryGone implements Exception {
  const EntryGone();
}

/// What Move to Portfolio asks the engine. A reading that fails throws a
/// WatchlistFault.
abstract interface class MoveRepository {
  /// The payouts that should have come since the purchase, the oldest first.
  /// Throws [EntryGone] for a bond that was moved or removed.
  Future<OldPayouts> oldPayouts(
    String bondId, {
    required DateTime boughtOn,
    required int quantity,
    int? creditDay,
  });

  Future<List<OpenGoal>> openGoals();

  /// The same [key] with the same [move] stores it once.
  Future<MoveOutcome> move(String bondId, BondMove move, {required String key});
}
