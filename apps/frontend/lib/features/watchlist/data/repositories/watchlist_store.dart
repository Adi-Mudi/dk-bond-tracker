import 'dart:math';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart'
    hide Liquidity, OwnValues, PayoutPlan;
import 'package:app/core/utils/state.dart';
import 'package:app/features/watchlist/data/repositories/engine_words.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart'
    show Liquidity;
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';
import 'package:app/features/watchlist/domain/usecases/risk_wait.dart';

/// The saved bonds as the engine keeps them.
class WatchlistStore implements WatchlistRepository {
  const WatchlistStore(this._api, {this.pause = Future<void>.delayed});

  static const pageSize = 100;
  static const _ask = Duration(seconds: 1);
  static const _longestSync = 600;
  static const _defaultWait = Duration(seconds: 60);

  final EngineApi _api;
  final Future<void> Function(Duration) pause;

  Future<T> _read<T>(Future<T> Function() call) async {
    try {
      return await call();
    } on ApiFailure {
      throw const WatchlistFault();
    }
  }

  @override
  Future<void> keepSort(LedgerSort sort) => _read(
    () => _api.setWatchSort(
      body: SetWatchSortRequest(sort: WatchSort.parse(sort.name)),
    ),
  );

  @override
  Future<LedgerPage> bonds({
    String? after,
    BondTier? group,
    LedgerSort? sort,
  }) => _read(() async {
    final page = (await _api.getBonds(
      view: WatchState.watching,
      status: switch (group) {
        BondTier.danger => BondStatus.danger,
        BondTier.maturing => BondStatus.maturing,
        BondTier.watching => BondStatus.onGoing,
        BondTier.matured => BondStatus.matured,
        null => null,
      },
      sort: sort == null ? null : WatchSort.parse(sort.name),
      cursor: after,
      limit: pageSize,
    )).value;
    final counts = page.counts;
    return LedgerPage(
      rows: [for (final bond in page.items) _row(bond)],
      watching: counts.watching,
      lowered: counts.ratingLowered,
      fresh: counts.newDetails,
      next: page.nextCursor,
      groups: {
        BondTier.danger: counts.danger,
        BondTier.maturing: counts.maturing,
        BondTier.watching: counts.onGoing,
        BondTier.matured: counts.matured,
      },
      sort:
          LedgerSort.values.asNameMap()[page.sort.wire] ??
          LedgerSort.monthsLeft,
    );
  });

  static WatchedBond _row(Bond bond) {
    final days = bond.daysToMaturity;
    return WatchedBond(
      id: bond.id,
      isin: bond.isin,
      companyKey: bond.companyKey,
      company: _words(bond.company),
      tier: switch (bond.status) {
        BondStatus.danger => BondTier.danger,
        BondStatus.matured => BondTier.matured,
        _ when days != null && days < 0 => BondTier.matured,
        BondStatus.maturing => BondTier.maturing,
        _ => BondTier.watching,
      },
      ratingLowered: bond.dangerReason?.value == DangerReason.ratingLowered,
      daysLeft: days,
      expectedYield: bond.expectedYieldPercent,
      broker: _words(bond.broker),
      payoutCycle: bond.payoutCycle?.wire,
      maturityDate: dayOf(bond.maturityDate),
      noEndDate: bond.noEndDate,
      secured: bond.secured,
      plan: _plan(bond),
      grade: gradeOf(bond.liquidityGrade),
      missing: boxesOf(bond.missing),
      hasNews: bond.hasNewDetails,
    );
  }

  static PayoutPlan? _plan(Bond bond) => switch (bond.payoutPlan) {
    final plan? => planOf(plan),
    null => null,
  };

  static String? _words(String? text) =>
      (text ?? '').trim().isEmpty ? null : text;

