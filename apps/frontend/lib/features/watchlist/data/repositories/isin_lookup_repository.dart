import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/connection.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';

class IsinLookupRepository {
  const IsinLookupRepository(this._api, this._connected);

  final EngineApi _api;
  final Future<bool> Function() _connected;

  static const waitWithoutTime = Duration(seconds: 60);
  static const networkChange = Duration(seconds: 1);

  Future<LookupOutcome> lookUp(String isin) async {
    if (await _isOffline()) return const NoInternet();
    final outcome = await _ask(isin);
    return outcome is NoAnswer && await _isOffline()
        ? const NoInternet()
        : outcome;
  }

  Future<bool> _isOffline() async {
    if (await _connected()) return false;
    await Future<void>.delayed(networkChange);
    return !await _connected();
  }

  Future<LookupOutcome> _ask(String isin) async {
    try {
      final answer = await _api
          .lookupIsin(isin: isin)
          .timeout(Wait.fetch.limit);
      if (answer.value.isin != isin) return const AppFault();
      return switch (answer.value.state) {
        IsinLookupState.found => BondFound(_facts(answer.value)),
        IsinLookupState.notFound => const BondUnknown(),
        _ => const AppFault(),
      };
    } on TimeoutException {
      return const NoAnswer();
    } on ApiFailure catch (failure) {
      return switch (failure.code) {
        ErrorCode.validationError => const IsinRefused(),
        ErrorCode.rateLimited => AskedToWait(
          (failure.retryAfter ?? waitWithoutTime).inSeconds,
        ),
        ErrorCode.fetchFailed => const NoAnswer(),
        _ => failure.timedOut ? const NoAnswer() : const AppFault(),
      };
    }
  }

  static BondFacts _facts(IsinLookup answer) => BondFacts(
    isin: answer.isin,
    company: answer.company,
    rating: (answer.rating ?? '').trim().isEmpty ? null : answer.rating,
    agency: answer.agency?.wire,
    issuerType: answer.issuerType?.wire,
    couponPercent: answer.couponPercent,
    faceValueMinor: answer.faceValue?.amountMinor,
    payoutCycle: answer.payoutCycle?.wire,
    secured: answer.secured,
    maturityDate: DateTime.tryParse(answer.maturityDate ?? ''),
    creditDay: answer.creditDay,
    listingStatus: answer.listingStatus?.wire,
    unrated: answer.unrated,
    agencyRatings: [
      for (final one in answer.agencyRatings)
        AgencyRating(agency: one.agency.wire, rating: one.rating),
    ],
    nextInterest: DateTime.tryParse(answer.nextInterestDate ?? ''),
    nextInterestEstimated: answer.nextInterestEstimated ?? false,
  );
}

final isinLookupRepositoryProvider = Provider<IsinLookupRepository>(
  (ref) => IsinLookupRepository(
    ref.watch(apiProvider),
    ref.watch(connectedProvider),
  ),
);
