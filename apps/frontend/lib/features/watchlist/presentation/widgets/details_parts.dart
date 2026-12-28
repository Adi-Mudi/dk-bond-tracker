import 'package:flutter/material.dart';

import 'package:app/core/theme/app_theme.dart';
import 'package:app/core/widgets/app_card.dart';
import 'package:app/features/watchlist/domain/entities/own_values.dart';
import 'package:app/features/watchlist/domain/entities/watched_bond.dart';
import 'package:app/features/watchlist/domain/usecases/bond_risk.dart';
import 'package:app/features/watchlist/domain/usecases/changed_values.dart';
import 'package:app/features/watchlist/presentation/widgets/bond_facts.dart';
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

/// Under a fact where the owner typed something else (FE-D-43).
class TypedNote extends StatelessWidget {
  const TypedNote(this.website, {super.key});

  static Widget? of(AppLocalizations words, Fact fact, SavedBond bond) {
    if (!isChanged(fact, bond.site, bond.own)) return null;
    final told = siteText(words, fact, bond.site);
    if (told == null) return null;
    final rate = fact == Fact.coupon && !isZeroCoupon(bond.site);
    return TypedNote(rate ? words.percentValue(told) : told);
  }

  final String website;

  @override
  Widget build(BuildContext context) => Text(
    AppLocalizations.of(context).typedWebsite(website),
    style: AppText.caption.copyWith(color: AppColor.warning),
  );
}