  @override
  Future<SavedBond> bond(String id) => _read(() async {
    final answer = await _api.getWatchDetail(bondId: id);
    final WatchDetail(:bond, :facts, :brokers, :before) = answer.value;
    return SavedBond(
      id: bond.id,
      site: factsOf(facts),
      own: ownOf(bond.ownValues),
      input: OwnerInput(
        expectedYield: bond.expectedYieldPercent,
        targetMinor: bond.amount?.amountMinor,
        quantity: bond.qty,
        broker: _words(bond.broker),
        note: _words(bond.sourceNote),
      ),
      version: answer.etag,
      plan: _plan(bond),
      brokers: [
        for (final one in brokers)
          (broker: _words(one.broker), expectedYield: one.expectedYieldPercent),
      ],
      before: beforeOf(bond.isin, before),
      hasNews: bond.hasNewDetails,
    );
  });

  @override
  Future<void> changesSeen(String id) =>
      _read(() => _api.markChangesSeen(bondId: id));

  @override
  Future<PayoutPlan> plan(PlanQuestion question) => _read(
    () async => planOf(
      (await _api.getWatchMonths(
        isin: question.isin,
        payoutCycle: switch (question.payoutCycle) {
          final cycle? => PayoutCycle.parse(cycle),
          null => null,
        },
        maturityDate: dayToSend(question.maturityDate),
        noEndDate: question.noEndDate,
        creditDay: question.creditDay,
        couponPercent: question.couponPercent,
      )).value,
    ),
  );

  @override
  Future<Liquidity> liquidity(String isin) => _read(
    () async => liquidityOf((await _api.getLiquidity(isin: isin)).value),
  );

  @override
  Future<SaveOutcome> save({
    required String isin,
    required OwnValues own,
    required OwnerInput input,
    required WaitGroup? confirmed,
    required String key,
    bool emptied = false,
  }) => _write(
    () => _api.createBond(
      idempotencyKey: key,
      body: CreateBondRequest(
        isin: isin,
        watchState: WatchState.watching,
        amount: _given(moneyOf(input.targetMinor)),
        expectedYieldPercent: _given(input.expectedYield),
        qty: _given(input.quantity),
        broker: _given(input.broker),
        sourceNote: _given(input.note),
        ownValues: own.isEmpty && !emptied ? null : ownToSend(own),
        confirmedRisk: switch (confirmed) {
          WaitGroup.riskier => RiskLevel.raised,
          WaitGroup.high => RiskLevel.high,
          null => null,
        },
      ),
    ),
  );

  static Sent<T>? _given<T>(T? value) => value == null ? null : Sent(value);

  @override
  Future<SaveOutcome> change(
    SavedBond bond, {
    required OwnValues own,
    required OwnerInput input,
    required String key,
  }) => _write(
    () => _api.updateBond(
      bondId: bond.id,
      ifMatch: bond.version,
      idempotencyKey: key,
      body: UpdateBondRequest(
        amount: Sent(moneyOf(input.targetMinor)),
        expectedYieldPercent: Sent(input.expectedYield),
        qty: Sent(input.quantity),
        broker: Sent(input.broker),
        sourceNote: Sent(input.note),
        ownValues: ownToSend(own),
      ),
    ),
  );

  Future<SaveOutcome> _write(Future<Answer<Bond>> Function() call) async {
    try {
      return Saved((await call()).value.id);
    } on ApiFailure catch (failure) {
      final refusal = failure.problem?.refusal;
      if (refusal != null) return _refused(refusal);
      return switch (failure.code) {
        ErrorCode.notFound || ErrorCode.conflict => const ChangedMeanwhile(),
        _ when failure.problem?.status == 412 => const ChangedMeanwhile(),
        _ => const SaveFailed(),
      };
    }
  }

