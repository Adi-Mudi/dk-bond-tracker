import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/utils/formats.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_box.dart';
import 'package:app/features/watchlist/presentation/widgets/fact_words.dart';
import 'package:app/l10n/app_localizations.dart';

class BondFactsView extends StatelessWidget {
  const BondFactsView({
    required this.facts,
    required this.amountsHidden,
    super.key,
  });

  final BondFacts? facts;
  final bool amountsHidden;

  FactBox _box(String label, String? value, {String? spoken}) => FactBox(
    label: label,
    value: value,
    spoken: spoken,
    fetched: facts != null,
  );

  @override
  Widget build(BuildContext context) {
    final words = AppLocalizations.of(context);
    final face = facts?.faceValueMinor;
    final coupon = facts?.couponPercent;
    final maturity = facts?.maturityDate;
    const gap = SizedBox(height: AppSpace.s);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _GroupTitle(words.groupIdentity, tag: words.groupIdentityTag),
        _box(words.factCompany, facts?.company),
        gap,
        if (facts != null) ...[_LockedIsin(facts!.isin), gap],
        FactPair(
          _box(words.factRating, facts?.rating),
          _box(words.factAgency, words.agencyName(facts?.agency)),
        ),
        _GroupTitle(words.groupEconomics),
        FactPair(
          _box(words.factCoupon, coupon == null ? null : percent(coupon)),
          const SizedBox.shrink(),
        ),
        gap,
        FactPair(
          _box(
            words.factFaceValue,
            face == null
                ? null
                : amountsHidden
                ? '₹ ••'
                : rupees(face),
            spoken: amountsHidden ? words.amountHidden : null,
          ),
          _box(
            words.factPayoutCycle,
            words.payoutCycleName(facts?.payoutCycle),
          ),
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
          _box(words.factCreditDay, facts?.creditDay?.toString()),
        ),
        const SizedBox(height: AppSpace.xs),
        Text(words.creditDayHelp, style: _help),
        gap,
        _Secured(facts),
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
    return MergeSemantics(
      child: Wrap(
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
                Text(isin, style: AppText.navCodeStrong),
              ],
            ),
          ),
          Text(words.isinImmutable, style: _help),
        ],
      ),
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
    return MergeSemantics(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (secured == null)
            FactValue(fetched: facts != null)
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
                FactLabel(words.factSecured, auto: secured != null),
                Text(words.securedHelp, style: _help),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
