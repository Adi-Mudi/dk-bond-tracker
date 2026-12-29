import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';

/// The state of a watched bond, the worst first.
enum BondTier { danger, maturing, watching, matured }

/// The order inside each group of the ledger; the engine sorts (FE-D-42).
enum LedgerSort { monthsLeft, expectedYield, company }

/// One row of the ledger: a bond at one broker, with the values that count.
class WatchedBond {
  const WatchedBond({
    required this.id,
    required this.isin,
    required this.companyKey,
    required this.tier,
    this.company,
    this.ratingLowered = false,
    this.daysLeft,
    this.expectedYield,
    this.broker,
    this.payoutCycle,
    this.maturityDate,
    this.noEndDate = false,
    this.secured,
    this.plan,
    this.grade,
    this.missing = const {},
    this.hasNews = false,
  });

  final String id;
  final String isin;
  final String companyKey;
  final String? company;
  final BondTier tier;
  final bool ratingLowered;
  final int? daysLeft;
  final double? expectedYield;
  final String? broker;
  final String? payoutCycle;
  final DateTime? maturityDate;
  final bool noEndDate;
  final bool? secured;
  final PayoutPlan? plan;
  final LiquidityGrade? grade;

  /// Empty boxes of a bond that was saved before all were needed.
  final Set<NeededBox> missing;

  /// A website changed a fact and the owner has not opened the Details since.
  final bool hasNews;
}

/// A broker that offers the bond, with the yield the owner found there.
typedef BrokerYield = ({String? broker, double? expectedYield});

class LedgerPage {
  const LedgerPage({
    required this.rows,
    required this.watching,
    this.lowered = 0,
    this.fresh = 0,
    this.next,
    this.groups = const {},
    this.sort = LedgerSort.monthsLeft,
  });

  final List<WatchedBond> rows;

  /// All watched bonds, also those on later pages.
  final int watching;

  /// Bonds with a lowered rating, also when their alert was dismissed.
  final int lowered;

  /// Bonds with new details, also those on later pages (FE-D-51).
  final int fresh;
  final String? next;

  /// How many of [watching] stand in each group.
  final Map<BondTier, int> groups;
  final LedgerSort sort;
}

/// What the owner types into the form, ready to be stored.
class OwnerInput {
  const OwnerInput({
    this.expectedYield,
    this.targetMinor,
    this.quantity,
    this.broker,
    this.note,
  });

  final double? expectedYield;
  final int? targetMinor;
  final int? quantity;
  final String? broker;
  final String? note;

  @override
  bool operator ==(Object other) =>
      other is OwnerInput &&
      other.expectedYield == expectedYield &&
      other.targetMinor == targetMinor &&
      other.quantity == quantity &&
      other.broker == broker &&
      other.note == note;

  @override
  int get hashCode =>
      Object.hash(expectedYield, targetMinor, quantity, broker, note);
}

/// Everything about one saved bond.
class SavedBond {
  const SavedBond({
    required this.id,
    required this.site,
    this.own = OwnValues.none,
    this.input = const OwnerInput(),
    this.version,
    this.plan,
    this.brokers = const [],
    this.before,
    this.hasNews = false,
  });

  final String id;

  /// The facts as the websites told them.
  final BondFacts site;
  final OwnValues own;
  final OwnerInput input;

  /// Sent back with a change, so that no newer change is lost.
  final String? version;

  /// By the values that count, the own ones included.
  final PayoutPlan? plan;

  /// All brokers of the same ISIN, the best yield first.
  final List<BrokerYield> brokers;

  /// What the websites told before their last change; only the changed facts.
  final BondFacts? before;

  /// The owner sees these changes for the first time.
  final bool hasNews;

  String get isin => site.isin;
}

/// The red card: an agency lowered the rating of a watched bond.
class RatingAlert {
  const RatingAlert({
    required this.id,
    required this.bondId,
    required this.signal,
    this.company,
  });

  final String id;
  final String bondId;
  final String? company;
  final RatingSignal signal;
}
