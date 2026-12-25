import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/core/widgets/app_text_field.dart';
import 'package:app/core/widgets/copy_text.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/features/watchlist/presentation/widgets/risk_marks.dart';
import 'package:app/l10n/app_localizations.dart';

class BondFactsView extends StatelessWidget {
  const BondFactsView({required this.facts, super.key});

  final BondFacts? facts;

  FactBox _box(String label, String? value, {RiskSign? risk}) =>
      FactBox(label: label, value: value, fetched: facts != null, risk: risk);

  String? _creditDay(AppLocalizations words) =>
      facts?.payoutCycle == 'atMaturity'
      ? words.cycleAtMaturity
      : (facts?.creditDay ?? facts?.nextInterest?.day)?.toString();

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final face = facts?.faceValueMinor;
    final coupon = facts?.couponPercent;
    final maturity = facts?.maturityDate;
    final next = facts?.nextInterest;
    final payout = facts == null ? null : payoutRisk(facts!);
    const gap = SizedBox(height: AppSpace.s);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _GroupTitle(words.groupIdentity, tag: words.groupIdentityTag),
        _box(words.factCompany, facts?.company),
        gap,
        if (facts != null) ...[_LockedIsin(facts!.isin), gap],
        _Ratings(facts),
        _GroupTitle(words.groupEconomics),
        FactPair(
          _box(words.factCoupon, coupon == null ? null : percent(coupon)),
          const SizedBox.shrink(),
        ),
        gap,
        FactPair(
          _box(words.factFaceValue, face == null ? null : rupees(face)),
          _box(
            words.factPayoutCycle,
            words.payoutCycleName(facts?.payoutCycle),
            risk: payout,
          ),
        ),
        RiskNote(
          payout,
          maturity == null
              ? words.atMaturityNoteNoDate
              : words.atMaturityNote(dayWords(maturity)),
        ),
        _GroupTitle(words.groupTerms),
        FactPair(
          _box(words.factIssuerType, words.issuerTypeName(facts?.issuerType)),
          _box(
            words.factListingStatus,
            words.listingStatusName(facts?.listingStatus),
          ),
        ),
        gap,
        FactPair(
          _box(
            words.factMaturityDate,
            maturity == null ? null : dayWords(maturity),
          ),
          _box(words.factCreditDay, _creditDay(words)),
        ),
        const SizedBox(height: AppSpace.xs),
        if (next != null)
          Text(
            facts!.nextInterestEstimated
                ? words.nextInterestEstimated(dayWords(next))
                : words.nextInterest(dayWords(next)),
            style: AppText.caption,
          ),
        if (payout == null) Text(words.creditDayHelp, style: _help),
        gap,
        _Secured(facts),
      ],
    );
  }
}

class _Ratings extends StatelessWidget {
  const _Ratings(this.facts);

  final BondFacts? facts;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final risk = facts == null ? null : ratingRisk(facts!);
    final unrated = facts?.rating == null && (facts?.unrated ?? false);
    final unknown = risk == RiskSign.unknownRating ? words.ratingUnknown : null;
    final agency = unrated ? words.noAgency : words.agencyName(facts?.agency);
    final markAgency =
        risk == RiskSign.unrated || (unknown != null && agency == null);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        FactPair(
          FactBox(
            label: words.factRating,
            value: unrated ? words.unrated : facts?.rating ?? unknown,
            fetched: facts != null,
            risk: risk,
          ),
          FactBox(
            label: words.factAgency,
            value: agency ?? unknown,
            fetched: facts != null,
            risk: markAgency ? risk : null,
          ),
        ),
        RiskNote(risk, switch (risk) {
          RiskSign.unrated => words.unratedNote,
          RiskSign.lowRating => words.lowRatingNote,
          _ => words.ratingUnknownNote,
        }),
      ],
    );
  }
}

final _help = AppText.micro.copyWith(color: AppColor.slate);

class _GroupTitle extends StatelessWidget {
  const _GroupTitle(this.text, {this.tag});

  final String text;
  final String? tag;

  @override
  Widget build(BuildContext context) {
    final title = Semantics(
      header: true,
      child: Text(
        text,
        style: AppText.navCode.copyWith(color: AppColor.accent),
      ),
    );
    final beside = [
      if (tag != null)
        Text(tag!, style: AppText.navCode.copyWith(color: AppColor.slate)),
    ];
    return Padding(
      padding: const EdgeInsets.only(top: AppSpace.m, bottom: AppSpace.s),
      child: largeLetters(context)
          ? Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [title, ...beside],
            )
          : Row(
              spacing: AppSpace.s,
              children: [
                title,
                const Expanded(
                  child: Divider(height: 1, color: AppColor.hairline),
                ),
                ...beside,
              ],
            ),
    );
  }
}

class _LockedIsin extends StatelessWidget {
  const _LockedIsin(this.isin);

  final String isin;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    return Wrap(
      alignment: WrapAlignment.spaceBetween,
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: AppSpace.s,
      children: [
        Chip(
          avatar: const Icon(Icons.lock, color: AppColor.slate),
          backgroundColor: AppColor.canvas,
          side: const BorderSide(color: AppColor.hairline),
          label: Wrap(
            spacing: AppSpace.xs,
            children: [
              Text(
                words.isinLocked,
                style: AppText.navCode.copyWith(color: AppColor.slate),
              ),
              CopyText(
                isin,
                style: AppText.help.copyWith(fontFeatures: clearSigns),
              ),
            ],
          ),
        ),
        Text(words.isinImmutable, style: _help),
      ],
    );
  }
}

class _Secured extends StatelessWidget {
  const _Secured(this.facts);

  final BondFacts? facts;

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final secured = facts?.secured;
    final risk = facts == null ? null : securityRisk(facts!);
    return MergeSemantics(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (secured == null)
            FactValue(fetched: facts != null)
          else if (risk != null)
            RiskIcon(risk, size: AppSize.icon)
          else
            Icon(
              secured ? Icons.check_box : Icons.check_box_outline_blank,
              size: AppSize.icon,
              color: secured ? AppColor.accent : AppColor.slate,
              semanticLabel: secured ? words.yes : words.no,
            ),
          if (facts != null) const SizedBox(width: AppSpace.s),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                FactLabel(
                  risk == null ? words.factSecured : words.unsecured,
                  risk: risk,
                ),
                if (risk == null)
                  Text(words.securedHelp, style: _help)
                else
                  RiskNote(risk, words.unsecuredNote),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
