/// A rating agency: its code, and its name when it has no code of its own.
class Agency {
  const Agency(this.code, [this.name]);

  final String code;
  final String? name;

  @override
  bool operator ==(Object other) =>
      other is Agency && other.code == code && other.name == name;

  @override
  int get hashCode => Object.hash(code, name);
}

class AgencyRating {
  const AgencyRating({required this.agency, required this.rating, this.on});

  final Agency agency;
  final String rating;
  final DateTime? on;
}

enum SignalKind { lowered, belowFirst, raised }

/// What an agency did to its own rating.
class RatingSignal {
  const RatingSignal({
    required this.agency,
    required this.kind,
    this.from,
    this.to,
    this.on,
    this.first,
  });

  final Agency agency;
  final SignalKind kind;
  final String? from;
  final String? to;
  final DateTime? on;
  final OldestRating? first;

  bool get danger => kind != SignalKind.raised;
}

class OldestRating {
  const OldestRating({required this.rating, required this.isFirst, this.on});

  final String rating;
  final DateTime? on;

  /// False when an older rating may exist that no website told.
  final bool isFirst;
}

enum ChangeKind {
  lowered,
  raised,
  firstRating,
  firstKnown,
  withdrawn,
  ratedAgain,

  /// Not a change: the agency said the same rating again.
  latest,
}

class RatingChange {
  const RatingChange({required this.kind, this.rating, this.on});

  final ChangeKind kind;
  final String? rating;
  final DateTime? on;
}

class AgencyHistory {
  const AgencyHistory({
    required this.agency,
    required this.changes,
    this.latest,
  });

  final Agency agency;
  final List<RatingChange> changes;

  /// The rating of today with its day; null when no website named a day.
  final RatingChange? latest;

  /// The rows of the window: the day of today first, then every change.
  ///
  /// A day that already stands there as Lowered or Raised comes only once.
  List<RatingChange> get rows {
    final today = latest?.on;
    if (today == null || changes.isEmpty) return changes;
    final newest = changes.first;
    final on = newest.on;
    if (on == null || on.isBefore(today)) return [latest!, ...changes];
    final onlyKnown =
        newest.kind == ChangeKind.firstRating ||
        newest.kind == ChangeKind.firstKnown;
    return on == today && onlyKnown ? [latest!, ...changes.skip(1)] : changes;
  }
}