  static SaveOutcome _refused(ProblemRefusal refusal) {
    final isin = refusal.isin ?? '';
    return switch (refusal.reason) {
      ProblemRefusalReason.alreadyWatched => AlreadyWatched(
        isin: isin,
        broker: _words(refusal.broker),
      ),
      ProblemRefusalReason.companyWatched => CompanyWatched(
        isin: isin,
        company: _words(refusal.company),
      ),
      ProblemRefusalReason.companyBought => CompanyBought(
        isin: refusal.isin,
        company: _words(refusal.company),
      ),
      ProblemRefusalReason.inPortfolio => const InPortfolio(),
      ProblemRefusalReason.bondEnded => switch (dayOf(refusal.endedOn)) {
        final day? => BondEnded(day),
        null => const SaveFailed(),
      },
      ProblemRefusalReason.riskNotConfirmed => RiskNotConfirmed((
        group: refusal.risk == RiskLevel.raised
            ? WaitGroup.riskier
            : WaitGroup.high,
        grade: refusal.rating,
        agency: switch (refusal.agency) {
          final code? => agencyOf(code, refusal.agencyName),
          null => null,
        },
        unrated: refusal.unrated ?? false,
        noEndDate: refusal.noEndDate ?? false,
      )),
      ProblemRefusalReason.detailsMissing => DetailsMissing(
        boxesOf(refusal.missing),
      ),
      ProblemRefusalReason.unrecognized => const SaveFailed(),
    };
  }

  @override
  Future<bool> remove(String id) async {
    try {
      await _api.deleteWatchBond(bondId: id);
      return true;
    } on ApiFailure catch (failure) {
      return failure.code == ErrorCode.notFound;
    }
  }

  @override
  Future<List<RatingAlert>> alerts() => _read(() async {
    final page = (await _api.getAlerts(severity: AlertSeverity.danger)).value;
    return [
      for (final alert in page.items)
        if ((alert.ratingChange, alert.bondId) case (
          final change?,
          final bondId?,
        ))
          RatingAlert(
            id: alert.id,
            bondId: bondId,
            company: change.company,
            signal: RatingSignal(
              agency: agencyOf(change.agency, change.agencyName),
              kind:
                  SignalKind.values.asNameMap()[change.signal.wire] ??
                  SignalKind.lowered,
              from: change.from,
              to: change.to,
              on: dayOf(change.on),
            ),
          ),
    ];
  });

  @override
  Future<bool> dismiss(String alertId) async {
    try {
      await _api.dismissAlert(alertId: alertId);
      return true;
    } on ApiFailure catch (failure) {
      return failure.code == ErrorCode.notFound;
    }
  }

  /// The engine starts and answers at once; then the app asks every second.
  @override
  Future<SyncOutcome> sync() async {
    try {
      var now = (await _api.refreshWatchlist()).value;
      for (
        var second = 0;
        now.state == SyncState.syncing && second < _longestSync;
        second++
      ) {
        await pause(_ask);
        now = (await _api.getSyncState()).value;
      }
      final at = DateTime.tryParse(now.lastFetched ?? '');
      return now.success && at != null ? SyncDone(at) : _failure(now);
    } on ApiFailure catch (failure) {
      return failure.code == ErrorCode.rateLimited
          ? SyncTooEarly((failure.retryAfter ?? _defaultWait).inSeconds)
          : const SyncFailed(offline: false);
    }
  }

  @override
  Future<LastSync> lastSync() => _read(() async {
    final now = (await _api.getSyncState()).value;
    return (
      at: DateTime.tryParse(now.lastFetched ?? ''),
      failure: now.failure == null ? null : _failure(now),
    );
  });

  @override
  Future<NseDays> nseDays() => _read(() async {
    final now = (await _api.getSyncState()).value;
    return (
      reading: now.nseReading,
      silent: now.nseSilent,
      latest: dayOf(now.latestTradingDay),
    );
  });

  static SyncFailed _failure(SyncResult now) => SyncFailed(
    offline: now.failure == SyncResultFailure.noInternet,
    wait: now.waitSeconds,
  );
}

final watchlistRepositoryProvider = SharedProvider<WatchlistRepository>(
  (ref) => WatchlistStore(ref.watch(apiProvider)),
);

/// The key of one write; a repeat with the same key stores nothing twice.
final newKeyProvider = SharedProvider<String Function()>(
  (ref) =>
      () => randomKey(Random.secure()),
);
