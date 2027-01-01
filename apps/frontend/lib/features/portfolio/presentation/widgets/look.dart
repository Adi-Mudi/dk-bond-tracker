import 'package:flutter/material.dart';

import 'package:app/core/router/app_router.dart';
import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/utils/state.dart';
import 'package:app/core/widgets/large_letters.dart';
import 'package:app/features/portfolio/domain/entities/held_bond.dart';
import 'package:app/l10n/app_localizations.dart';

/// Colours of the locked page that core has no name for, made from the ones
/// it has.
abstract final class PortfolioColor {
  static const cycle = AppColor.warning;
  static const cycleSoft = AppColor.warningSoft;
  static const invested = AppColor.months;

  static Color _over(Color front, double part, Color back) =>
      Color.alphaBlend(front.withValues(alpha: part), back);

  /// A bond that is over.
  static final dimCard = _over(AppColor.cardBand, 0.5, AppColor.canvas);
  static final dimTag = _over(AppColor.cardLine, 0.14, AppColor.canvas);

  /// The months without the bond.
  static final notOwned = _over(AppColor.cardLine, 0.22, AppColor.canvas);
  static final thisMonthHead = _over(AppColor.accent, 0.17, AppColor.cardBand);
  static final thisMonth = _over(AppColor.accent, 0.09, AppColor.surface);
  static final shade = AppColor.ink.withValues(alpha: 0.53);
}

const _high = 1.45;

/// The text styles of the locked page, with its line height.
abstract final class PortfolioText {
  static final heading = _of(AppText.heading, FontWeight.w700);
  static final bar = _of(AppText.bar, FontWeight.w700);
  static final strong = _of(AppText.message, FontWeight.w700);
  static final body = _of(AppText.body);
  static final bodyBold = _of(AppText.body, FontWeight.w700);
  static final button = _of(AppText.body, FontWeight.w600);
  static final link = _of(AppText.body, FontWeight.w500);
  static final help = _of(AppText.help);
  static final helpBold = _of(AppText.help, FontWeight.w700);
  static final chip = _of(AppText.help, FontWeight.w600);
  static final hint = _of(AppText.caption).copyWith(color: AppColor.slate);
  static final pill = _of(AppText.caption, FontWeight.w500);
  static final tag = _of(AppText.caption, FontWeight.w600);
  static final micro = _of(AppText.micro);
  static final label = AppText.navCode.copyWith(
    color: AppColor.slate,
    height: _high,
  );

  static TextStyle _of(TextStyle style, [FontWeight? weight]) => style.copyWith(
    height: _high,
    fontWeight: weight,
    leadingDistribution: TextLeadingDistribution.even,
  );
}

enum Tone {
  red(AppColor.error, AppColor.errorSoft),
  amber(AppColor.warning, AppColor.warningSoft),
  green(AppColor.success, AppColor.successSoft),
  blue(AppColor.isin, AppColor.isinSoft),
  grey(AppColor.slate, AppColor.canvas);

  const Tone(this.front, this.back);

  final Color front;
  final Color back;
}

/// "5 Nov 2026", without a zero in front.
String plainDay(DateTime day) => '${day.day} ${monthWords(day)}';

/// Writes amounts, or dots while the eye is closed.
class Money {
  const Money({required this.isHidden});

  /// As the eye of the top bar says.
  Money.watch(StateReader ref)
    : isHidden = ref.watch(
        frameProvider.select((frame) => frame.amountsHidden),
      );

  final bool isHidden;

  String call(int minor) => isHidden ? '₹\u00a0••••' : rupees(minor);
}

extension PortfolioWords on AppLocalizations {
  String state(BondState state) => switch (state) {
    BondState.danger => portfolioDanger,
    BondState.maturing => portfolioMaturing,
    BondState.onGoing => portfolioOnGoing,
    BondState.matured => portfolioMatured,
  };

  String cycle(PayoutCycle? cycle) => switch (cycle) {
    PayoutCycle.monthly => cycleMonthly,
    PayoutCycle.quarterly => cycleQuarterly,
    PayoutCycle.halfYearly => cycleHalfYearly,
    PayoutCycle.annual => cycleAnnual,
    PayoutCycle.atMaturity => cycleAtMaturity,
    null => ratingUnknown,
  };

