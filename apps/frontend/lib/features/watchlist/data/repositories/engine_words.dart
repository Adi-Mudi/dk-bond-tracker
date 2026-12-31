import 'package:app/core/network/generated/engine_api.dart'
    hide Liquidity, LiquidityGrade, OwnValues, PayoutPlan;
import 'package:app/core/network/generated/engine_api.dart'
    as engine
    show Liquidity, LiquidityGrade, OwnValues, PayoutPlan;
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/fact_source.dart';
import 'package:app/features/watchlist/domain/entities/liquidity.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/needed_boxes.dart';

/// The words of the engine turned into those of the app, and back.
/// The old values of the changed facts.
BondFacts beforeOf(String isin, WatchDetailBefore before) => BondFacts(
  isin: isin,
  company: before.company,
  rating: before.rating,
  couponPercent: before.couponPercent,
  faceValueMinor: before.faceValue?.amountMinor,
  payoutCycle: before.payoutCycle?.wire,
  issuerType: before.issuerType?.wire,
  listingStatus: _listing(before.listingStatus?.wire),
  maturityDate: dayOf(before.maturityDate),
  noEndDate: before.noEndDate,
  creditDay: before.creditDay,
  secured: before.secured,
  assetCover: switch (before.coverPercent) {
    final percent? => AssetCover(percent: percent),
    null => null,
  },
);

/// "unknown" is no answer: the box is empty and the owner chooses.
String? _listing(String? word) =>
    word == 'listed' || word == 'unlisted' ? word : null;

BondFacts factsOf(IsinLookup answer) => BondFacts(
  isin: answer.isin,
  company: answer.company,
  rating: (answer.rating ?? '').trim().isEmpty ? null : answer.rating,
  agency: switch (answer.agency) {
    final code? => agencyOf(code, answer.agencyName),
    null => null,
  },
  issuerType: answer.issuerType?.wire,
  couponPercent: answer.couponPercent,
  faceValueMinor: answer.faceValue?.amountMinor,
  payoutCycle: answer.payoutCycle?.wire,
  secured: answer.secured,
  assetCover: _cover(answer.assetCover),
  maturityDate: dayOf(answer.maturityDate),
  noEndDate: answer.noEndDate,
  creditDay: answer.creditDay,
  listingStatus: _listing(answer.listingStatus?.wire),
  unrated: answer.unrated,
  agencyRatings: [
    for (final one in answer.agencyRatings)
      AgencyRating(
        agency: agencyOf(one.agency, one.agencyName),
        rating: one.rating,
        on: dayOf(one.ratedOn),
      ),
  ],
  agenciesDiffer: answer.agenciesDiffer,
  ratingSignals: [
    for (final one in answer.ratingSignals)
      if (SignalKind.values.asNameMap()[one.signal.wire] case final kind?)
        signalOf(one, kind),
  ],
  ratingHistory: [
    for (final one in answer.ratingHistory)
      AgencyHistory(
        agency: agencyOf(one.agency, one.agencyName),
        changes: [
          for (final step in one.changes)
            if (ChangeKind.values.asNameMap()[step.change.wire]
                case final kind?)
              RatingChange(kind: kind, rating: step.rating, on: dayOf(step.on)),
        ],
        latest: switch (one.latest) {
          final now? => RatingChange(
            kind: ChangeKind.latest,
            rating: now.rating,
            on: dayOf(now.on),
          ),
          null => null,
        },
      ),
  ],
  negativeWatches: [
    for (final one in answer.negativeWatches)
      agencyOf(one.agency, one.agencyName),
  ],
  older: [
    for (final one in answer.olderFacts ?? const <IsinLookupOlderFactsItem>[])
      one.wire,
  ],
  earlyEnd: switch (answer.earlyEnd) {
    final early? => EarlyEnd(dayOf(early.from)),
    null => null,
  },
  deepDiscount: answer.deepDiscount,
  paidLast: PaidLast.values.asNameMap()[answer.paidLast?.wire],
  plan: planOf(answer.payoutPlan),
  liquidity: liquidityOf(answer.liquidity),
  sources: _sources(answer),
);

PayoutPlan planOf(engine.PayoutPlan plan) => PayoutPlan(
  end: dayOf(plan.maturityDate),
  noEndDate: plan.noEndDate,
  ended: plan.ended,
  monthsLeft: plan.monthsLeft,
  daysLeft: plan.daysLeft,
  endsSoon: plan.endsSoon,
  paymentsLeft: plan.paymentsLeft,
  nextInterest: dayOf(plan.nextInterestDate),
  nextInterestEstimated: plan.nextInterestEstimated ?? false,
);

LiquidityGrade? gradeOf(engine.LiquidityGrade? grade) =>
    LiquidityGrade.values.asNameMap()[grade?.wire];

Liquidity liquidityOf(engine.Liquidity told) => Liquidity(
  grade: gradeOf(told.grade),
  daysKnown: told.daysKnown,
  daysTraded: told.daysTraded,
  lastTraded: dayOf(told.lastTradedOn),
  lastPriceMinor: told.lastPrice?.amountMinor,
  bonds: told.bondsTraded,
  valueMinor: told.valueTraded.amountMinor,
  trades: told.trades,
  bondsPerDay: told.bondsPerTradedDay,
  latest: [
    for (final day in told.latestDays)
      if (dayOf(day.on) case final on?)
        TradedDay(
          on: on,
          bonds: day.bonds,
          valueMinor: day.value.amountMinor,
          priceMinor: day.price?.amountMinor,
        ),
  ],
  asOf: dayOf(told.asOf),
  reading: told.reading,
);

