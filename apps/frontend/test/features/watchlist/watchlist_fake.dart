import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/domain/usecases/risk_wait.dart';
import 'package:app/features/watchlist/presentation/widgets/ledger_bond_row.dart';
import 'package:flutter_test/flutter_test.dart';

/// A tap on a row opens the Details of that broker (FE-D-41).
final Finder firstRow = find.byType(BondRow).first;

/// One call that writes: what was sent.
typedef Sent = ({
  String isin,
  OwnValues own,
  OwnerInput input,
  WaitGroup? confirmed,
  String key,
});

/// Stands in for the saved bonds of the engine.
class FakeWatchlist implements WatchlistRepository {
  List<LedgerPage> pages = [const LedgerPage(rows: [], watching: 0)];
  List<RatingAlert> open = [];
  Map<String, SavedBond> stored = {};

  /// The answers of save and change, one after the other; the last one stays.
  List<SaveOutcome> outcomes = [const Saved('b1')];
  List<bool> removals = [true];
  SyncOutcome synced = SyncDone(DateTime.utc(2026, 12, 27));
  Future<void> Function()? hold;
  bool broken = false;

  final saves = <Sent>[];
  final changes = <Sent>[];
  final removed = <String>[];
  final dismissed = <String>[];

  /// Alerts the engine does not dismiss.
  final refused = <String>{};
  var reads = 0;
  var syncs = 0;

  Future<T> _give<T>(T Function() answer) async {
    if (hold case final hold?) await hold();
    if (broken) throw const WatchlistFault();
    return answer();
  }

  T _next<T>(List<T> all) => all.length > 1 ? all.removeAt(0) : all.first;

  /// What was asked for, and the orders that the engine keeps.
  final lists = <({BondTier? group, LedgerSort? sort})>[];
  final sorts = <LedgerSort>[];

  @override
  Future<LedgerPage> bonds({
    String? after,
    BondTier? group,
    LedgerSort? sort,
  }) => _give(() {
    reads++;
    lists.add((group: group, sort: sort));
    final page = pages[after == null ? 0 : int.parse(after)];
    return LedgerPage(
      rows: [
        for (final bond in page.rows)
          if (group == null || bond.tier == group) bond,
      ],
      watching: page.watching,
      lowered: page.lowered,
      fresh: page.fresh,
      next: page.next,
      groups: page.groups,
      sort: sort ?? page.sort,
    );
  });

  @override
  Future<void> keepSort(LedgerSort sort) => _give(() => sorts.add(sort));

  /// The Details that were asked for.
  final shown = <String>[];

  @override
  Future<SavedBond> bond(String id) => _give(() {
    shown.add(id);
    return stored[id]!;
  });

  /// The saves that take every own value away.
  final emptiedSaves = <String>[];

  /// The bonds whose changes the owner saw; the list loses its "New".
  final seen = <String>[];

  @override
  Future<void> changesSeen(String id) => _give(() => seen.add(id));

  @override
  Future<SaveOutcome> save({
    required String isin,
    required OwnValues own,
    required OwnerInput input,
    required WaitGroup? confirmed,
    required String key,
    bool emptied = false,
  }) async {
    if (emptied) emptiedSaves.add(isin);
    saves.add((
      isin: isin,
      own: own,
      input: input,
      confirmed: confirmed,
      key: key,
    ));
    if (hold case final hold?) await hold();
    return _next(outcomes);
  }

  @override
  Future<SaveOutcome> change(
    SavedBond bond, {
    required OwnValues own,
    required OwnerInput input,
    required String key,
  }) async {
    changes.add((
      isin: bond.isin,
      own: own,
      input: input,
      confirmed: null,
      key: key,
    ));
    return _next(outcomes);
  }

  @override
  Future<bool> remove(String id) async {
    removed.add(id);
    return _next(removals);
  }

  @override
  Future<List<RatingAlert>> alerts() => _give(() => open);

  @override
  Future<bool> dismiss(String alertId) async {
    dismissed.add(alertId);
    return !refused.contains(alertId);
  }

  @override
  Future<SyncOutcome> sync() async {
    syncs++;
    if (hold case final hold?) await hold();
    return synced;
  }

  LastSync last = (at: null, failure: null);

  /// Null: the engine gives no proper answer.
  NseDays? nse = (reading: false, silent: false, latest: null);
  int nseAsked = 0;

  @override
  Future<NseDays> nseDays() async {
    nseAsked++;
    return nse ?? (throw const WatchlistFault());
  }

  @override
  Future<LastSync> lastSync() async => last;

  /// The answer of the engine to the values in the form.
  PayoutPlan Function(PlanQuestion) counts = (_) => const PayoutPlan();
  final questions = <PlanQuestion>[];

  @override
  Future<PayoutPlan> plan(PlanQuestion question) => _give(() {
    questions.add(question);
    return counts(question);
  });

  /// What is stored of the NSE days, one answer after the other.
  List<Liquidity> days = [const Liquidity()];
  final asked = <String>[];

  @override
  Future<Liquidity> liquidity(String isin) => _give(() {
    asked.add(isin);
    return _next(days);
  });
}
