import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/core/widgets/toast.dart';
import 'package:app/features/portfolio/data/repositories/portfolio_store.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/features/portfolio/domain/usecases/time_left.dart';
import 'package:app/features/portfolio/presentation/state/portfolio_data.dart';
import 'package:app/features/portfolio/presentation/widgets/buttons.dart';
import 'package:app/features/portfolio/presentation/widgets/choice_box.dart';
import 'package:app/features/portfolio/presentation/widgets/copy_signs.dart';
import 'package:app/features/portfolio/presentation/widgets/interest_rows.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_sheet.dart';
import 'package:app/features/portfolio/presentation/widgets/windows.dart';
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
          _GoalCard(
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
          _PaymentsCard(page, money: money),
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

/// The goal of the bond, or the list to choose one.
class _GoalCard extends ReadingWidget {
  const _GoalCard(
    this.page, {
    required this.goals,
    required this.money,
    required this.onGoal,
    required this.onGoals,
  });

  final BondPage page;
  final List<OpenGoal> goals;
  final Money money;
  final ValueChanged<String> onGoal;
  final VoidCallback onGoals;

  static (String, Tone) _state(AppLocalizations words, GoalState state) =>
      switch (state) {
        GoalState.archived => (words.portfolioGoalArchived, Tone.grey),
        GoalState.completed => (words.portfolioGoalCompleted, Tone.grey),
        GoalState.behind => (words.portfolioGoalBehind, Tone.red),
        GoalState.dueSoon => (words.portfolioGoalDueSoon, Tone.amber),
        GoalState.onTrack => (words.portfolioGoalOnTrack, Tone.green),
      };

  /// Two goals of the same name show their months.
  String _nameOf(AppLocalizations words, OpenGoal goal) {
    final name = goal.name.toLowerCase();
    return goals.where((one) => one.name.toLowerCase() == name).length > 1
        ? words.portfolioGoalMonths(
            goal.name,
            monthWords(goal.from),
            monthWords(goal.to),
          )
        : goal.name;
  }

  Future<void> _link(
    BuildContext context,
    StateReader ref,
    OpenGoal goal,
  ) async {
    final words = AppLocalizations.of(context);
    final store = ref.read(portfolioRepositoryProvider);
    final key = store.newKey();
    // The company stands in the question as a sign that can be copied.
    const sign = '\uFFFC';
    final ask = words.portfolioLinkAsk(sign, goal.name);
    final at = ask.indexOf(sign);
    final (before, after) = (ask.substring(0, at), ask.substring(at + 1));
    final done = await askFirst(
      context,
      title: Text.rich(
        TextSpan(
          children: [
            TextSpan(text: before),
            WidgetSpan(
              alignment: PlaceholderAlignment.middle,
              child: CopyTag.company(
                page.bond.company,
                page.bond.isin,
                size: NameSize.sheet,
              ),
            ),
            TextSpan(text: after),
          ],
        ),
        style: PortfolioText.heading,
      ),
      yes: words.portfolioLinkYes,
      busy: words.portfolioLinking,
      failed: words.portfolioLinkFailed,
      onYes: () => store.linkGoal(page.bond.id, goal.id, key: key),
    );
    if (!(done ?? false) || !context.mounted) return;
    reloadPortfolio(ref);
    ref.read(toastProvider.notifier).show(words.portfolioLinked);
  }

  @override
  Widget build(BuildContext context, StateReader ref) {
    final words = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        CardTitle(words.portfolioGoalLabel),
        if (page.goal case final goal?)
          OpenBox(
            onTap: () => onGoal(goal.id),
            left: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(goal.name, style: PortfolioText.helpBold),
                Text(
                  words.portfolioSavedSoFar(money(goal.savedMinor)),
                  style: PortfolioText.hint,
                ),
              ],
            ),
            right: switch (_state(words, goal.state)) {
              (final text, final tone) => Pill(text, tone),
            },
          )
        else if (goals.isEmpty) ...[
          const SizedBox(height: AppSpace.s),
          Text(words.portfolioNoOpenGoal, style: PortfolioText.body),
          const SizedBox(height: AppSpace.s),
          WideButton(words.portfolioGoToGoals, isMain: false, onTap: onGoals),
        ] else ...[
          const SizedBox(height: AppSpace.s),
          ChoiceBox(
            name: words.portfolioFilterGoal,
            text: words.portfolioAttachGoal,
            choices: [for (final goal in goals) (goal, _nameOf(words, goal))],
            onChosen: (goal) => _link(context, ref, goal).ignore(),
          ),
          const SizedBox(height: 5),
          Text(words.portfolioLinkOnce, style: PortfolioText.hint),
        ],
      ],
    );
  }
}

/// The next payout, then the newest ones first.
class _PaymentsCard extends StatefulWidget {
  const _PaymentsCard(this.page, {required this.money});

  final BondPage page;
  final Money money;

  @override
  State<_PaymentsCard> createState() => _PaymentsCardState();
}

class _PaymentsCardState extends State<_PaymentsCard> {
  static const _first = 3;

  bool _all = false;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final lines = widget.page.payouts;
    final next = lines
        .where((one) => one.state == PayoutState.scheduled)
        .firstOrNull;
    final past = [
      for (final one in lines.reversed)
        if (one.state != PayoutState.scheduled) one,
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        CardTitle(words.portfolioPaymentsLabel),
        const SizedBox(height: 5),
        Text(words.portfolioPaymentsHelp, style: PortfolioText.hint),
        if (next != null) _line(words, next),
        for (final (at, one) in past.take(_all ? past.length : _first).indexed)
          _line(words, one, isLatest: next != null && at == 0),
        if (next == null && past.isEmpty)
          Text(
            words.portfolioNothingPlanned,
            style: PortfolioText.body.copyWith(color: AppColor.slate),
          ),
        if (past.length > _first && !_all)
          Padding(
            padding: const EdgeInsets.only(top: AppSpace.s),
            child: LinkButton(
              words.portfolioShowOlder(past.length - _first),
              onTap: () => setState(() => _all = true),
            ),
          ),
      ],
    );
  }

  Widget _line(
    AppLocalizations words,
    PayoutLine line, {
    bool isLatest = false,
  }) {
    final amount = widget.money(line.amountMinor);
    final (pill, text, color) = switch (line.state) {
      PayoutState.scheduled => (
        Pill(words.portfolioScheduled, Tone.grey),
        amount,
        AppColor.slate,
      ),
      PayoutState.due => (
        Pill(words.portfolioDue, Tone.red),
        words.portfolioEnterPayment,
        AppColor.error,
      ),
      PayoutState.paid => (
        isLatest ? Pill(words.portfolioLatest, Tone.green) : null,
        words.portfolioPaid(amount),
        AppColor.success,
      ),
      PayoutState.notForMe => (null, words.portfolioNotForMe, AppColor.slate),
    };
    return OpenBox(
      onTap: () => openPayment(context, (
        bondId: widget.page.bond.id,
        month: line.month,
      )).ignore(),
      left: Wrap(
        spacing: AppSpace.xs,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          Text(plainDay(line.day), style: PortfolioText.helpBold),
          ?pill,
        ],
      ),
      right: Text(text, style: PortfolioText.helpBold.copyWith(color: color)),
    );
  }
}
