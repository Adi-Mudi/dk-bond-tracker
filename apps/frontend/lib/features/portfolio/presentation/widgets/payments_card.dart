import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/portfolio/domain/entities/bond_page.dart';
import 'package:app/features/portfolio/presentation/widgets/buttons.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/features/portfolio/presentation/widgets/payment_sheet.dart';
import 'package:app/l10n/app_localizations.dart';

/// The next payout, then the newest ones first.
class PaymentsCard extends StatefulWidget {
  const PaymentsCard(this.page, {super.key, required this.money});

  final BondPage page;
  final Money money;

  @override
  State<PaymentsCard> createState() => _PaymentsCardState();
}

class _PaymentsCardState extends State<PaymentsCard> {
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
