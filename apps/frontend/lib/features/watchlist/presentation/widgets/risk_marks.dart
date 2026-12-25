import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/state_pill.dart';
import 'package:app/l10n/app_localizations.dart';

extension RiskLook on RiskSign {
  Color get color => high ? AppColor.error : AppColor.warning;
  Color get background => high ? AppColor.errorSoft : AppColor.warningSoft;
}

class RiskIcon extends StatelessWidget {
  const RiskIcon(this.sign, {this.size = AppSize.iconSmall, super.key});

  final RiskSign sign;
  final double size;

  @override
  Widget build(BuildContext context) =>
      Icon(Icons.warning_amber_rounded, size: size, color: sign.color);
}

class RiskNote extends StatelessWidget {
  const RiskNote(this.sign, this.text, {super.key});

  final RiskSign? sign;
  final String text;

  @override
  Widget build(BuildContext context) => sign == null
      ? const SizedBox.shrink()
      : Padding(
          padding: const EdgeInsets.only(top: AppSpace.xs),
          child: Text(
            text,
            style: AppText.caption.copyWith(color: sign!.color),
          ),
        );
}

class RiskSummary extends StatelessWidget {
  const RiskSummary(this.facts, {super.key});

  final BondFacts facts;

  @override
  Widget build(BuildContext context) {
    final signs = riskSigns(facts);
    if (signs.isEmpty) return const SizedBox.shrink();
    final words = AppLocalizations.of(context);
    final worst = signs.firstWhere((s) => s.high, orElse: () => signs.first);
    final names = [
      for (final sign in signs)
        switch (sign) {
          RiskSign.unrated => words.unrated,
          RiskSign.lowRating => words.riskRating(facts.rating!),
          RiskSign.unknownRating => words.ratingUnknown,
          RiskSign.unsecured => words.unsecured,
          RiskSign.atMaturity => words.cycleAtMaturity,
        },
    ];
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.s),
      child: StatePill(
        words.riskSummary(signs.length, names.join(', ')),
        color: worst.color,
        background: worst.background,
        mark: RiskIcon(worst),
      ),
    );
  }
}

class AgenciesDiffer extends StatelessWidget {
  const AgenciesDiffer(this.ratings, {super.key});

  final List<AgencyRating> ratings;

  @override
  Widget build(BuildContext context) {
    if (ratings.isEmpty) return const SizedBox.shrink();
    final words = AppLocalizations.of(context);
    final named = [
      for (final one in ratings)
        '${words.agencyName(one.agency) ?? words.agencyOther} ${one.rating}',
    ];
    return Container(
      margin: const EdgeInsets.only(top: AppSpace.s),
      padding: const EdgeInsets.all(AppSpace.s),
      decoration: BoxDecoration(
        color: AppColor.warningSoft,
        border: Border.all(color: AppColor.warning.withValues(alpha: 0.3)),
        borderRadius: BorderRadius.circular(AppSpace.s),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Icon(
            Icons.info_outline,
            size: AppSize.iconSmall,
            color: AppColor.warning,
          ),
          const SizedBox(width: AppSpace.xs),
          Expanded(
            child: Text(
              words.agenciesDiffer(named.join(', ')),
              style: AppText.caption.copyWith(color: AppColor.warning),
            ),
          ),
        ],
      ),
    );
  }
}
