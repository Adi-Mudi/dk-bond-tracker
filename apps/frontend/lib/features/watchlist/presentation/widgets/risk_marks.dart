import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/own_risk.dart';
import 'package:app/features/watchlist/presentation/widgets/message_box.dart';
import 'package:app/features/watchlist/presentation/widgets/state_pill.dart';
import 'package:app/l10n/app_localizations.dart';

/// How a box stands out from the others.
enum BoxMark {
  danger(AppColor.error, AppColor.errorSoft, hasSign: true),
  caution(AppColor.warning, AppColor.warningSoft, hasSign: true),

  /// Orange without a sign: a line under the box says why.
  notice(AppColor.warning, AppColor.warningSoft, hasSign: false);

  const BoxMark(this.color, this.background, {required this.hasSign});

  final Color color;
  final Color background;
  final bool hasSign;
}

extension RiskLook on RiskSign {
  BoxMark get mark => high ? BoxMark.danger : BoxMark.caution;
}

class RiskIcon extends StatelessWidget {
  const RiskIcon(this.color, {this.size = AppSize.iconSmall, super.key});

  final Color color;
  final double size;

  @override
  Widget build(BuildContext context) =>
      Icon(Icons.warning_amber_rounded, size: size, color: color);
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
            style: AppText.caption.copyWith(color: sign!.mark.color),
          ),
        );
}

/// An orange line under a box.
class CarefulNote extends StatelessWidget {
  const CarefulNote(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: AppSpace.xs),
    child: Text(text, style: AppText.caption.copyWith(color: AppColor.warning)),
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
          RiskSign.noEndDate => words.noEndDate,
          RiskSign.lowCover => words.riskLowCover,
          RiskSign.unrated => words.unrated,
          RiskSign.lowRating => words.riskRating(risk.rating!),
          RiskSign.unknownRating => words.ratingUnknown,
          RiskSign.unsecured => words.unsecured,
          RiskSign.atMaturity => words.cycleAtMaturity,
          RiskSign.earlyEnd => words.earlyEnd,
          RiskSign.paidLast || RiskSign.paidLastPerpetual => words.paidLast,
        },
    ];
    final end = risk.end;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const SizedBox(height: AppSpace.s),
        StatePill(
          words.riskSummary(signs.length, names.join(', ')),
          color: worst.mark.color,
          background: worst.mark.background,
          mark: RiskIcon(worst.mark.color),
        ),
        if (end != null)
          MessageBox.rows(
            tone: MessageTone.danger,
            title: words.endedNote(dayWords(end)),
          ),
        BuyerNotes(facts, noEndDate: risk.has(RiskSign.noEndDate)),
      ],
    );
  }
}

/// What a buyer must know before the numbers (FEAT-249, FE-D-44).
class BuyerNotes extends StatelessWidget {
  const BuyerNotes(this.facts, {required this.noEndDate, super.key});

  final BondFacts facts;

  /// A website or the owner says that the bond never ends.
  final bool noEndDate;

  static bool isNeeded(BondFacts facts, {required bool noEndDate}) =>
      noEndDate || facts.earlyEnd != null || facts.paidLast != null;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (noEndDate)
          MessageBox.rows(
            tone: MessageTone.danger,
            title: words.noEndDate,
            rows: [words.noEndDateNote],
          ),
        if (words.earlyEndText(facts.earlyEnd) case final text?)
          MessageBox.rows(
            tone: MessageTone.caution,
            title: words.earlyEnd,
            rows: [text],
          ),
        if (words.paidLastText(facts.paidLast) case final text?)
          MessageBox.rows(
            tone: facts.paidLast == PaidLast.perpetual
                ? MessageTone.danger
                : MessageTone.caution,
            title: words.paidLastTitle,
            rows: [text],
          ),
      ],
    );
  }
}

extension BuyerWords on AppLocalizations {
  /// Why the coupon is 0 or very low; null for every other bond.
  String? couponText(BondFacts facts) => isZeroCoupon(facts)
      ? switch (facts.maturityDate) {
          final end? => zeroCouponNote(dayWords(end)),
          null => zeroCouponNoteNoDate,
        }
      : isDeepDiscount(facts)
      ? deepDiscountNote
      : null;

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
