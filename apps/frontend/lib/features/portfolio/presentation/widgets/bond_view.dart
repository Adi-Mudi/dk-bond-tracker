import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/usecases/time_left.dart';
import 'package:app/features/portfolio/presentation/widgets/buttons.dart';
import 'package:app/features/portfolio/presentation/widgets/copy_signs.dart';
import 'package:app/features/portfolio/presentation/widgets/interest_rows.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/goal_card.dart';
import 'package:app/features/portfolio/presentation/widgets/payments_card.dart';
import 'package:app/l10n/app_localizations.dart';

/// The cards of the page of one bond.
class BondCards extends ReadingWidget {
  const BondCards(
    this.page, {
    required this.goals,
    required this.today,
    required this.onSync,
    required this.onGoal,
    required this.onGoals,
    super.key,
  });

  final BondPage page;
  final List<OpenGoal> goals;
  final DateTime today;

  /// Null while it runs.
  final VoidCallback? onSync;
  final ValueChanged<String> onGoal;
  final VoidCallback onGoals;

  bool get _isOver => page.bond.state == BondState.matured;

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    final money = Money.watch(ref);
    final interest = page.eachPayout;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _head(words),
        const SizedBox(height: AppSpace.m),
        WideButton(words.portfolioSyncBond, isMain: false, onTap: onSync),
        for (final card in [
          GoalCard(
            page,
            goals: goals,
            money: money,
            onGoal: onGoal,
            onGoals: onGoals,
          ),
          _returns(words, money),
          _rating(words),
          if (interest != null && !_isOver) _interest(words, money, interest),
          _purchase(words, money),
          _facts(words),
          PaymentsCard(page, money: money),
        ]) ...[const SizedBox(height: AppCard.gap), AppCard(child: card)],
      ],
    );
  }

  Widget _head(AppLocalizations words) => AppCard(
    tone: page.bond.state == BondState.danger
        ? CardTone.dangerWithEdge
        : CardTone.plain,
    child: OverhangHost(
      child: Column(
        children: [
          Ends(
            CopyTag.company(page.bond.company, page.bond.isin),
            Pill(words.state(page.bond.state), toneOf(page.bond.state)),
            align: WrapCrossAlignment.start,
          ),
          Ends(
            CopyTag.isin(page.bond.isin),
            Text(switch (page.bond.reason) {
              DangerReason.missedPayout => words.portfolioMissedPayout,
              DangerReason.ratingLowered => words.portfolioRatingLowered,
              null => '',
            }, style: PortfolioText.hint.copyWith(color: AppColor.error)),
          ),
        ],
      ),
    ),
  );

  Widget _returns(AppLocalizations words, Money money) {
    Widget amount(String name, int minor, Color color) => MergeSemantics(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        spacing: 5,
        children: [
          Text(name, style: PortfolioText.hint),
          Text(
            money(minor),
            style: PortfolioText.strong.copyWith(color: color),
          ),
        ],
      ),
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        CardTitle(
          words.portfolioReturnsLabel,
          beside: Pill(
            words.portfolioXirr(switch (page.xirrPercent) {
              final percent? => '${percent.toStringAsFixed(2)}%',
              null => words.portfolioNotKnown,
            }),
            Tone.green,
          ),
        ),
        const SizedBox(height: 19),
        TwoColumns(
          amount(
            words.portfolioInvested,
            page.bond.investedMinor,
            PortfolioColor.invested,
          ),
          amount(words.portfolioReceived, page.receivedMinor, AppColor.success),
        ),
        const SizedBox(height: 10),
        // The line of text below says the same.
        ExcludeSemantics(
          child: LinearProgressIndicator(
            value: (page.percentReturned / 100).clamp(0, 1),
            minHeight: 7,
            color: AppColor.accent,
            backgroundColor: AppColor.cardBand,
            borderRadius: BorderRadius.circular(5),
          ),
        ),
        const SizedBox(height: 10),
        Ends(
          Text(
            words.portfolioReturned(page.percentReturned.toStringAsFixed(1)),
            style: PortfolioText.hint,
          ),
          Text(
            words.portfolioStillToGet(money(page.leftMinor)),
            style: PortfolioText.hint,
          ),
        ),
        const SizedBox(height: 5),
        Text(words.portfolioXirrHelp, style: PortfolioText.hint),
      ],
    );
  }

  Widget _rating(AppLocalizations words) {
    final bond = page.bond;
    final isLow = bond.ratingLowered;
    final others = [
      for (final one in page.otherRatings)
        words.portfolioAgencyRating(one.agency, one.rating),
    ].join('\n');
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        CardTitle(
          words.portfolioRatingLabel,
          beside: isLow
              ? Pill(words.portfolioRatingLowered, Tone.red)
              : Pill(words.portfolioNotLowered, Tone.green),
        ),
        FactRow.of(
          words.portfolioRatingNow,
          Pill(
            words.agencyRating(bond.agency, bond.rating),
            isLow ? Tone.red : Tone.grey,
          ),
        ),
        FactRow(words.portfolioSincePurchase, switch (page.fall) {
          final fall? =>
            '${words.portfolioLoweredBy(fall.agency)}\n${_fall(words, fall)}',
          null =>
            isLow ? words.portfolioRatingLowered : words.portfolioNotLowered,
        }, color: isLow ? AppColor.error : null),
        FactRow(
          words.portfolioOtherAgencies,
          others.isEmpty ? words.portfolioNoOtherRating : others,
        ),
        const SizedBox(height: 5),
        Text(
          [
            if (isLow) words.portfolioLowerRisk else words.portfolioRatingGood,
            if (others.isNotEmpty) words.portfolioAgenciesDiffer,
          ].join(' '),
          style: PortfolioText.hint,
        ),
      ],
    );
  }

  String _fall(AppLocalizations words, RatingFall fall) {
    final month = switch (fall.on) {
      final day? => monthWords(day),
      null => null,
    };
    return switch ((fall.from, month)) {
      (final from?, final month?) => words.portfolioFallFromToIn(
        from,
        fall.to,
        month,
      ),
      (final from?, null) => words.portfolioFallFromTo(from, fall.to),
      (null, final month?) => words.portfolioFallToIn(fall.to, month),
      (null, null) => words.portfolioFallTo(fall.to),
    };
  }

  Widget _interest(AppLocalizations words, Money money, Interest each) {
    Widget below(String text) => Padding(
      padding: const EdgeInsets.only(top: 12),
      child: Text(text, style: PortfolioText.helpBold),
    );
    final principal = money(page.principalMinor);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        CardTitle(
          words.portfolioInterestLabel,
          beside: CycleTag(words.cycle(page.bond.cycle)),
        ),
        below(words.portfolioEachPayout),
        InterestRows(each, money: money),
        if (page.nextPayouts > 0) ...[
          below(words.portfolioNext12),
          FactRow(words.portfolioNumberOfPayouts, '${page.nextPayouts}'),
          FactRow(
            words.portfolioAllTogether,
            money(page.nextInterestMinor),
            color: AppColor.success,
          ),
        ],
        const SizedBox(height: 5),
        Text(switch (page.endsOn) {
          final day? => words.portfolioOnlyInterest(principal, plainDay(day)),
          null => words.portfolioOnlyInterestNoEnd(principal),
        }, style: PortfolioText.hint),
      ],
    );
  }

  Widget _purchase(AppLocalizations words, Money money) {
    final broker = page.bond.broker;
    final ref = page.bond.brokerRef ?? broker;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        CardTitle(words.portfolioPurchaseLabel),
        FactRow(
          words.portfolioQuantity,
          words.portfolioBonds(page.quantity, counted(page.quantity)),
        ),
        FactRow(
          words.portfolioInvestedAmount,
          money(page.bond.investedMinor),
          color: PortfolioColor.invested,
        ),
        FactRow(words.portfolioPurchaseDate, plainDay(page.purchasedOn)),
        FactRow(words.portfolioBrokerRef, ref ?? words.portfolioNotKnown),
        if (broker != null && broker != ref)
          FactRow(words.portfolioWatchBroker, broker),
      ],
    );
  }

  Widget _facts(AppLocalizations words) {
    final counts = page.counts;
    final end = page.endsOn;
    final left = end == null ? null : timeLeft(end, today);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        CardTitle(words.portfolioFactsLabel),
        FactRow(words.factIssuerType, words.issuer(page.bond.issuerType)),
        FactRow.of(
          words.factPayoutCycle,
          CycleTag(words.cycle(page.bond.cycle)),
        ),
        FactRow(words.factCreditDay, switch (page.creditDay) {
          final day? => _creditDay(words, day),
          null when page.bond.cycle == PayoutCycle.atMaturity =>
            words.cycleAtMaturity,
          null => words.ratingUnknown,
        }),
        FactRow(words.portfolioListed, switch (page.listed) {
          true => words.portfolioOnExchanges,
          false => words.listingUnlisted,
          null => words.ratingUnknown,
        }),
        FactRow(
          words.factMaturityDate,
          end == null ? words.portfolioNoEndDate : plainDay(end),
        ),
        if (!_isOver)
          FactRow(words.portfolioMonthsLeft, switch (left) {
            null => words.portfolioNoEndDate,
            (:final months, :final days) =>
              months == 0 && days > 0
                  ? words.portfolioDays(days)
                  : words.portfolioMonths(months),
          }, color: left != null && left.days <= 90 ? AppColor.warning : null),
        FactRow(words.portfolioPayoutsReceived, switch (counts.planned) {
          final planned? => words.portfolioCountOf(counts.received, planned),
          null => '${counts.received}',
        }, color: AppColor.success),
        if (counts.dueSince case final since? when counts.due > 0)
          FactRow(
            words.portfolioPayoutsDue,
            counts.due == 1
                ? words.portfolioOneDue(plainDay(since))
                : words.portfolioManyDue(counts.due, plainDay(since)),
            color: AppColor.error,
          ),
        if (counts.pending case final pending?)
          FactRow(words.portfolioPending, '$pending'),
      ],
    );
  }

  String _creditDay(AppLocalizations words, int day) => switch (day % 10) {
    1 when day != 11 => words.portfolioDaySt,
    2 when day != 12 => words.portfolioDayNd,
    3 when day != 13 => words.portfolioDayRd,
    _ => words.portfolioDayTh,
  }(day);
}
