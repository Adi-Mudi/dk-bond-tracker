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
}

class RatingChange {
  const RatingChange({required this.kind, this.rating, this.on});

  final ChangeKind kind;
  final String? rating;
  final DateTime? on;
}

class AgencyHistory {
  const AgencyHistory({required this.agency, required this.changes});

  final Agency agency;
  final List<RatingChange> changes;
}
