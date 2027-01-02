import 'package:app/core/network/all_pages.dart';
import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/core/utils/engine_days.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/features/watchlist/domain/entities/bond_move.dart';
import 'package:app/features/watchlist/domain/repositories/move_repository.dart';
import 'package:app/features/watchlist/domain/repositories/watchlist_repository.dart';

/// Move to Portfolio at the engine (FEAT-033).
class MoveStore implements MoveRepository {
  const MoveStore(this._api);

  static const pageSize = 1000;

  final EngineApi _api;

  static Money _money(int minor) => Money(amountMinor: minor, currency: 'INR');

  @override
  Future<OldPayouts> oldPayouts(
    String bondId, {
    required DateTime boughtOn,
    required int quantity,
    int? creditDay,
  }) async {
    try {
      final answer = (await _api.getPlannedPayouts(
        bondId: bondId,
        purchaseDate: dayText(boughtOn),
        quantity: quantity,
        creditDay: creditDay,
      )).value;
      return (
        payouts: [
          for (final one in answer.payouts)
            OldPayout(
              number: one.cycleNumber,
              month: one.month,
              on: dayFrom(one.date),
              grossMinor: one.interest.amountMinor,
              netMinor: one.net.amountMinor,
              principalMinor: one.principal.amountMinor,
            ),
        ],
        maximumMinor: answer.maximumAmount.amountMinor,
      );
    } on ApiFailure catch (failure) {
      if (failure.code == ErrorCode.notFound) throw const EntryGone();
      throw const WatchlistFault();
    }
  }

  @override
  Future<List<OpenGoal>> openGoals() async {
    try {
      return await allPages((cursor) async {
        final page = (await _api.getGoals(
          cursor: cursor,
          limit: pageSize,
        )).value;
        return (
          items: [
            for (final goal in page.items)
              if (goal.status == GoalStatus.active &&
                  goal.health != GoalHealth.achieved)
                OpenGoal(
                  id: goal.id,
                  name: goal.name,
                  from: dayFrom(goal.startDate),
                  to: dayFrom(goal.endDate),
                ),
          ],
          next: page.nextCursor,
        );
      });
    } on ApiFailure {
      throw const WatchlistFault();
    }
  }

  @override
  Future<MoveOutcome> move(
    String bondId,
    BondMove move, {
    required String key,
  }) async {
    try {
      await _api.moveBond(
        bondId: bondId,
        idempotencyKey: key,
        body: MoveBondRequest(
          target: 'holding',
          quantity: move.quantity,
          amount: _money(move.investedMinor),
          executionDate: dayText(move.boughtOn),
          brokerRef: move.brokerRef,
          goalId: move.goalId == null ? null : Sent(move.goalId),
          creditDay: move.creditDay,
          payouts: [for (final one in move.payouts) _said(one)],
        ),
      );
      return const Moved();
    } on ApiFailure catch (failure) {
      return _refused(failure);
    }
  }

  static MoveBondRequestPayoutsItem _said(PayoutAnswer one) => switch ((
    one.amountMinor,
    one.fit,
  )) {
    (final amount?, (:final kind, :final tds)) => MoveBondRequestPayoutsItem(
      month: one.month,
      amount: _money(amount),
      paymentType: switch (kind) {
        PayoutKind.netInterest => PayoutType.interestAfterTds,
        PayoutKind.grossInterest => PayoutType.grossInterest,
        PayoutKind.interestAndPrincipal => PayoutType.interestPlusPrincipal,
        PayoutKind.principal => PayoutType.principalOnly,
        PayoutKind.maturity => PayoutType.maturityRedemption,
      },
      tdsApplied: tds,
    ),
    _ => MoveBondRequestPayoutsItem(month: one.month, notForMe: true),
  };

  static MoveOutcome _refused(ApiFailure failure) {
    final problem = failure.problem;
    if (problem == null) return const MoveUnanswered();
    return switch (problem.refusal?.reason) {
      ProblemRefusalReason.companyBought => MoveCompanyBought(
        isin: problem.refusal?.isin,
        company: problem.refusal?.company,
      ),
      ProblemRefusalReason.inPortfolio => const MoveNotFound(),
      _ => switch (problem.code) {
        ErrorCode.companyLimitExceeded => const MoveAboveMaximum(),
        ErrorCode.notFound => const MoveNotFound(),
        _ when problem.status == 422 => _wrong([
          for (final one in problem.errors ?? const <ProblemErrorsItem>[])
            one.field,
        ]),
        _ => const MoveNotStored(),
      },
    };
  }

  static final _line = RegExp(r'^/payouts/(\d+)/');

  static MoveOutcome _wrong(List<String> fields) => fields.contains('/goalId')
      ? const MoveGoalClosed()
      : MoveWrong(
          boxes: {for (final field in fields) ?_boxes[field]},
          lines: {
            for (final field in fields)
              ?int.tryParse(_line.firstMatch(field)?.group(1) ?? ''),
          },
        );

  static const _boxes = {
    '/quantity': MoveBox.quantity,
    '/amount': MoveBox.amount,
    '/executionDate': MoveBox.boughtOn,
    '/brokerRef': MoveBox.broker,
    '/creditDay': MoveBox.creditDay,
  };
}

final moveRepositoryProvider = SharedProvider<MoveRepository>(
  (ref) => MoveStore(ref.watch(apiProvider)),
);