  String issuer(IssuerType? type) => switch (type) {
    IssuerType.corporateBond => issuerCorporateBond,
    IssuerType.ncd => issuerNcd,
    IssuerType.sdi => issuerSdi,
    IssuerType.government => issuerGovernment,
    IssuerType.fd => issuerFd,
    IssuerType.nbfc => issuerNbfc,
    null => ratingUnknown,
  };

  String agencyRating(String? agency, String? rating) =>
      agency == null || rating == null
      ? rating ?? unrated
      : portfolioAgencyRating(agency, rating);
}

Tone toneOf(BondState state) => switch (state) {
  BondState.danger => Tone.red,
  BondState.maturing => Tone.amber,
  BondState.onGoing => Tone.green,
  BondState.matured => Tone.grey,
};

/// A short word in a round line.
class Pill extends StatelessWidget {
  const Pill(this.text, this.tone, {this.isDim = false, super.key});

  final String text;
  final Tone tone;
  final bool isDim;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 2),
    decoration: BoxDecoration(
      color: isDim ? PortfolioColor.dimTag : tone.back,
      border: Border.all(color: tone.front),
      borderRadius: BorderRadius.circular(14),
    ),
    child: Text(text, style: PortfolioText.pill.copyWith(color: tone.front)),
  );
}

/// How often a bond pays.
class CycleTag extends StatelessWidget {
  const CycleTag(this.text, {this.isDim = false, super.key});

  final String text;
  final bool isDim;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 6),
    decoration: BoxDecoration(
      color: isDim ? PortfolioColor.dimTag : PortfolioColor.cycleSoft,
      borderRadius: BorderRadius.circular(5),
    ),
    child: Text(
      text,
      style: PortfolioText.tag.copyWith(
        color: isDim ? AppColor.slate : PortfolioColor.cycle,
      ),
    ),
  );
}

/// Two things at the two ends of a line; the second one goes below when there
/// is no room.
class Ends extends StatelessWidget {
  const Ends(
    this.left,
    this.right, {
    this.align = WrapCrossAlignment.center,
    super.key,
  });

  final Widget left;
  final Widget right;
  final WrapCrossAlignment align;

  @override
  Widget build(BuildContext context) => SizedBox(
    width: double.infinity,
    child: Wrap(
      alignment: WrapAlignment.spaceBetween,
      crossAxisAlignment: align,
      spacing: AppSpace.s,
      runSpacing: AppSpace.xs,
      children: [left, right],
    ),
  );
}

/// A name and its value over a thin line.
class FactRow extends StatelessWidget {
  const FactRow(this.name, this.value, {this.color, super.key})
    : child = null,
      isStrong = false;

  const FactRow.of(this.name, this.child, {this.isStrong = false, super.key})
    : value = '',
      color = null;

  final String name;
  final String value;
  final Color? color;
  final Widget? child;

  /// The name is a value too.
  final bool isStrong;

  @override
  Widget build(BuildContext context) => MergeSemantics(
    child: Container(
      padding: const EdgeInsets.symmetric(vertical: AppSpace.s),
      decoration: const BoxDecoration(
        border: Border(bottom: BorderSide(color: AppColor.hairline)),
      ),
      child: Ends(
        Text(
          name,
          style: isStrong
              ? PortfolioText.bodyBold
              : PortfolioText.body.copyWith(color: AppColor.slate),
        ),
        child ??
            Text(
              value,
              style: PortfolioText.bodyBold.copyWith(
                color: color,
                fontFeatures: const [FontFeature.tabularFigures()],
              ),
            ),
      ),
    ),
  );
}

/// The grey title of a card, and what stands beside it.
class CardTitle extends StatelessWidget {
  const CardTitle(this.text, {this.beside, super.key});

  final String text;
  final Widget? beside;

  @override
  Widget build(BuildContext context) {
    final title = Semantics(
      header: true,
      child: Text(text, style: PortfolioText.label),
    );
    return beside == null ? title : Ends(title, beside!);
  }
}

/// Large letters need one column.
class TwoColumns extends StatelessWidget {
  const TwoColumns(this.left, this.right, {super.key});

  final Widget left;
  final Widget right;

  @override
  Widget build(BuildContext context) => largeLetters(context)
      ? Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          spacing: AppSpace.xs,
          children: [left, right],
        )
      : Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          spacing: AppSpace.s,
          children: [
            Expanded(child: left),
            Expanded(child: right),
          ],
        );
}
