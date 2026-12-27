import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/own_risk.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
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
  const RiskSummary(this.risk, this.facts, {super.key});

  final CountedRisk risk;
  final BondFacts facts;

  @override
  Widget build(BuildContext context) {
    final signs = risk.signs;
    if (signs.isEmpty) return const SizedBox.shrink();
    final words = AppLocalizations.of(context);
    final worst = signs.firstWhere((s) => s.high, orElse: () => signs.first);
    final names = [
      for (final sign in signs)
        switch (sign) {
          RiskSign.ended => words.riskEnded,
          RiskSign.lowered => words.riskLowered,
          RiskSign.lowCover => words.riskLowCover,
          RiskSign.unrated => words.unrated,
          RiskSign.lowRating => words.riskRating(risk.rating!),
          RiskSign.unknownRating => words.ratingUnknown,
          RiskSign.unsecured => words.unsecured,
          RiskSign.atMaturity => words.cycleAtMaturity,
          RiskSign.earlyEnd => words.earlyEnd,
          RiskSign.paidLast => words.paidLast,
        },
    ];
    final end = risk.end;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: AppSpace.s),
        StatePill(
          words.riskSummary(signs.length, names.join(', ')),
          color: worst.color,
          background: worst.background,
          mark: RiskIcon(worst),
        ),
        if (end != null)
          MessageBox.rows(
            tone: MessageTone.danger,
            title: words.endedNote(dayWords(end)),
          ),
        BuyerNotes(facts),
      ],
    );
  }
}

/// Two things a buyer must know; only when a website says so (FEAT-249).
class BuyerNotes extends StatelessWidget {
  const BuyerNotes(this.facts, {super.key});

  final BondFacts facts;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (words.earlyEndText(facts.earlyEnd) case final text?)
          MessageBox.rows(
            tone: MessageTone.caution,
            title: words.earlyEnd,
            rows: [text],
          ),
        if (words.paidLastText(facts.paidLast) case final text?)
          MessageBox.rows(
            tone: MessageTone.caution,
            title: words.paidLastTitle,
            rows: [text],
          ),
      ],
    );
  }
}

extension BuyerWords on AppLocalizations {
  String? earlyEndText(EarlyEnd? early) => switch (early) {
    null => null,
    EarlyEnd(:final from?) => earlyEndFrom(dayWords(from)),
    _ => earlyEndNote,
  };

  String? paidLastText(PaidLast? kind) => switch (kind) {
    null => null,
    PaidLast.subordinated => subordinatedNote,
    PaidLast.perpetual => perpetualNote,
  };
}
