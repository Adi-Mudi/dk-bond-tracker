import 'dart:math';

import 'package:app/core/network/all_pages.dart';
import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart' as engine;
import 'package:app/core/utils/engine_days.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/features/portfolio/data/repositories/payment_refusals.dart';
import 'package:app/features/portfolio/data/repositories/payment_words.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_words.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/cashflow.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/entities/payment.dart';
import 'package:app/features/portfolio/domain/repositories/portfolio_repository.dart';

/// The bought bonds as the engine keeps them.
class PortfolioStore implements PortfolioRepository {
  const PortfolioStore(this._api);

  static const pageSize = 1000;

  /// When the engine does not tell how long to wait.
  static const _defaultWait = Duration(seconds: 30);

  final engine.EngineApi _api;

  Future<T> _read<T>(Future<T> Function() call) async {
    try {
      return await call();
    } on ApiFailure {
      throw const PortfolioFault();
    }
  }

  Future<bool> _store(Future<void> Function() call) async {
    try {
      await call();
      return true;
    } on ApiFailure {
      return false;
    }
  }

  Future<engine.BondDetail> _detail(String id) async =>
      (await _api.getBondDetail(bondId: id)).value;

  @override
  Future<List<HeldBond>> holdings() => _read(
    () => allPages((cursor) async {
      final page = (await _api.getBonds(
        view: engine.WatchState.holding,
        cursor: cursor,
        limit: pageSize,
      )).value;
      return (
        items: [for (final bond in page.items) heldBond(bond)],
        next: page.nextCursor,
      );
    }),
  );

  @override
  Future<BondPage> bond(String id) =>
      _read(() async => bondPage(await _detail(id)));

  @override
  Future<CashflowYear> cashflow(int year) => _read(
    () async => cashflowYear((await _api.getCashflowMatrix(cy: '$year')).value),
  );

  @override
  Future<PaymentMonth> payment(String bondId, DateTime month) =>
      _read(() async {
        final detail = _detail(bondId);
        final payments = allPages((cursor) async {
          final page = (await _api.getPayments(
            bondId: bondId,
            cursor: cursor,
            limit: pageSize,
          )).value;
          return (items: page.items, next: page.nextCursor);
        });
        // Both at once; the first failure counts.
        await Future.wait<Object>([detail, payments]);
        return paymentMonth(await detail, await payments, month);
      });

  @override
  Future<List<OpenGoal>> openGoals() => _read(
    () => allPages((cursor) async {
      final page = (await _api.getGoals(cursor: cursor, limit: pageSize)).value;
      return (
        items: [
          for (final goal in page.items)
            if (goal.status == engine.GoalStatus.active &&
                goal.health != engine.GoalHealth.achieved)
              (
                id: goal.id,
                name: goal.name,
                from: monthFrom(goal.startDate.substring(0, 7)),
                to: monthFrom(goal.endDate.substring(0, 7)),
              ),
        ],
        next: page.nextCursor,
      );
    }),
  );

  @override
  String newKey() => randomKey(Random.secure());

  @override
  Future<SaveOutcome> save(
    String bondId,
    DateTime month,
    PaymentEntry entry, {
    required String key,
  }) async {
    try {
      await _api.createPayment(
        bondId: bondId,
        body: paymentBody(month, entry),
        idempotencyKey: key,
      );
      return const PaymentSaved();
    } on ApiFailure catch (failure) {
      return PaymentNotSaved(refusedFields(failure.problem));
    }
  }

  @override
  Future<bool> linkGoal(String bondId, String goalId, {required String key}) =>
      _store(
        () => _api.linkGoal(
          bondId: bondId,
          body: engine.LinkGoalRequest(goalId: goalId),
          idempotencyKey: key,
        ),
      );

  /// The engine does not say whether a fact is new, so the store compares them.
  @override
  Future<RefreshOutcome> refresh(String bondId) async {
    try {
      final before = _facts(await _detail(bondId));
      final answer = (await _api.refreshBondFacts(bondId: bondId)).value;
      if (!answer.success) return const RefreshFailed();
      return Refreshed(changed: _facts(await _detail(bondId)) != before);
    } on ApiFailure catch (failure) {
      return failure.code == engine.ErrorCode.rateLimited
          ? RefreshTooEarly((failure.retryAfter ?? _defaultWait).inSeconds)
          : const RefreshFailed();
    }
  }

  /// What the websites tell about a bond, as one text.
  static String _facts(engine.BondDetail detail) {
    final bond = detail.bond;
    final fall = detail.ratingSincePurchase;
    return [
      bond.company,
      bond.rating,
      bond.agency?.wire,
      bond.agencyName,
      bond.couponPercent,
      bond.payoutCycle?.wire,
      bond.faceValue?.amountMinor,
      bond.issuerType?.wire,
      bond.secured,
      bond.listingStatus.wire,
      bond.maturityDate,
      bond.noEndDate,
      bond.creditDay,
      fall?.agency.wire,
      fall?.to,
      fall?.changedOn,
      for (final one in detail.otherAgencies) ...[
        one.agency.wire,
        one.agencyName,
        one.rating,
      ],
    ].join('\n');
  }
}

final portfolioRepositoryProvider = SharedProvider<PortfolioRepository>(
  (ref) => PortfolioStore(ref.watch(apiProvider)),
);
