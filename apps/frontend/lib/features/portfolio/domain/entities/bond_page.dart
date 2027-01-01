import 'package:app/features/portfolio/domain/entities/held_bond.dart';

enum GoalState { archived, completed, behind, dueSoon, onTrack }

typedef LinkedGoal = ({
  String id,
  String name,
  int savedMinor,
  GoalState state,
});

/// A goal a bond can be linked to; the months tell two of the same name apart.
typedef OpenGoal = ({String id, String name, DateTime from, DateTime to});

/// An agency lowered its rating since the purchase. [from] or [on] can be
/// missing at the source.
typedef RatingFall = ({String agency, String? from, String to, DateTime? on});

typedef AgencyRating = ({String agency, String rating});

/// The interest of one payout, in paise.
typedef Interest = ({int grossMinor, int tdsMinor, int netMinor});

enum PayoutState { paid, notForMe, due, scheduled }

/// One line of the payment list. [day] is the day the money came, or the
/// planned one.
typedef PayoutLine = ({
  DateTime month,
  DateTime day,
  PayoutState state,
  int amountMinor,
});

/// [planned] and [pending] are null when the bond has no end date or is over.
typedef PayoutCounts = ({
  int received,
  int? planned,
  int due,
  DateTime? dueSince,
  int? pending,
});

/// Everything the page of one bond shows.
class BondPage {
  const BondPage({
    required this.bond,
    required this.receivedMinor,
    required this.percentReturned,
    required this.leftMinor,
    required this.principalMinor,
    required this.quantity,
    required this.purchasedOn,
    required this.counts,
    required this.payouts,
    this.goal,
    this.xirrPercent,
    this.fall,
    this.otherRatings = const [],
    this.eachPayout,
    this.nextPayouts = 0,
    this.nextInterestMinor = 0,
    this.creditDay,
    this.listed,
    this.endsOn,
    this.factsOf,
  });

  final HeldBond bond;
  final LinkedGoal? goal;
  final int receivedMinor;

  /// Can be above 100.
  final double percentReturned;

  /// Still to get back, never below 0.
  final int leftMinor;

  /// Null while nothing was paid.
  final double? xirrPercent;
  final RatingFall? fall;
  final List<AgencyRating> otherRatings;

  /// Null when no payout is planned any more.
  final Interest? eachPayout;

  /// The scheduled payouts of the next 12 months, and their interest after TDS.
  final int nextPayouts;
  final int nextInterestMinor;
  final int principalMinor;
  final int quantity;
  final DateTime purchasedOn;
  final int? creditDay;
  final bool? listed;

  /// Null for a bond without an end date.
  final DateTime? endsOn;
  final PayoutCounts counts;

  /// From the oldest to the newest.
  final List<PayoutLine> payouts;

  /// The day the websites told these facts.
  final DateTime? factsOf;
}
