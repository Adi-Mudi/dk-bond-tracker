import 'package:app/core/utils/formats.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/rating_facts.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/own_risk.dart';
import 'package:app/features/watchlist/domain/usecases/rating_list.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/payout_box.dart';
import 'package:app/features/watchlist/presentation/widgets/rating_words.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/features/watchlist/presentation/widgets/security_box.dart';
import 'package:app/l10n/app_localizations.dart';

const appAddress = 'github.com/Adi-Mudi/dk-bond-tracker/releases/latest';

typedef SharedRisk = ({String title, List<String> rows, bool high});

/// [note] stands in brackets in the text and in a row of its own in the
/// picture; [typed] marks a value of the owner; [careful] says in orange why
/// the value is unusual.
typedef SharedFact = ({
  String name,
  String value,
  String? note,
  bool typed,
  String? careful,
});

/// What another person gets (FEAT-245). The amounts, the quantity and the
/// Source Note are not read here at all, and the liquidity stays out (FE-D-36).
class ShareContent {
  factory ShareContent(AppLocalizations words, SavedBond bond, DateTime today) {
    final site = bond.site;
    // A better own rating is never passed on.
    final own = ownRatingIsBetter(site, bond.own)
        ? bond.own.put(Fact.rating, null)
        : bond.own;
    final facts = own.over(site);
    final named = [
      for (final one in bond.brokers)
        if (one.broker case final broker?) (broker, _yield(words, one)),
    ];
    return ShareContent._(
      company: facts.company ?? words.companyMissing,
      companyTyped: own.has(Fact.company),
      isin: bond.isin,
      day: dayWords(site.sources.fetchedOn ?? today),
      risks: _risks(words, CountedRisk(site, own, today), site, facts),
      facts: [
        ..._facts(words, facts, own, bond),
        if (named.isEmpty && bond.input.expectedYield != null)
          (
            name: words.expectedYieldRow,
            value: words.percentValue(percent(bond.input.expectedYield!)),
            note: null,
            typed: false,
            careful: null,
          ),
      ],
      brokers: named,
    );
  }

  const ShareContent._({
    required this.company,
    required this.companyTyped,
    required this.isin,
    required this.day,
    required this.risks,
    required this.facts,
    required this.brokers,
  });

  final String company;

  /// The owner typed the name.
  final bool companyTyped;
  final String isin;
  final String day;
  final List<SharedRisk> risks;
  final List<SharedFact> facts;

  /// Every named broker with its yield, the best first.
  final List<(String, String)> brokers;

  static String _yield(AppLocalizations words, BrokerYield one) =>
      switch (one.expectedYield) {
        final rate? => words.percentValue(percent(rate)),
        null => '—',
      };

  static List<SharedRisk> _risks(
    AppLocalizations words,
    CountedRisk risk,
    BondFacts site,
    BondFacts facts,
  ) {
    final end = facts.maturityDate;
    // The form says it at the box Rating, so it is not among the counted signs.
    final unknown = ratingRisk(facts) == RiskSign.unknownRating;
    return [
      ?_worse(words, facts),
      for (final sign in RiskSign.values)
        if (risk.has(sign) || unknown && sign == RiskSign.unknownRating)
          switch (sign) {
            RiskSign.lowered => _lowered(words, site),
            RiskSign.ended => (
              title: words.riskEnded,
              rows: [words.endedNote(dayWords(risk.end!))],
              high: true,
            ),
            RiskSign.noEndDate => (
              title: words.noEndDate,
              rows: [words.noEndDateNote],
              high: true,
            ),
            RiskSign.unrated => (
              title: words.unrated,
              rows: [words.unratedNote],
              high: true,
            ),
            RiskSign.lowRating => (
              title: words.riskRating(risk.rating!),
              rows: [words.lowRatingNote],
              high: true,
            ),
            RiskSign.unknownRating => (
              title: words.ratingNotKnown,
              rows: [words.noWebsiteTold],
              high: true,
            ),
            RiskSign.unsecured => (
              title: words.unsecured,
              rows: [words.unsecuredNote],
              high: true,
            ),
            RiskSign.lowCover => (
              title: words.riskLowCover,
              rows: const [],
              high: true,
            ),
            RiskSign.atMaturity => (
              title: words.cycleAtMaturity,
              rows: [
                // Without a coupon the line of the coupon says it.
                if (!isZeroCoupon(facts))
                  end == null
                      ? words.atMaturityNoteNoDate
                      : words.atMaturityNote(dayWords(end)),
              ],
              high: false,
            ),
            RiskSign.earlyEnd => (
              title: words.earlyEnd,
              rows: [?words.earlyEndText(facts.earlyEnd)],
              high: false,
            ),
            RiskSign.paidLast || RiskSign.paidLastPerpetual => (
              title: words.paidLastTitle,
              rows: [?words.paidLastText(facts.paidLast)],
              high: sign.high,
            ),
          },
    ];
  }

