import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/theme/page_look.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/core/widgets/copy_tag.dart';
import 'package:app/features/portfolio/presentation/widgets/look.dart';
import 'package:app/l10n/app_localizations.dart';

/// One bond of the list. A tap anywhere but on a copy sign opens it.
class HoldingCard extends StatelessWidget {
  const HoldingCard(
    this.bond, {
    required this.money,
    required this.onOpen,
    super.key,
  });

  final HeldBond bond;
  final Money money;
  final VoidCallback onOpen;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final state = words.state(bond.state);
    final isDim = bond.state == BondState.matured;
    return Semantics(
      container: true,
      explicitChildNodes: true,
      button: true,
      label: words.portfolioOpen(bond.company, state),
      onTap: onOpen,
      child: AppCard(
        tone: bond.state == BondState.danger
            ? CardTone.dangerWithEdge
            : CardTone.plain,
        color: isDim ? endedCard : AppColor.surface,
        inset: const EdgeInsets.all(AppCard.line),
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            onTap: onOpen,
            excludeFromSemantics: true,
            child: Padding(
              padding: const EdgeInsets.all(AppSpace.m - 1),
              child: OverhangHost(child: _content(words, state, isDim: isDim)),
            ),
          ),
        ),
      ),
    );
  }

  Widget _content(AppLocalizations words, String state, {required bool isDim}) {
    final isMissed = bond.payoutLabel == PayoutLabel.missed;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Ends(
          CopyTag.company(bond.company, bond.isin, isDim: isDim),
          Pill(
            words.agencyRating(bond.agency, bond.rating),
            bond.ratingLowered ? Tone.red : Tone.grey,
            isDim: isDim,
          ),
          align: WrapCrossAlignment.start,
        ),
        const SizedBox(height: 7),
        Ends(
          Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              CopyTag.isin(bond.isin, isDim: isDim),
              Text(_kind(words), style: PortfolioText.hint),
            ],
          ),
          Text(switch (bond.reason) {
            DangerReason.missedPayout => words.portfolioMissedPayout,
            DangerReason.ratingLowered => words.portfolioRatingLowered,
            null => '',
          }, style: PortfolioText.hint.copyWith(color: AppColor.error)),
        ),
        const Padding(
          padding: EdgeInsets.symmetric(vertical: 11),
          child: Divider(height: 1, color: AppColor.hairline),
        ),
        Ends(
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(words.portfolioInvestedLabel, style: PortfolioText.label),
              Wrap(
                spacing: AppSpace.xs,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  Text(
                    money(bond.investedMinor),
                    style: PortfolioText.strong.copyWith(
                      color: isDim ? AppColor.slate : PortfolioColor.invested,
                    ),
                  ),
                  CycleTag(words.cycle(bond.cycle), isDim: isDim),
                ],
              ),
            ],
          ),
          Column(
            crossAxisAlignment: CrossAxisAlignment.end,
            spacing: AppSpace.xs,
            children: [
              Text(
                switch (bond.payoutLabel) {
                  PayoutLabel.missed => words.portfolioMissedLabel,
                  PayoutLabel.next => words.portfolioNextLabel,
                  PayoutLabel.last => words.portfolioLastLabel,
                },
                style: PortfolioText.label.copyWith(
                  color: isMissed ? AppColor.error : null,
                ),
              ),
              Wrap(
                spacing: AppSpace.xs,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  Pill(state, toneOf(bond.state), isDim: isDim),
                  Text(
                    switch (bond.payoutDay) {
                      final day? => plainDay(day),
                      null => words.portfolioNotKnown,
                    },
                    style: PortfolioText.helpBold.copyWith(
                      color: isMissed
                          ? AppColor.error
                          : isDim
                          ? AppColor.slate
                          : null,
                    ),
                  ),
                ],
              ),
            ],
          ),
          align: WrapCrossAlignment.end,
        ),
      ],
    );
  }

  String _kind(AppLocalizations words) {
    final isNcd = bond.issuerType == IssuerType.ncd;
    return switch (bond.secured) {
      true => isNcd ? words.portfolioSecuredNcd : words.portfolioSecuredBond,
      false =>
        isNcd ? words.portfolioUnsecuredNcd : words.portfolioUnsecuredBond,
      null => isNcd ? words.portfolioNcd : words.portfolioBond,
    };
  }
}