FactSources _sources(IsinLookup answer) {
  final IsinLookup(:factSources, :factDays) = answer;
  final all = {
    Fact.company: (factSources.company, factDays.company),
    Fact.rating: (factSources.rating, factDays.rating),
    Fact.coupon: (factSources.couponPercent, factDays.couponPercent),
    Fact.faceValue: (factSources.faceValue, factDays.faceValue),
    Fact.payoutCycle: (factSources.payoutCycle, factDays.payoutCycle),
    Fact.issuerType: (factSources.issuerType, factDays.issuerType),
    Fact.listingStatus: (factSources.listingStatus, factDays.listingStatus),
    Fact.maturityDate: (factSources.maturityDate, factDays.maturityDate),
    Fact.creditDay: (factSources.creditDay, factDays.creditDay),
    Fact.secured: (factSources.secured, factDays.secured),
  };
  final fetched = DateTime.tryParse(answer.fetchedAt ?? '');
  return FactSources(
    facts: {
      for (final MapEntry(:key, value: (source, day)) in all.entries)
        if (source != null) key: FactSource(source.wire, dayOf(day)),
    },
    ratings: [
      for (final one in answer.agencyRatings)
        if (one.source case final source?)
          (
            agencyOf(one.agency, one.agencyName),
            FactSource(source.wire, dayOf(one.saidOn)),
          ),
    ],
    fetchedOn: fetched == null ? null : indiaDay(fetched),
  );
}

const _boxes = {
  NeededFact.company: NeededBox.company,
  NeededFact.rating: NeededBox.rating,
  NeededFact.agency: NeededBox.agency,
  NeededFact.couponPercent: NeededBox.coupon,
  NeededFact.expectedYieldPercent: NeededBox.expectedYield,
  NeededFact.faceValue: NeededBox.faceValue,
  NeededFact.payoutCycle: NeededBox.payoutCycle,
  NeededFact.issuerType: NeededBox.issuerType,
  NeededFact.listingStatus: NeededBox.listingStatus,
  NeededFact.maturityDate: NeededBox.maturityDate,
  NeededFact.creditDay: NeededBox.creditDay,
  NeededFact.secured: NeededBox.secured,
};

Set<NeededBox> boxesOf(List<NeededFact> missing) => {
  for (final fact in missing) ?_boxes[fact],
};

DateTime? dayOf(String? text) => DateTime.tryParse(text ?? '');

Agency agencyOf(RatingAgency code, String? name) => Agency(code.wire, name);

AssetCover? _cover(IsinLookupAssetCover? cover) => cover == null
    ? null
    : AssetCover(
        percent: cover.percent,
        withInterest:
            cover.covers == IsinLookupAssetCoverCovers.principalAndInterest,
        text: cover.text,
      );

RatingSignal signalOf(IsinLookupRatingSignalsItem one, SignalKind kind) {
  final first = one.first;
  return RatingSignal(
    agency: agencyOf(one.agency, one.agencyName),
    kind: kind,
    from: one.from,
    to: one.to,
    on: dayOf(one.on),
    first: first == null
        ? null
        : OldestRating(
            rating: first.rating,
            isFirst: first.isFirstRating,
            on: dayOf(first.on),
          ),
  );
}

OwnValues ownOf(engine.OwnValues? sent) {
  if (sent == null) return OwnValues.none;
  final agency = sent.agency;
  final rated = sent.unrated || sent.rating != null;
  return OwnValues.none
      .put(Fact.company, sent.company)
      .put(
        Fact.rating,
        rated
            ? (
                grade: sent.rating,
                agency: agency == null ? null : agencyOf(agency, null),
              )
            : null,
      )
      .put(Fact.coupon, sent.couponPercent)
      .put(Fact.faceValue, sent.faceValue?.amountMinor)
      .put(Fact.payoutCycle, sent.payoutCycle?.wire)
      .put(Fact.issuerType, sent.issuerType?.wire)
      .put(Fact.listingStatus, sent.listingStatus?.wire)
      .put(
        Fact.maturityDate,
        sent.noEndDate || sent.maturityDate != null
            ? (day: dayOf(sent.maturityDate))
            : null,
      )
      .put(Fact.creditDay, sent.creditDay)
      .put(Fact.secured, sent.secured);
}

/// The whole set; an empty place takes the own value away.
engine.OwnValues ownToSend(OwnValues own) => engine.OwnValues(
  company: own.company,
  rating: own.rating?.grade,
  agency: switch (own.rating?.agency) {
    final agency? => RatingAgency.parse(agency.code),
    null => null,
  },
  unrated: own.rating != null && own.rating!.grade == null,
  couponPercent: own.coupon,
  faceValue: moneyOf(own.faceValueMinor),
  payoutCycle: _word(own.payoutCycle, PayoutCycle.parse),
  issuerType: _word(own.issuerType, IssuerType.parse),
  listingStatus: _word(own.listingStatus, OwnValuesListingStatus.parse),
  maturityDate: dayToSend(own.end?.day),
  noEndDate: own.end != null && own.end!.day == null,
  creditDay: own.creditDay,
  secured: own.secured,
);

T? _word<T>(String? word, T Function(Object?) parse) =>
    word == null ? null : parse(word);

BondAmount? moneyOf(int? minor) =>
    minor == null ? null : BondAmount(amountMinor: minor, currency: 'INR');

String? dayToSend(DateTime? day) => day == null
    ? null
    : '${'${day.year}'.padLeft(4, '0')}-${'${day.month}'.padLeft(2, '0')}'
          '-${'${day.day}'.padLeft(2, '0')}';
