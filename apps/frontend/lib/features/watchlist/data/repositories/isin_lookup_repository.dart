import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/network/api_client.dart';
import 'package:app/core/network/generated/engine_api.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';

class IsinLookupRepository {
  const IsinLookupRepository(this._api);

  final EngineApi _api;

  static const waitWithoutTime = Duration(seconds: 60);

  Future<LookupOutcome> lookUp(String isin) async {
    try {
      final answer = await _api
          .lookupIsin(isin: isin)
          .timeout(Wait.fetch.limit);
      return switch (answer.value.state) {
        IsinLookupState.found => BondFound(_facts(answer.value)),
        IsinLookupState.notFound => const BondUnknown(),
        _ => const NoAnswer(),
      };
    } on TimeoutException {
      return const NoAnswer();
    } on ApiFailure catch (failure) {
      return switch (failure.code) {
        ErrorCode.validationError => const IsinRefused(),
        ErrorCode.rateLimited => AskedToWait(
          (failure.retryAfter ?? waitWithoutTime).inSeconds,
        ),
        _ => const NoAnswer(),
      };
    }
  }

  static BondFacts _facts(IsinLookup answer) => BondFacts(
    isin: answer.isin,
    company: answer.company,
    rating: answer.rating,
    agency: answer.agency?.wire,
    issuerType: answer.issuerType?.wire,
    couponPercent: answer.couponPercent,
    faceValueMinor: answer.faceValue?.amountMinor,
    payoutCycle: answer.payoutCycle?.wire,
    secured: answer.secured,
    maturityDate: DateTime.tryParse(answer.maturityDate ?? ''),
    creditDay: answer.creditDay,
    listingStatus: answer.listingStatus?.wire,
  );
}

final isinLookupRepositoryProvider = Provider<IsinLookupRepository>(
  (ref) => IsinLookupRepository(ref.watch(apiProvider)),
);
