import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';
import 'package:app/features/watchlist/domain/usecases/risk_wait.dart';

sealed class SaveOutcome {
  const SaveOutcome();
}

class Saved extends SaveOutcome {
  const Saved(this.id);

  final String id;
}

class AlreadyWatched extends SaveOutcome {
  const AlreadyWatched({required this.isin, this.broker});

  final String isin;
  final String? broker;
}

class CompanyWatched extends SaveOutcome {
  const CompanyWatched({required this.isin, this.company});

  final String isin;
  final String? company;
}

class BondEnded extends SaveOutcome {
  const BondEnded(this.day);

  final DateTime day;
}

/// Boxes of A, B or C are empty.
class DetailsMissing extends SaveOutcome {
  const DetailsMissing(this.boxes);

  final Set<NeededBox> boxes;
}

/// A riskier bond: the engine stores it only with the owner's confirmation.
class RiskNotConfirmed extends SaveOutcome {
  const RiskNotConfirmed(this.rating);

  final RiskyRating rating;
}

class CompanyBought extends SaveOutcome {
  const CompanyBought({this.isin, this.company});

  /// The bond that is bought already.
  final String? isin;
  final String? company;
}

/// From the Portfolio on nothing of the entry changes.
class InPortfolio extends SaveOutcome {
  const InPortfolio();
}

/// The entry was removed meanwhile, or changed by another write.
class ChangedMeanwhile extends SaveOutcome {
  const ChangedMeanwhile();
}

class SaveFailed extends SaveOutcome {
  const SaveFailed();
}

sealed class SyncOutcome {
  const SyncOutcome();
}

class SyncDone extends SyncOutcome {
  const SyncDone(this.at);

  final DateTime at;
}

class SyncTooEarly extends SyncOutcome {
  const SyncTooEarly(this.seconds);

  final int seconds;
}

class SyncFailed extends SyncOutcome {
  const SyncFailed({required this.offline, this.wait = 0});

  final bool offline;

  /// Seconds until the engine takes the next Sync.
  final int wait;
}

/// What the engine still knows of the last Sync, also after a new start.
typedef LastSync = ({DateTime? at, SyncFailed? failure});

/// What the engine knows of NSE: [silent] stays until NSE answers, [latest] is
/// the newest day with trading data on the phone.
typedef NseDays = ({bool reading, bool silent, DateTime? latest});

/// Thrown by the reading calls when the engine gave no proper answer.
class WatchlistFault implements Exception {
  const WatchlistFault();
}

/// The saved bonds, their alerts and the Sync.
abstract interface class WatchlistRepository {
  /// [group] null reads all groups, [sort] null the order that was kept.
  Future<LedgerPage> bonds({String? after, BondTier? group, LedgerSort? sort});

  /// Keeps the order for the next start of the app.
  Future<void> keepSort(LedgerSort sort);
  Future<SavedBond> bond(String id);

  /// The owner opened the Details: "New" goes away at every broker.
  Future<void> changesSeen(String id);

  /// Months left and payments for the values that stand in the form now.
  Future<PayoutPlan> plan(PlanQuestion question);

  /// What is stored of the NSE days; asks no website.
  Future<Liquidity> liquidity(String isin);

  /// [key] is the same for a repeat of the same Save, so nothing is stored
  /// twice.
  Future<SaveOutcome> save({
    required String isin,
    required OwnValues own,
    required OwnerInput input,

    /// The risk the owner confirmed in the window; null in the first try.
    required WaitGroup? confirmed,
    required String key,

    /// The owner took the last own value away: the engine drops the stored ones.
    bool emptied = false,
  });

  Future<SaveOutcome> change(
    SavedBond bond, {
    required OwnValues own,
    required OwnerInput input,
    required String key,
  });

  /// True when the entry is gone, also when it was gone before.
  Future<bool> remove(String id);

  Future<List<RatingAlert>> alerts();
  Future<bool> dismiss(String alertId);
  Future<SyncOutcome> sync();
  Future<LastSync> lastSync();
  Future<NseDays> nseDays();
}
