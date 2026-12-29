import 'package:flutter/material.dart';

import 'package:intl/intl.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/info_window.dart';
import 'package:app/features/watchlist/presentation/widgets/part_heading.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/l10n/app_localizations.dart';

/// Rounded down, so that the number never says more than the website did.
String coverPercent(double percent) => NumberFormat(
  '0.##',
  'en_IN',
).format((percent * 10000).round() ~/ 100 / 100);

class SecurityBox extends StatelessWidget {
  const SecurityBox(
    this.facts, {
    this.own = false,
    this.changed = false,
    this.note,
    this.unprotected = false,
    this.hint,
    this.needed = false,
    this.open = false,
    this.onEdit,
    super.key,
  });

  final BondFacts? facts;
  final bool own;

  /// The own value is not the one of the websites.
  final bool changed;

  /// What the websites say, under an own value.
  final Widget? note;

  /// A website or the owner says Unsecured.
  final bool unprotected;
  final String? hint;

  /// Save found the box empty.
  final bool needed;

  /// Details shows everything without More.
  final bool open;
  final VoidCallback? onEdit;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final known = facts;
    final secured = known?.secured;
    final risk = known == null ? null : securityRisk(known);
    final unsecured = risk == RiskSign.unsecured ? risk : null;
    final step = known == null || own ? null : coverStep(known);
    final cover = known?.assetCover;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        FactBox(
          label: words.factSecured,
          value: switch (secured) {
            true => words.secured,
            false => words.unsecured,
            null => null,
          },
          fetched: known != null,
          hint: hint,
          needed: needed,
          mark: unsecured?.mark ?? (changed ? BoxMark.notice : null),
          tag: step == null ? null : CoverTag(step, cover?.percent),
          own: own,
          onEdit: onEdit,
        ),
        ?note,
        if (unsecured != null || unprotected)
          RiskNote(RiskSign.unsecured, words.unsecuredNote)
        else if (!own && (secured ?? false)) ...[
          MoreRow(
            _remark(words, cover),
            color: cover == null ? AppColor.warning : AppColor.slate,
            moreSpoken: words.moreSecurity,
            onMore: open || cover == null
                ? null
                : () => showInfoWindow(
                    context,
                    title: words.howSecured,
                    child: _HowSecured(cover.text),
                  ).ignore(),
          ),
          if (open && cover != null) ...[
            PartHeading(words.howSecured),
            const SizedBox(height: AppSpace.xs),
            _HowSecured(cover.text),
          ],
        ],
      ],
    );
  }

  String _remark(AppLocalizations words, AssetCover? cover) {
    if (cover == null) return words.coverNothing;
    final percent = cover.percent;
    if (percent == null) return words.coverNoPercent;
    final shown = coverPercent(percent);
    return cover.withInterest
        ? words.coverPrincipalAndInterest(shown)
        : words.coverPrincipal(shown);
  }
}

class CoverTag extends StatelessWidget {
  const CoverTag(this.step, this.percent, {super.key});

  final CoverStep step;
  final double? percent;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final (color, background) = switch (step) {
      CoverStep.full => (AppColor.success, AppColor.successSoft),
      CoverStep.low => (AppColor.error, AppColor.errorSoft),
      _ => (AppColor.warning, AppColor.warningSoft),
    };
    final known = percent;
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpace.s,
        vertical: AppSpace.xxs,
      ),
      decoration: BoxDecoration(
        color: background,
        border: Border.all(color: color),
        borderRadius: BorderRadius.circular(AppRadius.sheet),
      ),
      child: Text(
        known == null
            ? words.coverNotKnown
            : words.covered(coverPercent(known)),
        style: AppText.micro.copyWith(
          color: color,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}

class _HowSecured extends StatelessWidget {
  const _HowSecured(this.website);

  final String? website;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final text = website;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpace.m,
      children: [
        Text(words.howSecuredText, style: AppText.message),
        if (text != null)
          Text.rich(
            TextSpan(
              style: AppText.message.copyWith(color: AppColor.slate),
              children: [
                TextSpan(
                  text: '${words.websiteText} ',
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),
                TextSpan(text: text),
              ],
            ),
          ),
      ],
    );
  }
}
