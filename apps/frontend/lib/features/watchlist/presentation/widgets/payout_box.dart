import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/large_letters.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/payout_plan.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/own_input.dart';
import 'package:app/features/watchlist/presentation/state/bond_numbers.dart';
import 'package:app/l10n/app_localizations.dart';

extension PlanWords on AppLocalizations {
  /// "27 months left", "18 days left" or "No end date".
  String? timeLeft(PayoutPlan plan) => switch (plan) {
    PayoutPlan(noEndDate: true) => noEndDate,
    PayoutPlan(ended: true) => null,
    PayoutPlan(monthsLeft: 0, :final daysLeft?) => this.daysLeft(daysLeft),
    PayoutPlan(:final monthsLeft?) => this.monthsLeft(monthsLeft),
    _ => null,
  };
}

/// The time a bond still runs: violet, orange from 90 days, red without an
/// end.
class MonthsTag extends StatelessWidget {
  const MonthsTag(this.plan, {super.key});

  final PayoutPlan plan;

  @override
  Widget build(BuildContext context) {
    final text = AppLocalizations.of(context).timeLeft(plan);
    if (text == null) return const SizedBox.shrink();
    final (color, background) = plan.noEndDate
        ? (AppColor.error, AppColor.errorSoft)
        : plan.endsSoon
        ? (AppColor.warning, AppColor.warningSoft)
        : (AppColor.months, AppColor.monthsSoft);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 1),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        text,
        style: AppText.caption.copyWith(
          color: color,
          fontWeight: FontWeight.w700,
        ),
      ),
    );
  }
}

/// How long the bond runs, how often it still pays and when next.
class PayoutBox extends StatelessWidget {
  const PayoutBox(
    this.plan, {
    this.payoutCycle,
    this.noCoupon = false,
    super.key,
  });

  final PayoutPlan? plan;
  final String? payoutCycle;

  /// A zero coupon bond pays once, and that is no interest.
  final bool noCoupon;

  /// The rows beside the tag; true for a row in orange.
  List<(String, bool)> _rows(AppLocalizations words, PayoutPlan plan) {
    if (plan.ended) {
      return [(words.endedPayout(dayWords(plan.end!)), false)];
    }
    if (noCoupon && !plan.noEndDate) return [(words.onePayment, true)];
    if (payoutCycle == 'atMaturity' && !plan.noEndDate) {
      return [(words.onePaymentAtEnd, true)];
    }
    final next = plan.nextInterest;
    return [
      if (plan.noEndDate)
        ?switch (payoutCycle) {
          'monthly' => (words.interestMonthly, false),
          'quarterly' => (words.interestQuarterly, false),
          'halfYearly' => (words.interestHalfYearly, false),
          'annual' => (words.interestAnnual, false),
          _ => null,
        },
      if (plan.paymentsLeft case final left?)
        (left == 0 ? words.noInterest : words.paymentsLeft(left), false),
      if (next != null)
        (
          plan.nextInterestEstimated
              ? words.nextInterestEstimated(dayWords(next))
              : words.nextInterest(dayWords(next)),
          false,
        ),
    ];
  }

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final known = plan;
    final has = known != null && known.isKnown;
    final rows = has ? _rows(words, known) : [(words.payoutLater, false)];
    final lines = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (final (text, careful) in rows)
          Text.rich(
            TextSpan(
              children: [
                if (careful)
                  const WidgetSpan(
                    alignment: PlaceholderAlignment.middle,
                    child: Padding(
                      padding: EdgeInsetsDirectional.only(end: AppSpace.xs),
                      child: Icon(
                        Icons.warning_amber_rounded,
                        size: AppSize.iconSmall,
                        color: AppColor.warning,
                      ),
                    ),
                  ),
                TextSpan(text: text),
              ],
            ),
            style: AppText.caption.copyWith(
              color: careful ? AppColor.warning : AppColor.ink,
            ),
          ),
      ],
    );
    final tag = has && words.timeLeft(known) != null ? MonthsTag(known) : null;
    return MergeSemantics(
      child: Container(
        margin: const EdgeInsets.only(top: AppSpace.s),
        padding: const EdgeInsets.symmetric(
          horizontal: 10,
          vertical: AppSpace.s,
        ),
        decoration: BoxDecoration(
          color: AppColor.surface,
          border: Border.all(color: AppColor.hairline),
          borderRadius: BorderRadius.circular(AppRadius.button),
        ),
        child: tag == null
            ? lines
            : largeLetters(context)
            ? Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                spacing: AppSpace.xs,
                children: [tag, lines],
              )
            : Row(
                spacing: 12,
                children: [
                  tag,
                  Expanded(child: lines),
                ],
              ),
      ),
    );
  }
}

/// The payout box of the form: it follows the values that count. While the
/// engine counts anew, the last answer stays.
class LivePayoutBox extends ConsumerStatefulWidget {
  const LivePayoutBox(this.facts, {super.key});

  final BondFacts facts;

  @override
  ConsumerState<LivePayoutBox> createState() => _LivePayoutBoxState();
}

class _LivePayoutBoxState extends ConsumerState<LivePayoutBox> {
  PayoutPlan? _last;

  PayoutPlan? _now(BondFacts facts) {
    if (facts.plan case final plan?) return plan;
    if (facts.maturityDate == null && !facts.noEndDate) return null;
    final asked = ref.watch(
      payoutPlanProvider((
        isin: facts.isin,
        payoutCycle: facts.payoutCycle,
        maturityDate: switch (facts.maturityDate) {
          final day? => dayOnly(day),
          null => null,
        },
        noEndDate: facts.noEndDate,
        creditDay: facts.creditDay,
        couponPercent: facts.couponPercent,
      )),
    );
    return asked.hasError ? null : asked.value ?? _last;
  }

  @override
  Widget build(BuildContext context) => PayoutBox(
    _last = _now(widget.facts),
    payoutCycle: widget.facts.payoutCycle,
    noCoupon: isZeroCoupon(widget.facts),
  );
}