  /// The weakest rating of the other agencies, when it is a high risk and
  /// worse than the shown one, or no shown one is known: "Agencies differ"
  /// itself is not shared.
  static SharedRisk? _worse(AppLocalizations words, BondFacts facts) {
    AgencyRating? weakest;
    var worst = weaknessOf(facts.rating ?? '') ?? -1;
    for (final one in facts.agencyRatings) {
      final weakness = weaknessOf(one.rating);
      if (weakness == null || weakness <= worst) continue;
      worst = weakness;
      weakest = one;
    }
    if (weakest == null || worst < firstHighRisk) return null;
    return (
      title: words.ratingBy(weakest.rating, words.agencyName(weakest.agency)),
      rows: [words.lowRatingNote],
      high: true,
    );
  }

  static SharedRisk _lowered(AppLocalizations words, BondFacts site) {
    final (title, rows) = words.ratingBox(dangers(site));
    return (title: words.ratingDanger(title), rows: rows, high: true);
  }

  static List<SharedFact> _facts(
    AppLocalizations words,
    BondFacts facts,
    OwnValues own,
    SavedBond bond,
  ) {
    SharedFact? fact(
      String name,
      Fact fact, {
      String? value,
      String? note,
      String? careful,
    }) {
      final text = value ?? factText(words, fact, facts);
      return text == null
          ? null
          : (
              name: name,
              value: text,
              note: note,
              typed: own.has(fact),
              careful: careful,
            );
    }

    final coupon = facts.couponPercent;
    final cover = own.has(Fact.secured) ? null : facts.assetCover?.percent;
    final plan = bond.plan;
    return [
      ?fact(
        words.factRating,
        Fact.rating,
        value: ratingRisk(facts) == RiskSign.unknownRating
            ? words.ratingUnknown
            : null,
        note: switch (facts.agency) {
          final agency? when facts.rating != null => words.agencyName(agency),
          _ => null,
        },
      ),
      ?fact(
        words.coupon,
        Fact.coupon,
        value: coupon == null || coupon == 0
            ? null
            : words.percentValue(percent(coupon)),
        careful: words.couponText(facts),
      ),
      ?fact(words.faceValue, Fact.faceValue),
      ?fact(words.factPayoutCycle, Fact.payoutCycle),
      ?fact(words.factIssuerType, Fact.issuerType),
      ?fact(words.factListingStatus, Fact.listingStatus),
      ?fact(
        words.factMaturityDate,
        Fact.maturityDate,
        note: plan == null || plan.noEndDate ? null : words.timeLeft(plan),
      ),
      if (facts.payoutCycle != 'atMaturity')
        ?fact(words.factCreditDay, Fact.creditDay),
      ?fact(
        words.factSecured,
        Fact.secured,
        note: cover == null || !(facts.secured ?? false)
            ? null
            : words.covered(coverPercent(cover)),
      ),
    ];
  }

  /// The same facts for a chat that does not show the picture.
  String text(AppLocalizations words) => [
    companyTyped ? '$company (${words.typedBySender})' : company,
    words.isinLine(isin),
    for (final risk in risks)
      '${risk.high ? '⚠' : 'ⓘ'} ${[risk.title, ...risk.rows].join('. ')}',
    '',
    for (final fact in facts)
      [
        '${fact.name}: ${fact.value}',
        if (fact.note case final note?) '($note)',
        if (fact.typed) '(${words.typedBySender})',
        if (fact.careful case final why?) '⚠ $why',
      ].join(' '),
    if (brokers.isNotEmpty) ...[
      '',
      words.availableAt,
      for (final (broker, rate) in brokers) words.brokerYield(broker, rate),
    ],
    '',
    words.factsOf(day),
    '',
    words.appLink('https://$appAddress'),
  ].join('\n');
}
