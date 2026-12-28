import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/watchlist/domain/entities/bond_facts.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/changed_values.dart';
import 'package:app/features/watchlist/domain/usecases/own_input.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_facts.dart';
import 'package:app/features/watchlist/presentation/widgets/security_box.dart';
import 'package:app/l10n/app_localizations.dart';

/// One card of Details.
class DetailsSection extends StatelessWidget {
  const DetailsSection({required this.children, super.key});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) => AppCard(
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: AppSpace.s,
      children: children,
    ),
  );
}

/// The title of a card of Details.
class DetailsTitle extends StatelessWidget {
  const DetailsTitle(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) => Semantics(
    header: true,
    child: Text(
      text,
      style: AppText.button.copyWith(fontWeight: FontWeight.w600),
    ),
  );
}

/// The value of a website with its percent sign.
String? _told(
  AppLocalizations words,
  Fact fact,
  BondFacts site, {
  bool agency = false,
}) {
  if (siteValue(fact, site) == null) return null;
  final text = agency
      ? siteText(words, fact, site)
      : factText(words, fact, site);
  final rate = fact == Fact.coupon && !isZeroCoupon(site);
  return text == null || !rate ? text : words.percentValue(text);
}

/// What the websites told before; null when the fact did not change.
String? _before(AppLocalizations words, Fact fact, SavedBond bond) {
  final before = bond.before;
  final old = before == null ? null : _told(words, fact, before);
  return old == _told(words, fact, bond.site) ? null : old;
}

/// Under a fact where the owner typed something else (FE-D-43), also with the
/// change of the websites: the value of the owner stays (FE-D-51).
class TypedNote extends StatelessWidget {
  const TypedNote(this.website, {super.key});

  static Widget? of(AppLocalizations words, Fact fact, SavedBond bond) {
    if (!isChanged(fact, bond.site, bond.own)) return null;
    final told = _told(words, fact, bond.site, agency: true);
    if (told == null) return null;
    final old = _before(words, fact, bond);
    return TypedNote(old == null ? told : words.beforeNow(old, told));
  }

  final String website;

  @override
  Widget build(BuildContext context) => Text(
    AppLocalizations.of(context).typedWebsite(website),
    style: AppText.caption.copyWith(color: AppColor.warning),
  );
}

/// Under a fact that a website changed: before → now (FE-D-51).
class ChangedNote extends StatelessWidget {
  const ChangedNote(this.before, this.now, {super.key});

  static Widget? of(AppLocalizations words, Fact fact, SavedBond bond) {
    final now = _told(words, fact, bond.site);
    final old = _before(words, fact, bond);
    return old == null || now == null ? null : ChangedNote(old, now);
  }

  /// The cover of a secured bond stands under Security.
  static Widget? ofCover(AppLocalizations words, SavedBond bond) {
    final old = bond.before?.assetCover?.percent;
    final now = bond.site.assetCover?.percent;
    if (old == null || now == null || bond.own.has(Fact.secured)) return null;
    final (first, last) = (coverPercent(old), coverPercent(now));
    return first == last
        ? null
        : ChangedNote(words.coverBefore(first), words.percentValue(last));
  }

  final String before;
  final String now;

  @override
  Widget build(BuildContext context) {
    final both = AppLocalizations.of(context).beforeNow(before, now);
    return Align(
      alignment: Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.only(top: AppSpace.xs),
        padding: const EdgeInsets.symmetric(
          horizontal: AppSpace.s,
          vertical: 2,
        ),
        decoration: BoxDecoration(
          color: AppColor.isinSoft,
          borderRadius: BorderRadius.circular(6),
        ),
        child: Text.rich(
          TextSpan(
            text: both.substring(0, both.length - now.length),
            children: [
              TextSpan(
                text: now,
                style: const TextStyle(fontWeight: FontWeight.w600),
              ),
            ],
          ),
          style: AppText.caption.copyWith(color: AppColor.isin),
        ),
      ),
    );
  }
}
